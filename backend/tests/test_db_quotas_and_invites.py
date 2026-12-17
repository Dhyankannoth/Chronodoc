import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from chronodocs.db.invites import generate_invite_code, hash_invite_code, redeem_invite_code
from chronodocs.db.session import rls_app_session


PEPPER = "test-invite-pepper-secret-32-bytes!!"


def test_two_active_project_slot_cap_and_free_non_owner_leave(app_engine, migration_engine):
    with migration_engine.begin() as conn:
        owner = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('own@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        member = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('mem@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        tid = conn.execute(
            text("SELECT id FROM style_templates WHERE kind = 'default' AND is_system = true")
        ).scalar_one()

    # Member creates 1 project of their own (slot 1)
    with rls_app_session(app_engine, member) as s:
        s.execute(
            text(
                "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                "VALUES (:u, :t, 'M1', 'mem/repo1', 'auto_apply')"
            ),
            {"u": member, "t": tid},
        )

    # Owner creates 2 projects and issues direct invite codes for both
    code1, code2 = generate_invite_code(), generate_invite_code()
    with rls_app_session(app_engine, owner) as s:
        p1 = s.execute(
            text(
                "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                "VALUES (:u, :t, 'O1', 'own/repo1', 'auto_apply') RETURNING id"
            ),
            {"u": owner, "t": tid},
        ).scalar_one()
        p2 = s.execute(
            text(
                "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                "VALUES (:u, :t, 'O2', 'own/repo2', 'require_approval') RETURNING id"
            ),
            {"u": owner, "t": tid},
        ).scalar_one()
        for pid, code in [(p1, code1), (p2, code2)]:
            s.execute(
                text(
                    "INSERT INTO project_invites (project_id, created_by_user_id, assigned_role, code_hash, expires_at) "
                    "VALUES (:p, :u, 'editor', :h, now() + interval '2 days')"
                ),
                {"p": pid, "u": owner, "h": hash_invite_code(code, PEPPER)},
            )

    # Member joins O1 -> occupies slot 2
    with rls_app_session(app_engine, member) as s:
        assert redeem_invite_code(s, code1, PEPPER) == p1

    # Full-slot redemption on O2 fails AND does NOT burn code2
    with pytest.raises(IntegrityError):
        with rls_app_session(app_engine, member) as s:
            redeem_invite_code(s, code2, PEPPER)

    # Member leaves O1 freely (0 quota_events added) and can immediately redeem code2
    with rls_app_session(app_engine, member) as s:
        s.execute(
            text("DELETE FROM project_members WHERE project_id = :p AND user_id = :u"),
            {"p": p1, "u": member},
        )
        assert s.execute(text("SELECT count(*) FROM quota_events")).scalar_one() == 0

    with rls_app_session(app_engine, member) as s:
        assert redeem_invite_code(s, code2, PEPPER) == p2


def test_two_deletions_per_month_cap_survives_hard_deletes(app_engine, migration_engine):
    with migration_engine.begin() as conn:
        uid = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('del@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        tid = conn.execute(
            text("SELECT id FROM style_templates WHERE kind = 'google' AND is_system = true")
        ).scalar_one()

    # Create and delete 2 projects (allowed: 2 deletions/month)
    for idx in (1, 2):
        with rls_app_session(app_engine, uid) as s:
            pid = s.execute(
                text(
                    "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                    "VALUES (:u, :t, :n, :r, 'auto_apply') RETURNING id"
                ),
                {"u": uid, "t": tid, "n": f"P{idx}", "r": f"org/r{idx}"},
            ).scalar_one()
        with rls_app_session(app_engine, uid) as s:
            s.execute(text("DELETE FROM projects WHERE id = :p"), {"p": pid})

    # Create a 3rd project; attempting to delete it in the same month MUST fail
    with rls_app_session(app_engine, uid) as s:
        p3 = s.execute(
            text(
                "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                "VALUES (:u, :t, 'P3', 'org/r3', 'auto_apply') RETURNING id"
            ),
            {"u": uid, "t": tid},
        ).scalar_one()

    with pytest.raises(IntegrityError):
        with rls_app_session(app_engine, uid) as s:
            s.execute(text("DELETE FROM projects WHERE id = :p"), {"p": p3})


def test_redeem_invite_matches_secondary_verified_oauth_email(
    auth_engine, app_engine, migration_engine
):
    with auth_engine.begin() as conn:
        owner = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('lead@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        invitee = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('work@corp.dev', true) RETURNING id"
            )
        ).scalar_one()
        conn.execute(
            text(
                """
                INSERT INTO oauth_accounts
                    (user_id, provider, provider_account_id, provider_email, provider_email_verified)
                VALUES (:u, 'google', 'google-sub-123', 'personal@gmail.com', true)
                """
            ),
            {"u": invitee},
        )
    with migration_engine.connect() as conn:
        tid = conn.execute(
            text("SELECT id FROM style_templates WHERE kind = 'meta' AND is_system = true")
        ).scalar_one()

    code = generate_invite_code()
    with rls_app_session(app_engine, owner) as s:
        pid = s.execute(
            text(
                "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                "VALUES (:u, :t, 'TeamDocs', 'org/team', 'require_approval') RETURNING id"
            ),
            {"u": owner, "t": tid},
        ).scalar_one()
        s.execute(
            text(
                """
                INSERT INTO project_invites
                    (project_id, created_by_user_id, invited_email, assigned_role, code_hash, expires_at)
                VALUES (:p, :u, 'personal@gmail.com', 'viewer', :h, now() + interval '1 day')
                """
            ),
            {"p": pid, "u": owner, "h": hash_invite_code(code, PEPPER)},
        )

    # Redemption succeeds via linked verified Google OIDC email even though users.email is work@corp.dev
    with rls_app_session(app_engine, invitee) as s:
        assert redeem_invite_code(s, code.lower(), PEPPER) == pid

    # Second click by already-joined member fails cleanly
    with pytest.raises((IntegrityError, DBAPIError)):
        with rls_app_session(app_engine, invitee) as s:
            redeem_invite_code(s, code, PEPPER)
