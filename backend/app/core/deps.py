"""FastAPI authentication, authorization, and CSRF dependencies."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database.session import get_db
from app.models.user import RevokedToken, User

AUTH_COOKIE_NAME = "mahaexplore_access_token"
CSRF_COOKIE_NAME = "mahaexplore_csrf_token"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def _extract_bearer_token(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer" and parts[1].strip():
        return parts[1].strip()
    return None


def get_optional_user(
    request: Request,
    db: Session = Depends(get_db),
    authorization: Optional[str] = Header(default=None),
    access_cookie: Optional[str] = Cookie(default=None, alias=AUTH_COOKIE_NAME),
    csrf_cookie: Optional[str] = Cookie(default=None, alias=CSRF_COOKIE_NAME),
    x_csrf_token: Optional[str] = Header(default=None, alias="X-CSRF-Token"),
) -> Optional[User]:
    """Return authenticated User if valid token is provided; otherwise None."""
    bearer = _extract_bearer_token(authorization)
    token = bearer or access_cookie
    if not token:
        return None

    # Enforce double-submit CSRF protection when authenticating via cookie on state-changing requests.
    if bearer is None and access_cookie and request.method.upper() not in SAFE_METHODS:
        if not csrf_cookie or not x_csrf_token or csrf_cookie != x_csrf_token:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF verification failed.",
            )

    payload = decode_access_token(token)
    if not payload:
        return None

    jti = payload.get("jti")
    sub = payload.get("sub")
    if not jti or not sub:
        return None

    revoked = db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
    if revoked is not None:
        return None

    try:
        user_id = int(sub)
    except (TypeError, ValueError):
        return None

    user = db.get(User, user_id)
    if user is None:
        return None

    request.state.token_jti = jti
    exp = payload.get("exp")
    if isinstance(exp, (int, float)):
        request.state.token_exp = datetime.fromtimestamp(exp, tz=timezone.utc)
    return user


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    authorization: Optional[str] = Header(default=None),
    access_cookie: Optional[str] = Cookie(default=None, alias=AUTH_COOKIE_NAME),
    csrf_cookie: Optional[str] = Cookie(default=None, alias=CSRF_COOKIE_NAME),
    x_csrf_token: Optional[str] = Header(default=None, alias="X-CSRF-Token"),
) -> User:
    """Require an authenticated user or raise HTTP 401."""
    user = get_optional_user(
        request=request,
        db=db,
        authorization=authorization,
        access_cookie=access_cookie,
        csrf_cookie=csrf_cookie,
        x_csrf_token=x_csrf_token,
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Require an authenticated administrator or raise HTTP 403."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator permissions required.",
        )
    return current_user
