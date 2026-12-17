import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def test_pg18_uuidv7_and_three_seeded_system_templates(migration_engine):
    with migration_engine.connect() as conn:
        pg_ver = conn.execute(text("SHOW server_version_num")).scalar_one()
        assert int(pg_ver) >= 180000

        kinds = (
            conn.execute(
                text("SELECT kind FROM style_templates WHERE is_system = true ORDER BY kind")
            )
            .scalars()
            .all()
        )
        assert kinds == ["default", "google", "meta"]


@pytest.mark.parametrize(
    "bad_repo,bad_branch",
    [
        ("../etc/passwd", "main"),
        ("https://evil.com/foo/bar", "main"),
        ("tiangolo/fastapi", "--upload-pack=evil"),
        ("tiangolo/fastapi", "feat..escape"),
    ],
)
def test_project_git_injection_and_traversal_constraints_rejected(
    migration_engine, bad_repo, bad_branch
):
    with migration_engine.begin() as conn:
        uid = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('c1@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        tid = conn.execute(
            text("SELECT id FROM style_templates WHERE kind = 'default' AND is_system = true")
        ).scalar_one()
        with pytest.raises(IntegrityError):
            conn.execute(
                text(
                    """
                    INSERT INTO projects
                        (owner_id, style_template_id, name, repo_full_name, default_branch, ai_update_mode)
                    VALUES (:uid, :tid, 'Bad', :repo, :branch, 'auto_apply')
                    """
                ),
                {"uid": uid, "tid": tid, "repo": bad_repo, "branch": bad_branch},
            )


def test_xss_avatar_and_open_redirect_oauth_state_rejected(migration_engine):
    with migration_engine.begin() as conn:
        with pytest.raises(IntegrityError):
            conn.execute(
                text(
                    "INSERT INTO users (email, avatar_url) "
                    "VALUES ('xss@test.dev', 'javascript:alert(1)')"
                )
            )
    with migration_engine.begin() as conn:
        with pytest.raises(IntegrityError):
            conn.execute(
                text(
                    """
                    INSERT INTO oauth_states
                        (state_hash, provider, code_verifier, redirect_path, expires_at)
                    VALUES
                        (repeat('a', 64), 'github', repeat('v', 44), '//evil.com/phish', now() + interval '5 minutes')
                    """
                )
            )


def test_document_section_composite_fk_blocks_project_mismatch(migration_engine):
    with migration_engine.begin() as conn:
        u1 = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('fk1@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        tid = conn.execute(
            text("SELECT id FROM style_templates WHERE kind = 'default' AND is_system = true")
        ).scalar_one()
        p1 = conn.execute(
            text(
                "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                "VALUES (:u, :t, 'P1', 'org/repo1', 'auto_apply') RETURNING id"
            ),
            {"u": u1, "t": tid},
        ).scalar_one()
        p2 = conn.execute(
            text(
                "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                "VALUES (:u, :t, 'P2', 'org/repo2', 'auto_apply') RETURNING id"
            ),
            {"u": u1, "t": tid},
        ).scalar_one()
        doc1 = conn.execute(
            text(
                "INSERT INTO documents (project_id, slug, title) VALUES (:p, 'intro', 'Intro') RETURNING id"
            ),
            {"p": p1},
        ).scalar_one()

        with pytest.raises(IntegrityError):
            conn.execute(
                text(
                    """
                    INSERT INTO document_sections
                        (document_id, project_id, heading_path, position, content_markdown, content_hash)
                    VALUES (:doc1, :p2, 'Intro', 0, 'hello', repeat('b', 64))
                    """
                ),
                {"doc1": doc1, "p2": p2},
            )
