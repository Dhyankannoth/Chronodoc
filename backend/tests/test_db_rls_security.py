import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, IntegrityError, ProgrammingError

from chronodocs.db.models import OAuthAccount
from chronodocs.db.session import rls_app_session


def test_v01_column_and_table_isolation_blocks_token_and_session_reads(auth_engine, app_engine):
    with auth_engine.begin() as conn:
        uid = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('sec1@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        conn.execute(
            text(
                "INSERT INTO oauth_accounts (user_id, provider, provider_account_id, encrypted_access_token) "
                "VALUES (:u, 'github', 'gh-1', 'gAAAAAB-secret-ciphertext')"
            ),
            {"u": uid},
        )
        conn.execute(
            text(
                "INSERT INTO user_sessions (user_id, token_hash, expires_at) "
                "VALUES (:u, repeat('c', 64), now() + interval '1 day')"
            ),
            {"u": uid},
        )

    # chronodocs_app cannot read user_sessions
    with pytest.raises(ProgrammingError):
        with rls_app_session(app_engine, uid) as s:
            s.execute(text("SELECT * FROM user_sessions"))

    # chronodocs_app cannot SELECT encrypted_access_token on its OWN oauth_accounts row
    with pytest.raises(ProgrammingError):
        with rls_app_session(app_engine, uid) as s:
            s.execute(text("SELECT encrypted_access_token FROM oauth_accounts"))

    # chronodocs_app cannot UPDATE users.email_verified
    with pytest.raises(ProgrammingError):
        with rls_app_session(app_engine, uid) as s:
            s.execute(text("UPDATE users SET email_verified = false WHERE id = :u"), {"u": uid})


def test_v02_and_owner_self_leave_evasion_blocked(app_engine, migration_engine):
    with migration_engine.begin() as conn:
        attacker = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('atk@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        victim = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('vic@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        tid = conn.execute(
            text("SELECT id FROM style_templates WHERE kind = 'default' AND is_system = true")
        ).scalar_one()

    with rls_app_session(app_engine, attacker) as s:
        pid = s.execute(
            text(
                "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                "VALUES (:u, :t, 'AtkProj', 'atk/repo1', 'auto_apply') RETURNING id"
            ),
            {"u": attacker, "t": tid},
        ).scalar_one()

    # Attacker cannot transfer owner_id to victim to frame deletion quota
    with pytest.raises(DBAPIError):
        with rls_app_session(app_engine, attacker) as s:
            s.execute(
                text("UPDATE projects SET owner_id = :v WHERE id = :p"), {"v": victim, "p": pid}
            )

    # Attacker cannot swap repo_full_name to bypass 2/month rebuild/delete cap
    with pytest.raises(DBAPIError):
        with rls_app_session(app_engine, attacker) as s:
            s.execute(
                text("UPDATE projects SET repo_full_name = 'atk/repo2' WHERE id = :p"), {"p": pid}
            )

    # Owner cannot DELETE own project_members row to free slot without deleting project
    with rls_app_session(app_engine, attacker) as s:
        res = s.execute(
            text("DELETE FROM project_members WHERE project_id = :p AND user_id = :u"),
            {"p": pid, "u": attacker},
        )
        assert res.rowcount == 0


def test_v03_cross_tenant_custom_style_template_idor_blocked(app_engine, migration_engine):
    with migration_engine.begin() as conn:
        victim = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('v3_vic@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        attacker = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('v3_atk@test.dev', true) RETURNING id"
            )
        ).scalar_one()

    with rls_app_session(app_engine, victim) as s:
        secret_tid = s.execute(
            text(
                "INSERT INTO style_templates (created_by_user_id, kind, name, instructions_markdown, is_system) "
                "VALUES (:u, 'custom', 'CorpStyle', 'CONFIDENTIAL STYLE GUIDE', false) RETURNING id"
            ),
            {"u": victim},
        ).scalar_one()

    # Attacker cannot attach victim's private template ID to attacker's project
    with pytest.raises(DBAPIError):
        with rls_app_session(app_engine, attacker) as s:
            s.execute(
                text(
                    "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                    "VALUES (:u, :t, 'Steal', 'atk/steal', 'auto_apply')"
                ),
                {"u": attacker, "t": secret_tid},
            )


def test_v05_role_matrix_and_append_only_revision_audit_protection(
    app_engine, worker_engine, migration_engine
):
    with migration_engine.begin() as conn:
        owner = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('rm_own@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        editor = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('rm_ed@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        viewer = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('rm_vw@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        outsider = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('rm_out@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        tid = conn.execute(
            text("SELECT id FROM style_templates WHERE kind = 'default' AND is_system = true")
        ).scalar_one()
        pid = conn.execute(
            text(
                "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                "VALUES (:u, :t, 'Team', 'org/teamrepo', 'require_approval') RETURNING id"
            ),
            {"u": owner, "t": tid},
        ).scalar_one()
        conn.execute(
            text(
                "INSERT INTO project_members (project_id, user_id, role) "
                "VALUES (:p, :ed, 'editor'), (:p, :vw, 'viewer')"
            ),
            {"p": pid, "ed": editor, "vw": viewer},
        )
        doc_id = conn.execute(
            text(
                "INSERT INTO documents (project_id, slug, title) VALUES (:p, 'api', 'API') RETURNING id"
            ),
            {"p": pid},
        ).scalar_one()
        sec_id = conn.execute(
            text(
                """
                INSERT INTO document_sections
                    (document_id, project_id, heading_path, position, content_markdown, content_hash)
                VALUES (:d, :p, 'API > Auth', 0, 'v1 text', repeat('1', 64)) RETURNING id
                """
            ),
            {"d": doc_id, "p": pid},
        ).scalar_one()

    # Outsider sees 0 documents and 0 users outside self
    with rls_app_session(app_engine, outsider) as s:
        assert s.execute(text("SELECT count(*) FROM documents")).scalar_one() == 0
        assert s.execute(text("SELECT count(*) FROM users")).scalar_one() == 1

    # Viewer can read section, cannot edit section
    with rls_app_session(app_engine, viewer) as s:
        assert s.execute(text("SELECT count(*) FROM document_sections")).scalar_one() == 1
        upd = s.execute(
            text("UPDATE document_sections SET content_markdown = 'hacked' WHERE id = :id"),
            {"id": sec_id},
        )
        assert upd.rowcount == 0

    # Editor cannot spoof owner's user_id in section_revisions
    with pytest.raises(DBAPIError):
        with rls_app_session(app_engine, editor) as s:
            s.execute(
                text(
                    """
                    INSERT INTO section_revisions
                        (section_id, edited_by_user_id, source, status, base_content_hash, proposed_markdown)
                    VALUES (:sec, :owner, 'user', 'applied', repeat('1', 64), 'framed!')
                    """
                ),
                {"sec": sec_id, "owner": owner},
            )

    # Worker creates pending AI revision; editor approves status, then cannot mutate or DELETE revision
    with worker_engine.begin() as wconn:
        job_id = wconn.execute(
            text(
                "INSERT INTO pr_sync_jobs (project_id, pr_number, merge_commit_sha) "
                "VALUES (:p, 42, repeat('f', 40)) RETURNING id"
            ),
            {"p": pid},
        ).scalar_one()
        rev_id = wconn.execute(
            text(
                """
                INSERT INTO section_revisions
                    (section_id, sync_job_id, source, status, base_content_hash, proposed_markdown)
                VALUES (:sec, :job, 'ai', 'pending_review', repeat('1', 64), 'AI v2 text') RETURNING id
                """
            ),
            {"sec": sec_id, "job": job_id},
        ).scalar_one()

    # While pending_review, editor cannot tamper with proposed_markdown (trigger blocks)
    with pytest.raises(DBAPIError):
        with rls_app_session(app_engine, editor) as s:
            s.execute(
                text("UPDATE section_revisions SET proposed_markdown = 'tamper' WHERE id = :r"),
                {"r": rev_id},
            )

    with rls_app_session(app_engine, editor) as s:
        s.execute(
            text("UPDATE section_revisions SET status = 'applied' WHERE id = :r"),
            {"r": rev_id},
        )

    # Applied revision is invisible to UPDATE under RLS (0 rows affected) and DELETE is denied
    with rls_app_session(app_engine, editor) as s:
        upd_applied = s.execute(
            text("UPDATE section_revisions SET proposed_markdown = 'tamper' WHERE id = :r"),
            {"r": rev_id},
        )
        assert upd_applied.rowcount == 0
        stored = s.execute(
            text("SELECT proposed_markdown FROM section_revisions WHERE id = :r"),
            {"r": rev_id},
        ).scalar_one()
        assert stored == "AI v2 text"

    with pytest.raises(ProgrammingError):
        with rls_app_session(app_engine, editor) as s:
            s.execute(text("DELETE FROM section_revisions WHERE id = :r"), {"r": rev_id})


def test_review_critical_project_member_user_id_swap_blocked(app_engine, migration_engine):
    with migration_engine.begin() as conn:
        owner = conn.execute(
            text("INSERT INTO users (email, email_verified) VALUES ('sw_own@test.dev', true) RETURNING id")
        ).scalar_one()
        member = conn.execute(
            text("INSERT INTO users (email, email_verified) VALUES ('sw_mem@test.dev', true) RETURNING id")
        ).scalar_one()
        victim = conn.execute(
            text("INSERT INTO users (email, email_verified) VALUES ('sw_vic@test.dev', true) RETURNING id")
        ).scalar_one()
        tid = conn.execute(
            text("SELECT id FROM style_templates WHERE kind = 'default' AND is_system = true")
        ).scalar_one()
        pid = conn.execute(
            text(
                "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                "VALUES (:u, :t, 'SwapProj', 'org/swap', 'auto_apply') RETURNING id"
            ),
            {"u": owner, "t": tid},
        ).scalar_one()
        conn.execute(
            text("INSERT INTO project_members (project_id, user_id, role) VALUES (:p, :m, 'editor')"),
            {"p": pid, "m": member},
        )

    # Owner cannot swap user_id on project_members to force-enroll victim or bypass 2-slot cap
    with pytest.raises((ProgrammingError, DBAPIError)):
        with rls_app_session(app_engine, owner) as s:
            s.execute(
                text(
                    "UPDATE project_members SET user_id = :vic WHERE project_id = :p AND user_id = :mem"
                ),
                {"vic": victim, "p": pid, "mem": member},
            )


def test_review_important_monthly_delete_quota_immune_to_session_timezone(
    app_engine, migration_engine
):
    with migration_engine.begin() as conn:
        uid = conn.execute(
            text("INSERT INTO users (email, email_verified) VALUES ('tz@test.dev', true) RETURNING id")
        ).scalar_one()
        tid = conn.execute(
            text("SELECT id FROM style_templates WHERE kind = 'default' AND is_system = true")
        ).scalar_one()
        # Seed 2 deletions right at the start of the current UTC month (00:05 UTC)
        conn.execute(
            text(
                """
                INSERT INTO quota_events (user_id, project_id, repo_full_name, event_type, created_at)
                VALUES
                    (:u, NULL, 'org/tz1', 'project_delete', date_trunc('month', now(), 'UTC') + interval '5 minutes'),
                    (:u, NULL, 'org/tz2', 'project_delete', date_trunc('month', now(), 'UTC') + interval '10 minutes')
                """
            ),
            {"u": uid},
        )
        pid = conn.execute(
            text(
                "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                "VALUES (:u, :t, 'TZProj', 'org/tz3', 'auto_apply') RETURNING id"
            ),
            {"u": uid, "t": tid},
        ).scalar_one()

    # Even if attacker shifts session TimeZone behind UTC, the 3rd deletion MUST still fail
    with pytest.raises(IntegrityError):
        with rls_app_session(app_engine, uid) as s:
            s.execute(text("SET LOCAL TIME ZONE 'Etc/GMT+12'"))
            s.execute(text("DELETE FROM projects WHERE id = :p"), {"p": pid})


def test_review_important_deleting_user_with_revisions_and_redeemed_invite_succeeds(
    migration_engine,
):
    with migration_engine.begin() as conn:
        owner = conn.execute(
            text("INSERT INTO users (email, email_verified) VALUES ('du_own@test.dev', true) RETURNING id")
        ).scalar_one()
        editor = conn.execute(
            text("INSERT INTO users (email, email_verified) VALUES ('du_ed@test.dev', true) RETURNING id")
        ).scalar_one()
        tid = conn.execute(
            text("SELECT id FROM style_templates WHERE kind = 'default' AND is_system = true")
        ).scalar_one()
        pid = conn.execute(
            text(
                "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                "VALUES (:u, :t, 'DelUserProj', 'org/du', 'auto_apply') RETURNING id"
            ),
            {"u": owner, "t": tid},
        ).scalar_one()
        conn.execute(
            text(
                """
                INSERT INTO project_invites
                    (project_id, created_by_user_id, assigned_role, code_hash, expires_at, redeemed_by_user_id, redeemed_at)
                VALUES (:p, :own, 'editor', repeat('9', 64), now() + interval '1 day', :ed, now())
                """
            ),
            {"p": pid, "own": owner, "ed": editor},
        )
        doc_id = conn.execute(
            text("INSERT INTO documents (project_id, slug, title) VALUES (:p, 'd1', 'D1') RETURNING id"),
            {"p": pid},
        ).scalar_one()
        sec_id = conn.execute(
            text(
                "INSERT INTO document_sections (document_id, project_id, heading_path, position, content_markdown, content_hash) "
                "VALUES (:d, :p, 'H1', 0, 'text', repeat('2', 64)) RETURNING id"
            ),
            {"d": doc_id, "p": pid},
        ).scalar_one()
        conn.execute(
            text(
                "INSERT INTO section_revisions (section_id, edited_by_user_id, source, status, base_content_hash, proposed_markdown) "
                "VALUES (:s, :ed, 'user', 'applied', repeat('2', 64), 'edited')"
            ),
            {"s": sec_id, "ed": editor},
        )

        # Deleting the non-owner editor must SET NULL cleanly without CheckViolation
        conn.execute(text("DELETE FROM users WHERE id = :ed"), {"ed": editor})


def test_review_important_orm_select_oauth_account_succeeds_under_app_role(auth_engine, app_engine):
    with auth_engine.begin() as conn:
        uid = conn.execute(
            text("INSERT INTO users (email, email_verified) VALUES ('orm_oa@test.dev', true) RETURNING id")
        ).scalar_one()
        conn.execute(
            text(
                "INSERT INTO oauth_accounts (user_id, provider, provider_account_id, encrypted_access_token) "
                "VALUES (:u, 'google', 'sub-999', 'secret-enc')"
            ),
            {"u": uid},
        )

    with rls_app_session(app_engine, uid) as s:
        accounts = s.scalars(select(OAuthAccount)).all()
        assert len(accounts) == 1
        assert accounts[0].provider == "google"

