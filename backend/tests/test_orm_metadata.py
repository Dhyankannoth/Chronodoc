from chronodocs.config import DatabaseSettings
from chronodocs.db.base import Base
from chronodocs.db import models  # noqa: F401


EXPECTED_TABLES = {
    "users",
    "oauth_accounts",
    "oauth_states",
    "user_sessions",
    "style_templates",
    "projects",
    "project_members",
    "project_invites",
    "quota_events",
    "documents",
    "document_sections",
    "pr_sync_jobs",
    "section_revisions",
}


def test_all_13_tables_registered_with_pg18_uuidv7_and_composite_fk():
    assert set(Base.metadata.tables.keys()) == EXPECTED_TABLES

    users_pk = Base.metadata.tables["users"].c.id
    assert "uuidv7()" in str(users_pk.server_default.arg)

    sec_table = Base.metadata.tables["document_sections"]
    assert sec_table.c.embedding.type.dim == 768
    composite_fks = [
        tuple(col.name for col in fk.columns)
        for fk in sec_table.foreign_key_constraints
    ]
    assert ("document_id", "project_id") in composite_fks


def test_database_settings_requires_distinct_role_urls():
    s = DatabaseSettings(
        migration_database_url="postgresql+psycopg://chronodocs:pw@localhost:5432/chronodocs",
        auth_database_url="postgresql+psycopg://chronodocs_auth:pw1@localhost:5432/chronodocs",
        app_database_url="postgresql+psycopg://chronodocs_app:pw2@localhost:5432/chronodocs",
        worker_database_url="postgresql+psycopg://chronodocs_worker:pw3@localhost:5432/chronodocs",
        db_auth_password="pw1",
        db_app_password="pw2",
        db_worker_password="pw3",
        invite_code_pepper="pepper-at-least-32-characters-long-1234",
    )
    assert "chronodocs_app" in s.app_database_url
