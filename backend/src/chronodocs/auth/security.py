from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from urllib.parse import urlsplit

from cryptography.fernet import Fernet


def hash_token(raw_token: str, secret: str) -> str:
    """Return a 64-char lowercase hex HMAC-SHA256 digest of a raw token."""
    return hmac.new(
        secret.encode("utf-8"),
        raw_token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def encrypt_token(plaintext: str, key: str) -> str:
    """Encrypt an OAuth token with Fernet."""
    if not key:
        raise RuntimeError("TOKEN_ENCRYPTION_KEY must be configured")
    return Fernet(key.encode("utf-8")).encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_token(ciphertext: str, key: str) -> str:
    """Decrypt an OAuth token with Fernet."""
    if not key:
        raise RuntimeError("TOKEN_ENCRYPTION_KEY must be configured")
    return Fernet(key.encode("utf-8")).decrypt(ciphertext.encode("utf-8")).decode("utf-8")


def generate_code_verifier() -> str:
    """Generate a PKCE code_verifier (43-128 chars)."""
    return secrets.token_urlsafe(64)


def generate_code_challenge(verifier: str) -> str:
    """Compute the S256 PKCE code_challenge for a verifier."""
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def validate_redirect_path(next_path: str | None) -> str:
    """Allow only safe relative paths starting with '/' (not '//' or '/\\')."""
    if not next_path or len(next_path) > 512:
        return "/"
    if any(ch in next_path for ch in ("\r", "\n", "\x00")):
        return "/"
    if not next_path.startswith("/") or next_path.startswith("//") or next_path.startswith("/\\"):
        return "/"
    parsed = urlsplit(next_path)
    if parsed.scheme or parsed.netloc:
        return "/"
    return next_path


def build_redirect_url(frontend_url: str, redirect_path: str) -> str:
    """Join FRONTEND_URL with a validated relative redirect_path."""
    safe_path = validate_redirect_path(redirect_path)
    return f"{frontend_url.rstrip('/')}{safe_path}"
