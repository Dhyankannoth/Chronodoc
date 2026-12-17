from __future__ import annotations

from datetime import datetime, timedelta, timezone
import secrets
from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
import httpx
import jwt
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from chronodocs.auth.security import (
    build_redirect_url,
    encrypt_token,
    generate_code_challenge,
    generate_code_verifier,
    hash_token,
    validate_redirect_path,
)
from chronodocs.config import AuthSettings, get_auth_settings, get_db_settings
from chronodocs.db.models import OAuthAccount, OAuthState, User, UserSession
from chronodocs.db.session import build_role_engines

router = APIRouter(prefix="/api/auth", tags=["auth"])

GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_USER_URL = "https://api.github.com/user"
GITHUB_EMAILS_URL = "https://api.github.com/user/emails"

GOOGLE_AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"

_OAUTH_STATE_TTL = timedelta(minutes=10)


def _get_auth_engine(request: Request) -> Engine:
    engines = getattr(request.app.state, "db_engines", None)
    if engines and "auth" in engines:
        return engines["auth"]
    fallback = build_role_engines(get_db_settings())
    request.app.state.db_engines = fallback
    return fallback["auth"]


async def _get_http_client(request: Request) -> httpx.AsyncClient:
    client = getattr(request.app.state, "http_client", None)
    if client is not None:
        return client
    return httpx.AsyncClient(
        timeout=httpx.Timeout(10.0, connect=5.0),
        limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
    )


def _sanitize_avatar_url(url: str | None) -> str | None:
    if not url or len(url) > 2048 or not url.startswith("https://"):
        return None
    return url


def _sanitize_name(name: str | None) -> str | None:
    if not name:
        return None
    cleaned = name.strip()
    return cleaned[:120] if cleaned else None


def _consume_oauth_state(
    db: Session,
    *,
    raw_state: str,
    provider: str,
    secret: str,
) -> tuple[str, str | None, str]:
    state_hash = hash_token(raw_state, secret)
    row = db.execute(
        delete(OAuthState)
        .where(OAuthState.state_hash == state_hash, OAuthState.provider == provider)
        .returning(
            OAuthState.code_verifier,
            OAuthState.nonce,
            OAuthState.redirect_path,
            OAuthState.expires_at,
        )
    ).first()
    if row is None or row.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OAuth state",
        )
    return row.code_verifier, row.nonce, row.redirect_path


def _upsert_user_and_oauth_account(
    db: Session,
    *,
    provider: str,
    provider_account_id: str,
    email: str,
    name: str | None,
    avatar_url: str | None,
    scopes: str | None,
    access_token: str | None,
    token_expires_at: datetime | None,
    encryption_key: str,
) -> User:
    normalized_email = email.strip().lower()
    safe_name = _sanitize_name(name)
    safe_avatar = _sanitize_avatar_url(avatar_url)

    account = db.execute(
        select(OAuthAccount).where(
            OAuthAccount.provider == provider,
            OAuthAccount.provider_account_id == provider_account_id,
        )
    ).scalar_one_or_none()

    user: User | None = None
    if account is not None:
        user = db.get(User, account.user_id)

    if user is None:
        user = db.execute(
            select(User).where(User.email == normalized_email)
        ).scalar_one_or_none()

    if user is None:
        user = User(
            email=normalized_email,
            email_verified=True,
            name=safe_name,
            avatar_url=safe_avatar,
        )
        db.add(user)
        db.flush()
    else:
        user.email_verified = True
        if safe_name is not None:
            user.name = safe_name
        if safe_avatar is not None:
            user.avatar_url = safe_avatar

    encrypted_token = (
        encrypt_token(access_token, encryption_key) if access_token else None
    )

    if account is None:
        account = db.execute(
            select(OAuthAccount).where(
                OAuthAccount.user_id == user.id,
                OAuthAccount.provider == provider,
            )
        ).scalar_one_or_none()

    if account is None:
        account = OAuthAccount(
            user_id=user.id,
            provider=provider,
            provider_account_id=provider_account_id,
            provider_email=normalized_email,
            provider_email_verified=True,
            scopes=scopes[:1024] if scopes else None,
            encrypted_access_token=encrypted_token,
            token_expires_at=token_expires_at,
        )
        db.add(account)
    else:
        account.provider_account_id = provider_account_id
        account.provider_email = normalized_email
        account.provider_email_verified = True
        account.scopes = scopes[:1024] if scopes else None
        if encrypted_token is not None:
            account.encrypted_access_token = encrypted_token
        account.token_expires_at = token_expires_at
        account.updated_at = datetime.now(timezone.utc)

    return user


def _create_session_and_redirect(
    db: Session,
    *,
    user: User,
    redirect_path: str,
    settings: AuthSettings,
) -> RedirectResponse:
    raw_session = secrets.token_urlsafe(32)
    token_hash = hash_token(raw_session, settings.session_secret_key)
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.session_ttl_days)

    db.add(
        UserSession(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
    )
    db.commit()

    target = build_redirect_url(settings.frontend_url, redirect_path)
    response = RedirectResponse(url=target, status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_session,
        httponly=True,
        samesite="lax",
        path="/",
        secure=settings.cookie_secure,
        max_age=settings.session_ttl_days * 86400,
    )
    return response


@router.get("/github")
def github_login(
    request: Request,
    next: str | None = None,
    settings: AuthSettings = Depends(get_auth_settings),
) -> RedirectResponse:
    raw_state = secrets.token_urlsafe(32)
    state_hash = hash_token(raw_state, settings.session_secret_key)
    code_verifier = generate_code_verifier()
    redirect_path = validate_redirect_path(next)
    expires_at = datetime.now(timezone.utc) + _OAUTH_STATE_TTL

    engine = _get_auth_engine(request)
    with Session(engine) as db:
        db.add(
            OAuthState(
                state_hash=state_hash,
                provider="github",
                code_verifier=code_verifier,
                nonce=None,
                redirect_path=redirect_path,
                expires_at=expires_at,
            )
        )
        db.commit()

    params = urlencode(
        {
            "client_id": settings.github_client_id,
            "redirect_uri": f"{settings.api_base_url.rstrip('/')}/api/auth/github/callback",
            "state": raw_state,
            "scope": "read:user user:email",
        }
    )
    return RedirectResponse(
        url=f"{GITHUB_AUTHORIZE_URL}?{params}",
        status_code=status.HTTP_302_FOUND,
    )


@router.get("/github/callback")
async def github_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    settings: AuthSettings = Depends(get_auth_settings),
) -> RedirectResponse:
    if error or not code or not state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing or invalid OAuth callback parameters",
        )

    engine = _get_auth_engine(request)
    with Session(engine) as db:
        _, _, redirect_path = _consume_oauth_state(
            db,
            raw_state=state,
            provider="github",
            secret=settings.session_secret_key,
        )
        db.commit()

    client = await _get_http_client(request)
    owns_client = getattr(request.app.state, "http_client", None) is None
    try:
        token_resp = await client.post(
            GITHUB_TOKEN_URL,
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.github_client_id,
                "client_secret": settings.github_client_secret,
                "code": code,
                "redirect_uri": f"{settings.api_base_url.rstrip('/')}/api/auth/github/callback",
            },
        )
        if token_resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to exchange GitHub authorization code",
            )
        token_data: dict[str, Any] = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="GitHub did not return an access token",
            )

        gh_headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github+json",
        }
        user_resp = await client.get(GITHUB_USER_URL, headers=gh_headers)
        emails_resp = await client.get(GITHUB_EMAILS_URL, headers=gh_headers)
        if user_resp.status_code != 200 or emails_resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to fetch GitHub user profile",
            )

        gh_user: dict[str, Any] = user_resp.json()
        gh_emails: list[dict[str, Any]] = emails_resp.json()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upstream GitHub OAuth request failed",
        ) from exc
    finally:
        if owns_client:
            await client.aclose()

    primary_verified = next(
        (
            e.get("email")
            for e in gh_emails
            if e.get("primary") is True and e.get("verified") is True and e.get("email")
        ),
        None,
    )
    if not primary_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verified primary GitHub email is required",
        )

    provider_account_id = str(gh_user.get("id", ""))
    if not provider_account_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="GitHub user ID missing",
        )

    with Session(engine) as db:
        user = _upsert_user_and_oauth_account(
            db,
            provider="github",
            provider_account_id=provider_account_id,
            email=primary_verified,
            name=gh_user.get("name") or gh_user.get("login"),
            avatar_url=gh_user.get("avatar_url"),
            scopes=token_data.get("scope"),
            access_token=access_token,
            token_expires_at=None,
            encryption_key=settings.token_encryption_key,
        )
        return _create_session_and_redirect(
            db,
            user=user,
            redirect_path=redirect_path,
            settings=settings,
        )


@router.get("/google")
def google_login(
    request: Request,
    next: str | None = None,
    settings: AuthSettings = Depends(get_auth_settings),
) -> RedirectResponse:
    raw_state = secrets.token_urlsafe(32)
    state_hash = hash_token(raw_state, settings.session_secret_key)
    code_verifier = generate_code_verifier()
    code_challenge = generate_code_challenge(code_verifier)
    nonce = secrets.token_urlsafe(24)
    redirect_path = validate_redirect_path(next)
    expires_at = datetime.now(timezone.utc) + _OAUTH_STATE_TTL

    engine = _get_auth_engine(request)
    with Session(engine) as db:
        db.add(
            OAuthState(
                state_hash=state_hash,
                provider="google",
                code_verifier=code_verifier,
                nonce=nonce,
                redirect_path=redirect_path,
                expires_at=expires_at,
            )
        )
        db.commit()

    params = urlencode(
        {
            "client_id": settings.google_client_id,
            "redirect_uri": f"{settings.api_base_url.rstrip('/')}/api/auth/google/callback",
            "response_type": "code",
            "scope": "openid email profile",
            "state": raw_state,
            "nonce": nonce,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }
    )
    return RedirectResponse(
        url=f"{GOOGLE_AUTHORIZE_URL}?{params}",
        status_code=status.HTTP_302_FOUND,
    )


async def _verify_google_id_token(
    client: httpx.AsyncClient,
    *,
    id_token: str,
    client_id: str,
    expected_nonce: str | None,
) -> dict[str, Any]:
    jwks_resp = await client.get(GOOGLE_JWKS_URL)
    if jwks_resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to fetch Google JWKS",
        )
    jwk_set = jwt.PyJWKSet.from_dict(jwks_resp.json())
    try:
        header = jwt.get_unverified_header(id_token)
        kid = header.get("kid")
        signing_key = next((k for k in jwk_set.keys if k.key_id == kid), None)
        if signing_key is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unknown Google signing key",
            )
        claims = jwt.decode(
            id_token,
            signing_key.key,
            algorithms=["RS256"],
            audience=client_id,
            issuer=["https://accounts.google.com", "accounts.google.com"],
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Google ID token",
        ) from exc

    if not expected_nonce or claims.get("nonce") != expected_nonce:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Google OIDC nonce",
        )
    if claims.get("email_verified") is not True or not claims.get("email"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verified Google email is required",
        )
    return claims


@router.get("/google/callback")
async def google_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    settings: AuthSettings = Depends(get_auth_settings),
) -> RedirectResponse:
    if error or not code or not state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing or invalid OAuth callback parameters",
        )

    engine = _get_auth_engine(request)
    with Session(engine) as db:
        code_verifier, expected_nonce, redirect_path = _consume_oauth_state(
            db,
            raw_state=state,
            provider="google",
            secret=settings.session_secret_key,
        )
        db.commit()

    client = await _get_http_client(request)
    owns_client = getattr(request.app.state, "http_client", None) is None
    try:
        token_resp = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "code": code,
                "code_verifier": code_verifier,
                "grant_type": "authorization_code",
                "redirect_uri": f"{settings.api_base_url.rstrip('/')}/api/auth/google/callback",
            },
        )
        if token_resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to exchange Google authorization code",
            )
        token_data: dict[str, Any] = token_resp.json()
        id_token = token_data.get("id_token")
        if not id_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Google did not return an ID token",
            )
        claims = await _verify_google_id_token(
            client,
            id_token=id_token,
            client_id=settings.google_client_id,
            expected_nonce=expected_nonce,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upstream Google OIDC request failed",
        ) from exc
    finally:
        if owns_client:
            await client.aclose()

    sub = str(claims.get("sub", ""))
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google subject claim missing",
        )

    expires_in = token_data.get("expires_in")
    token_expires_at = (
        datetime.now(timezone.utc) + timedelta(seconds=int(expires_in))
        if isinstance(expires_in, (int, float))
        else None
    )

    with Session(engine) as db:
        user = _upsert_user_and_oauth_account(
            db,
            provider="google",
            provider_account_id=sub,
            email=str(claims["email"]),
            name=claims.get("name"),
            avatar_url=claims.get("picture"),
            scopes=token_data.get("scope"),
            access_token=token_data.get("access_token"),
            token_expires_at=token_expires_at,
            encryption_key=settings.token_encryption_key,
        )
        return _create_session_and_redirect(
            db,
            user=user,
            redirect_path=redirect_path,
            settings=settings,
        )


@router.get("/me")
def get_current_user(
    request: Request,
    settings: AuthSettings = Depends(get_auth_settings),
) -> dict[str, Any]:
    raw_session = request.cookies.get(settings.session_cookie_name)
    if not raw_session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    token_hash = hash_token(raw_session, settings.session_secret_key)
    engine = _get_auth_engine(request)
    with Session(engine) as db:
        row = db.execute(
            select(User)
            .join(UserSession, UserSession.user_id == User.id)
            .where(
                UserSession.token_hash == token_hash,
                UserSession.expires_at > datetime.now(timezone.utc),
            )
        ).scalar_one_or_none()

    if row is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session")

    return {
        "id": str(row.id),
        "email": row.email,
        "email_verified": row.email_verified,
        "name": row.name,
        "avatar_url": row.avatar_url,
    }


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    settings: AuthSettings = Depends(get_auth_settings),
) -> dict[str, bool]:
    raw_session = request.cookies.get(settings.session_cookie_name)
    if raw_session:
        token_hash = hash_token(raw_session, settings.session_secret_key)
        engine = _get_auth_engine(request)
        with Session(engine) as db:
            db.execute(delete(UserSession).where(UserSession.token_hash == token_hash))
            db.commit()

    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )
    return {"ok": True}
