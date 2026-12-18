"""Authentication endpoints: register, login, logout, and current user profile."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import AUTH_COOKIE_NAME, CSRF_COOKIE_NAME, get_current_user
from app.core.rate_limit import rate_limit_auth
from app.core.security import create_access_token, generate_csrf_token, hash_password, verify_password
from app.database.session import get_db
from app.models.user import RevokedToken, User
from app.schemas.user import AuthResponse, UserLogin, UserProfileOut, UserProfileUpdate, UserRegister

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_auth_cookies(response: Response, token: str, csrf_token: str) -> None:
    settings = get_settings()
    max_age = settings.access_token_expire_minutes * 60
    secure_cookie = settings.app_env == "production"
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=secure_cookie,
        max_age=max_age,
        path="/",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        samesite="lax",
        secure=secure_cookie,
        max_age=max_age,
        path="/",
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_auth)],
)
def register(payload: UserRegister, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    """Register a new traveler account with Argon2id password hashing."""
    normalized_email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    user = User(
        name=payload.name.strip(),
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role="user",
        preferred_language=payload.preferred_language,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token, _jti, _exp = create_access_token(subject=user.id, role=user.role)
    csrf_token = generate_csrf_token()
    _set_auth_cookies(response, token, csrf_token)

    return AuthResponse(
        access_token=token,
        csrf_token=csrf_token,
        user=UserProfileOut.model_validate(user),
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    dependencies=[Depends(rate_limit_auth)],
)
def login(payload: UserLogin, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    """Authenticate user credentials and issue a signed JWT + CSRF cookie."""
    normalized_email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token, _jti, _exp = create_access_token(subject=user.id, role=user.role)
    csrf_token = generate_csrf_token()
    _set_auth_cookies(response, token, csrf_token)

    return AuthResponse(
        access_token=token,
        csrf_token=csrf_token,
        user=UserProfileOut.model_validate(user),
    )


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Revoke the current JWT and clear auth cookies."""
    _ = current_user
    jti = getattr(request.state, "token_jti", None)
    exp = getattr(request.state, "token_exp", None) or datetime.now(timezone.utc)
    if jti:
        existing = db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
        if existing is None:
            db.add(RevokedToken(jti=jti, expires_at=exp))
            db.commit()

    response.delete_cookie(AUTH_COOKIE_NAME, path="/")
    response.delete_cookie(CSRF_COOKIE_NAME, path="/")
    return {"message": "Signed out successfully."}


@router.get("/me", response_model=UserProfileOut)
def get_me(current_user: User = Depends(get_current_user)) -> UserProfileOut:
    """Return the authenticated user's profile."""
    return UserProfileOut.model_validate(current_user)


@router.put("/me", response_model=UserProfileOut)
def update_me(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserProfileOut:
    """Update the authenticated user's display name or language preference."""
    if payload.name is not None:
        current_user.name = payload.name.strip()
    if payload.preferred_language is not None:
        current_user.preferred_language = payload.preferred_language
    db.commit()
    db.refresh(current_user)
    return UserProfileOut.model_validate(current_user)
