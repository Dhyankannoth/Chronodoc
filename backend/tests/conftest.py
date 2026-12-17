from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text

from chronodocs.config import DatabaseSettings, get_db_settings


_ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


@pytest.fixture(scope="session")
def db_settings() -> DatabaseSettings:
    get_db_settings.cache_clear()
    return get_db_settings()


@pytest.fixture(scope="session")
def migrated_db(db_settings: DatabaseSettings) -> None:
    cfg = Config(str(_ALEMBIC_INI))
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")


@pytest.fixture(scope="session")
def migration_engine(db_settings: DatabaseSettings, migrated_db: None) -> Iterator[Engine]:
    engine = create_engine(db_settings.migration_database_url, future=True)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def auth_engine(db_settings: DatabaseSettings, migrated_db: None) -> Iterator[Engine]:
    engine = create_engine(db_settings.auth_database_url, future=True)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def app_engine(db_settings: DatabaseSettings, migrated_db: None) -> Iterator[Engine]:
    engine = create_engine(db_settings.app_database_url, future=True)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def worker_engine(db_settings: DatabaseSettings, migrated_db: None) -> Iterator[Engine]:
    engine = create_engine(db_settings.worker_database_url, future=True)
    yield engine
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_database(request: pytest.FixtureRequest) -> Iterator[None]:
    yield
    if "migration_engine" not in request.fixturenames and not any(
        f in request.fixturenames for f in ("auth_engine", "app_engine", "worker_engine")
    ):
        return
    engine: Engine = request.getfixturevalue("migration_engine")
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                TRUNCATE TABLE
                    section_revisions,
                    pr_sync_jobs,
                    document_sections,
                    documents,
                    quota_events,
                    project_invites,
                    project_members,
                    projects,
                    user_sessions,
                    oauth_states,
                    oauth_accounts
                CASCADE
                """
            )
        )
        conn.execute(text("DELETE FROM style_templates WHERE is_system = false"))
        conn.execute(text("DELETE FROM users"))
