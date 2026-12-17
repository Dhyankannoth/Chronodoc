from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from chronodocs.config import DatabaseSettings


class RuntimeRoleSecurityError(RuntimeError):
    """Raised when a runtime engine connects as a superuser, BYPASSRLS, or unexpected role."""


def build_role_engines(settings: DatabaseSettings) -> dict[str, Engine]:
    return {
        "auth": create_engine(settings.auth_database_url, future=True, pool_pre_ping=True),
        "app": create_engine(settings.app_database_url, future=True, pool_pre_ping=True),
        "worker": create_engine(settings.worker_database_url, future=True, pool_pre_ping=True),
    }


def verify_runtime_role_safety(engine: Engine, expected_role: str) -> None:
    with engine.connect() as conn:
        row = conn.execute(
            text(
                """
                SELECT current_user, rolsuper, rolbypassrls
                FROM pg_catalog.pg_roles
                WHERE rolname = current_user
                """
            )
        ).one()
        current_role, is_superuser, has_bypassrls = row[0], bool(row[1]), bool(row[2])

    if is_superuser or has_bypassrls or current_role != expected_role:
        raise RuntimeRoleSecurityError(
            f"Unsafe database role configuration: expected non-superuser NOBYPASSRLS role "
            f"'{expected_role}', got role='{current_role}' "
            f"(rolsuper={is_superuser}, rolbypassrls={has_bypassrls})"
        )


@contextmanager
def rls_app_session(app_engine: Engine, user_id: UUID | None) -> Iterator[Session]:
    """Open a transaction-scoped Session with parameterized transaction-local RLS user context."""
    with Session(app_engine) as session:
        with session.begin():
            session.execute(
                text("SELECT pg_catalog.set_config('app.current_user_id', :uid, true)"),
                {"uid": str(user_id) if user_id is not None else ""},
            )
            yield session
