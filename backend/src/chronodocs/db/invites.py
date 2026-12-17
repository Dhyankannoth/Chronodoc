from __future__ import annotations

import hashlib
import hmac
import secrets
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session


# 32 unambiguous symbols (no 0/O/1/I) => 16 chars = 80 bits of CSPRNG entropy
_INVITE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generate_invite_code() -> str:
    chars = "".join(secrets.choice(_INVITE_ALPHABET) for _ in range(16))
    return f"{chars[0:4]}-{chars[4:8]}-{chars[8:12]}-{chars[12:16]}"


def hash_invite_code(raw_code: str, pepper: str) -> str:
    normalized = "".join(ch for ch in raw_code.upper() if ch.isalnum())
    return hmac.new(
        pepper.encode("utf-8"),
        normalized.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def redeem_invite_code(session: Session, raw_code: str, pepper: str) -> UUID:
    code_hash = hash_invite_code(raw_code, pepper)
    project_id = session.execute(
        text("SELECT redeem_project_invite(:code_hash)"),
        {"code_hash": code_hash},
    ).scalar_one()
    return project_id if isinstance(project_id, UUID) else UUID(str(project_id))
