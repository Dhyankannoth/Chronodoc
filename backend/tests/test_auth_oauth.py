"""TDD Red-phase test suite for OAuth (GitHub & Google OIDC) authentication."""

from __future__ import annotations

import asyncio
import json
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx
import jwt
import pytest
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import text

from chronodocs.main import app


# ---------------------------------------------------------------------------
# Helpers & Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _oauth_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Configure deterministic OAuth & encryption env vars for tests."""
    fernet_key = Fernet.generate_key().decode()
    monkeypatch.setenv("TOKEN_ENCRYPTION_KEY", fernet_key)
    monkeypatch.setenv("SESSION_SECRET_KEY", "test-session-secret-key-at-least-32-bytes")
    monkeypatch.setenv("GITHUB_CLIENT_ID", "test-gh-client-id")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "test-gh-client-secret")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-google-client-secret")
    monkeypatch.setenv("API_BASE_URL", "http://localhost:8000")
    monkeypatch.setenv("FRONTEND_URL", "http://localhost:5173")
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setenv("SESSION_COOKIE_NAME", "chronodocs_session")


def _generate_rsa_jwk() -> tuple[rsa.RSAPrivateKey, dict[str, Any]]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key()))
    public_jwk["kid"] = "test-google-kid-1"
    public_jwk["use"] = "sig"
    public_jwk["alg"] = "RS256"
    return private_key, {"keys": [public_jwk]}


def _make_google_id_token(
    private_key: rsa.RSAPrivateKey,
    *,
    sub: str = "google-sub-123",
    email: str = "alice@example.com",
    email_verified: bool = True,
    nonce: str,
    aud: str = "test-google-client-id",
) -> str:
    import time

    now = int(time.time())
    payload = {
        "iss": "https://accounts.google.com",
        "aud": aud,
        "sub": sub,
        "email": email,
        "email_verified": email_verified,
        "name": "Alice Example",
        "nonce": nonce,
        "iat": now,
        "exp": now + 3600,
    }
    return jwt.encode(payload, private_key, algorithm="RS256", headers={"kid": "test-google-kid-1"})


def _mock_httpx_async_client(
    monkeypatch: pytest.MonkeyPatch,
    handler: Any,
) -> None:
    """Patch httpx.AsyncClient so outbound OAuth HTTP calls use MockTransport."""
    transport = httpx.MockTransport(handler)
    original_init = httpx.AsyncClient.__init__

    def _patched_init(self: httpx.AsyncClient, *args: Any, **kwargs: Any) -> None:
        kwargs["transport"] = transport
        original_init(self, *args, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "__init__", _patched_init)


def _extract_set_cookie_headers(response: httpx.Response) -> list[str]:
    return [v for k, v in response.headers.multi_items() if k.lower() == "set-cookie"]


# ---------------------------------------------------------------------------
# 1. App & Contract: GitHub OAuth
# ---------------------------------------------------------------------------


def test_github_login_redirects_with_required_params(migration_engine: Any) -> None:
    with TestClient(app, follow_redirects=False) as client:
        resp = client.get("/api/auth/github")

    assert resp.status_code in (302, 307)
    location = resp.headers["location"]
    parsed = urlparse(location)
    assert parsed.scheme == "https"
    assert parsed.netloc == "github.com"
    assert parsed.path == "/login/oauth/authorize"

    qs = parse_qs(parsed.query)
    assert qs["client_id"] == ["test-gh-client-id"]
    assert "redirect_uri" in qs and qs["redirect_uri"][0].endswith("/api/auth/github/callback")
    assert "state" in qs and len(qs["state"][0]) >= 16
    assert "scope" in qs and len(qs["scope"][0]) > 0


def test_github_callback_creates_user_sets_cookie_and_redirects(
    monkeypatch: pytest.MonkeyPatch,
    migration_engine: Any,
) -> None:
    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "github.com" and request.url.path == "/login/oauth/access_token":
            return httpx.Response(
                200,
                json={"access_token": "gho_secret_token_123", "token_type": "bearer", "scope": "read:user,user:email"},
            )
        if request.url.host == "api.github.com" and request.url.path == "/user":
            return httpx.Response(
                200,
                json={"id": 4242, "login": "octocat", "name": "Octo Cat", "avatar_url": "https://avatars.example.com/1"},
            )
        if request.url.host == "api.github.com" and request.url.path == "/user/emails":
            return httpx.Response(
                200,
                json=[{"email": "octo@example.com", "primary": True, "verified": True}],
            )
        return httpx.Response(404, json={"error": "unexpected"})

    _mock_httpx_async_client(monkeypatch, gh_handler)

    with TestClient(app, follow_redirects=False) as client:
        login_resp = client.get("/api/auth/github")
        state = parse_qs(urlparse(login_resp.headers["location"]).query)["state"][0]

        cb_resp = client.get("/api/auth/github/callback", params={"code": "gh-auth-code", "state": state})

    assert cb_resp.status_code in (302, 307)
    assert cb_resp.headers["location"].startswith("http://localhost:5173")

    cookies = _extract_set_cookie_headers(cb_resp)
    session_cookies = [c for c in cookies if "chronodocs_session=" in c]
    assert len(session_cookies) == 1
    cookie_str = session_cookies[0].lower()
    assert "httponly" in cookie_str
    assert "path=/" in cookie_str
    assert "samesite=lax" in cookie_str or "samesite=strict" in cookie_str


# ---------------------------------------------------------------------------
# 2. App & Contract: Google OIDC (PKCE + Nonce)
# ---------------------------------------------------------------------------


def test_google_login_redirects_with_pkce_and_nonce(migration_engine: Any) -> None:
    with TestClient(app, follow_redirects=False) as client:
        resp = client.get("/api/auth/google")

    assert resp.status_code in (302, 307)
    parsed = urlparse(resp.headers["location"])
    assert parsed.scheme == "https"
    assert parsed.netloc == "accounts.google.com"

    qs = parse_qs(parsed.query)
    assert qs["client_id"] == ["test-google-client-id"]
    assert "redirect_uri" in qs and qs["redirect_uri"][0].endswith("/api/auth/google/callback")
    assert "state" in qs and len(qs["state"][0]) >= 16
    assert "nonce" in qs and len(qs["nonce"][0]) >= 16
    assert "code_challenge" in qs and len(qs["code_challenge"][0]) >= 32
    assert qs.get("code_challenge_method") == ["S256"]
    assert "scope" in qs
    scopes = set(qs["scope"][0].split())
    assert {"openid", "email", "profile"}.issubset(scopes)


def test_google_callback_verifies_pkce_and_id_token(
    monkeypatch: pytest.MonkeyPatch,
    migration_engine: Any,
) -> None:
    private_key, jwks = _generate_rsa_jwk()
    captured_nonce: dict[str, str] = {}
    captured_token_body: dict[str, str] = {}

    def google_handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "oauth2.googleapis.com" and request.url.path == "/token":
            body = parse_qs(request.content.decode())
            for k, v in body.items():
                captured_token_body[k] = v[0]
            id_token = _make_google_id_token(private_key, nonce=captured_nonce["nonce"])
            return httpx.Response(
                200,
                json={
                    "access_token": "ya29.google_access_token",
                    "refresh_token": "1//google_refresh_token",
                    "id_token": id_token,
                    "token_type": "Bearer",
                    "expires_in": 3600,
                },
            )
        if request.url.host == "www.googleapis.com" and "certs" in request.url.path:
            return httpx.Response(200, json=jwks)
        return httpx.Response(404, json={"error": "unexpected"})

    _mock_httpx_async_client(monkeypatch, google_handler)

    with TestClient(app, follow_redirects=False) as client:
        login_resp = client.get("/api/auth/google")
        qs = parse_qs(urlparse(login_resp.headers["location"]).query)
        state = qs["state"][0]
        captured_nonce["nonce"] = qs["nonce"][0]

        cb_resp = client.get("/api/auth/google/callback", params={"code": "google-code", "state": state})

    assert cb_resp.status_code in (302, 307)
    assert cb_resp.headers["location"].startswith("http://localhost:5173")
    assert "code_verifier" in captured_token_body and len(captured_token_body["code_verifier"]) >= 32

    cookies = _extract_set_cookie_headers(cb_resp)
    assert any("chronodocs_session=" in c and "httponly" in c.lower() for c in cookies)


# ---------------------------------------------------------------------------
# 3. /api/auth/me & /api/auth/logout
# ---------------------------------------------------------------------------


def test_me_requires_auth_and_logout_revokes_session(
    monkeypatch: pytest.MonkeyPatch,
    migration_engine: Any,
) -> None:
    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/login/oauth/access_token":
            return httpx.Response(200, json={"access_token": "gho_tok", "token_type": "bearer"})
        if request.url.path == "/user":
            return httpx.Response(200, json={"id": 999, "login": "dev", "name": "Dev User"})
        if request.url.path == "/user/emails":
            return httpx.Response(200, json=[{"email": "dev@example.com", "primary": True, "verified": True}])
        return httpx.Response(404)

    _mock_httpx_async_client(monkeypatch, gh_handler)

    with TestClient(app, follow_redirects=False) as client:
        assert client.get("/api/auth/me").status_code == 401

        login_resp = client.get("/api/auth/github")
        state = parse_qs(urlparse(login_resp.headers["location"]).query)["state"][0]
        cb_resp = client.get("/api/auth/github/callback", params={"code": "ok", "state": state})
        assert cb_resp.status_code in (302, 307)

        me_resp = client.get("/api/auth/me")
        assert me_resp.status_code == 200
        assert me_resp.json()["email"] == "dev@example.com"

        logout_resp = client.post("/api/auth/logout")
        assert logout_resp.status_code in (200, 204)

        assert client.get("/api/auth/me").status_code == 401


# ---------------------------------------------------------------------------
# 4. Security Tests
# ---------------------------------------------------------------------------


def test_callback_rejects_missing_or_mismatched_state(migration_engine: Any) -> None:
    with TestClient(app, follow_redirects=False) as client:
        resp_missing = client.get("/api/auth/github/callback", params={"code": "abc"})
        assert resp_missing.status_code in (400, 403)

        resp_bad = client.get("/api/auth/github/callback", params={"code": "abc", "state": "forged-state"})
        assert resp_bad.status_code in (400, 403)


def test_state_cannot_be_replayed_twice(
    monkeypatch: pytest.MonkeyPatch,
    migration_engine: Any,
) -> None:
    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/login/oauth/access_token":
            return httpx.Response(200, json={"access_token": "gho_tok", "token_type": "bearer"})
        if request.url.path == "/user":
            return httpx.Response(200, json={"id": 101, "login": "replay", "name": "Replay"})
        if request.url.path == "/user/emails":
            return httpx.Response(200, json=[{"email": "replay@example.com", "primary": True, "verified": True}])
        return httpx.Response(404)

    _mock_httpx_async_client(monkeypatch, gh_handler)

    with TestClient(app, follow_redirects=False) as client:
        state = parse_qs(urlparse(client.get("/api/auth/github").headers["location"]).query)["state"][0]
        first = client.get("/api/auth/github/callback", params={"code": "c1", "state": state})
        assert first.status_code in (302, 307)

        second = client.get("/api/auth/github/callback", params={"code": "c1", "state": state})
        assert second.status_code in (400, 403)


def test_open_redirect_prevented(
    monkeypatch: pytest.MonkeyPatch,
    migration_engine: Any,
) -> None:
    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/login/oauth/access_token":
            return httpx.Response(200, json={"access_token": "gho_tok", "token_type": "bearer"})
        if request.url.path == "/user":
            return httpx.Response(200, json={"id": 202, "login": "redir", "name": "Redir"})
        if request.url.path == "/user/emails":
            return httpx.Response(200, json=[{"email": "redir@example.com", "primary": True, "verified": True}])
        return httpx.Response(404)

    _mock_httpx_async_client(monkeypatch, gh_handler)

    with TestClient(app, follow_redirects=False) as client:
        login_resp = client.get("/api/auth/github", params={"next": "https://evil.com/phish"})
        if login_resp.status_code in (302, 307):
            state = parse_qs(urlparse(login_resp.headers["location"]).query)["state"][0]
            cb_resp = client.get("/api/auth/github/callback", params={"code": "c2", "state": state})
            if cb_resp.status_code in (302, 307):
                assert "evil.com" not in cb_resp.headers["location"]
        else:
            assert login_resp.status_code in (400, 422)


def test_oauth_tokens_stored_encrypted_in_db(
    monkeypatch: pytest.MonkeyPatch,
    migration_engine: Any,
) -> None:
    raw_token = "gho_plaintext_secret_should_never_appear_in_db"

    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/login/oauth/access_token":
            return httpx.Response(200, json={"access_token": raw_token, "token_type": "bearer"})
        if request.url.path == "/user":
            return httpx.Response(200, json={"id": 303, "login": "enc", "name": "Enc"})
        if request.url.path == "/user/emails":
            return httpx.Response(200, json=[{"email": "enc@example.com", "primary": True, "verified": True}])
        return httpx.Response(404)

    _mock_httpx_async_client(monkeypatch, gh_handler)

    with TestClient(app, follow_redirects=False) as client:
        state = parse_qs(urlparse(client.get("/api/auth/github").headers["location"]).query)["state"][0]
        cb_resp = client.get("/api/auth/github/callback", params={"code": "c3", "state": state})
        assert cb_resp.status_code in (302, 307)

    with migration_engine.connect() as conn:
        row = conn.execute(text("SELECT encrypted_access_token FROM oauth_accounts LIMIT 1")).fetchone()
    assert row is not None
    assert row[0] is not None
    assert raw_token not in str(row[0])


def test_unverified_email_rejected(
    monkeypatch: pytest.MonkeyPatch,
    migration_engine: Any,
) -> None:
    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/login/oauth/access_token":
            return httpx.Response(200, json={"access_token": "gho_tok", "token_type": "bearer"})
        if request.url.path == "/user":
            return httpx.Response(200, json={"id": 404, "login": "unverified", "name": "Unverified"})
        if request.url.path == "/user/emails":
            return httpx.Response(200, json=[{"email": "unverified@example.com", "primary": True, "verified": False}])
        return httpx.Response(404)

    _mock_httpx_async_client(monkeypatch, gh_handler)

    with TestClient(app, follow_redirects=False) as client:
        state = parse_qs(urlparse(client.get("/api/auth/github").headers["location"]).query)["state"][0]
        cb_resp = client.get("/api/auth/github/callback", params={"code": "c4", "state": state})
        assert cb_resp.status_code in (400, 403)
        assert client.get("/api/auth/me").status_code == 401


def test_invalid_provider_code_returns_400_or_401_not_500(
    monkeypatch: pytest.MonkeyPatch,
    migration_engine: Any,
) -> None:
    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/login/oauth/access_token":
            return httpx.Response(400, json={"error": "bad_verification_code"})
        return httpx.Response(404)

    _mock_httpx_async_client(monkeypatch, gh_handler)

    with TestClient(app, follow_redirects=False) as client:
        state = parse_qs(urlparse(client.get("/api/auth/github").headers["location"]).query)["state"][0]
        cb_resp = client.get("/api/auth/github/callback", params={"code": "expired", "state": state})
        assert cb_resp.status_code in (400, 401)


# ---------------------------------------------------------------------------
# 5. High-Traffic / Concurrency
# ---------------------------------------------------------------------------


def test_concurrent_oauth_state_generation_is_unique(migration_engine: Any) -> None:
    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://localhost:8000", follow_redirects=False) as ac:
            gh_tasks = [ac.get("/api/auth/github") for _ in range(15)]
            google_tasks = [ac.get("/api/auth/google") for _ in range(15)]
            responses = await asyncio.gather(*gh_tasks, *google_tasks)

        states: list[str] = []
        for r in responses:
            assert r.status_code in (302, 307)
            state = parse_qs(urlparse(r.headers["location"]).query)["state"][0]
            states.append(state)

        assert len(states) == 30
        assert len(set(states)) == 30

    asyncio.run(_run())
