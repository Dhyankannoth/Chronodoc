import pytest
from sqlalchemy import create_engine, text

from chronodocs.db.session import (
    RuntimeRoleSecurityError,
    rls_app_session,
    verify_runtime_role_safety,
)


def test_verify_runtime_role_safety_rejects_superuser_and_role_mismatch(
    migration_engine, auth_engine, app_engine, worker_engine
):
    with pytest.raises(RuntimeRoleSecurityError):
        verify_runtime_role_safety(migration_engine, expected_role="chronodocs_app")

    with pytest.raises(RuntimeRoleSecurityError):
        verify_runtime_role_safety(auth_engine, expected_role="chronodocs_app")

    verify_runtime_role_safety(auth_engine, expected_role="chronodocs_auth")
    verify_runtime_role_safety(app_engine, expected_role="chronodocs_app")
    verify_runtime_role_safety(worker_engine, expected_role="chronodocs_worker")


def test_pooled_connection_does_not_leak_rls_user_context(db_settings, migration_engine):
    single_conn_engine = create_engine(db_settings.app_database_url, pool_size=1, max_overflow=0)
    try:
        with migration_engine.begin() as conn:
            uid = conn.execute(
                text(
                    "INSERT INTO users (email, email_verified) VALUES ('pool@test.dev', true) RETURNING id"
                )
            ).scalar_one()
            tid = conn.execute(
                text("SELECT id FROM style_templates WHERE kind = 'default' AND is_system = true")
            ).scalar_one()
            conn.execute(
                text(
                    "INSERT INTO projects (owner_id, style_template_id, name, repo_full_name, ai_update_mode) "
                    "VALUES (:u, :t, 'PoolProj', 'org/pool', 'auto_apply')"
                ),
                {"u": uid, "t": tid},
            )

        with rls_app_session(single_conn_engine, uid) as s1:
            assert s1.execute(text("SELECT count(*) FROM projects")).scalar_one() == 1

        # Reuse the exact same physical connection from the size-1 pool with raw connect()
        with single_conn_engine.connect() as raw_conn:
            leaked = raw_conn.execute(text("SELECT app_current_user_id()")).scalar_one()
            visible = raw_conn.execute(text("SELECT count(*) FROM projects")).scalar_one()
            assert leaked is None
            assert visible == 0
    finally:
        single_conn_engine.dispose()


def test_unauthenticated_app_session_reads_only_system_templates_without_uuid_cast_error(
    app_engine, migration_engine
):
    with migration_engine.begin() as conn:
        uid = conn.execute(
            text(
                "INSERT INTO users (email, email_verified) VALUES ('tmpl@test.dev', true) RETURNING id"
            )
        ).scalar_one()
        conn.execute(
            text(
                "INSERT INTO style_templates (created_by_user_id, kind, name, instructions_markdown, is_system) "
                "VALUES (:u, 'custom', 'Secret', 'Private rules', false)"
            ),
            {"u": uid},
        )

    with rls_app_session(app_engine, None) as session:
        names = session.execute(text("SELECT kind FROM style_templates ORDER BY kind")).scalars().all()
        assert names == ["default", "google", "meta"]
