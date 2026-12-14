import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, require_roles
from app.core.config import settings
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.db.session import get_db
from app.models.refresh_token import RefreshToken
from app.models.role import UserRole
from app.models.user import User
from app.repositories.refresh_token import RefreshTokenRepository
from app.repositories.user import UserRepository
from app.schemas.auth import TokenResponse, UserRegisterRequest
from app.schemas.user import UserRead

router = APIRouter(prefix="/auth", tags=["Authentication"])

_REFRESH_TTL = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
REFRESH_COOKIE_NAME = "refresh_token"
_DUMMY_HASH = "$2b$12$WDVwM8qSIHBGlL7m4qnwK.1m6CfU3f/EKq6dBCQ7yx5TYhYj1F/2W"


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        max_age=int(_REFRESH_TTL.total_seconds()),
        httponly=True,
        secure=True,
        samesite="strict",
        path="/api/v1/auth",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        httponly=True,
        secure=True,
        samesite="strict",
        path="/api/v1/auth",
    )


def _build_refresh_token(
    plain_token: str,
    user_id: uuid.UUID,
    request: Request,
) -> RefreshToken:
    now = datetime.now(UTC)
    return RefreshToken(
        token_hash=hash_refresh_token(plain_token),
        user_id=user_id,
        expires_at=now + _REFRESH_TTL,
        created_at=now,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: UserRegisterRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    user_repo = UserRepository(db)
    token_repo = RefreshTokenRepository(db)

    if await user_repo.get_by_email(data.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists",
        )

    user = User(
        email=data.email,
        display_name=data.display_name,
        hashed_password=hash_password(data.password),
    )
    await user_repo.create(user)

    access_token = create_access_token(
        subject=str(user.id),
        extra_claims={"role": user.role.value},
    )
    plain_refresh = generate_refresh_token()
    await token_repo.create(_build_refresh_token(plain_refresh, user.id, request))

    _set_refresh_cookie(response, plain_refresh)

    return TokenResponse(access_token=access_token)


@router.post("/login", response_model=TokenResponse)
async def login(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    user_repo = UserRepository(db)
    token_repo = RefreshTokenRepository(db)

    user = await user_repo.get_by_email(form_data.username)

    password_ok = verify_password(
        form_data.password,
        user.hashed_password if user else _DUMMY_HASH,
    )
    if not user or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    access_token = create_access_token(
        subject=str(user.id),
        extra_claims={"role": user.role.value},
    )
    plain_refresh = generate_refresh_token()
    await token_repo.create(_build_refresh_token(plain_refresh, user.id, request))

    _set_refresh_cookie(response, plain_refresh)

    return TokenResponse(access_token=access_token)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_tokens(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    token_repo = RefreshTokenRepository(db)
    user_repo = UserRepository(db)

    plain_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    if not plain_refresh:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token cookie is missing",
        )

    stored = await token_repo.get_by_hash(hash_refresh_token(plain_refresh))

    if stored is None:
        _clear_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token not found or already used",
        )

    now = datetime.now(UTC)
    if stored.expires_at.replace(tzinfo=UTC) < now:
        await token_repo.delete(stored.id)
        _clear_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired",
        )

    user_id = stored.user_id
    user = await user_repo.get_by_id(user_id)
    if user is None or not user.is_active:
        await token_repo.delete(stored.id)
        _clear_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User is not available",
        )

    await token_repo.delete(stored.id)

    access_token = create_access_token(
        subject=str(user_id),
        extra_claims={"role": user.role.value},
    )
    plain_refresh_new = generate_refresh_token()
    await token_repo.create(_build_refresh_token(plain_refresh_new, user_id, request))

    _set_refresh_cookie(response, plain_refresh_new)

    return TokenResponse(access_token=access_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> None:
    token_repo = RefreshTokenRepository(db)

    plain_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    if plain_refresh:
        stored = await token_repo.get_by_hash(hash_refresh_token(plain_refresh))
        if stored:
            await token_repo.delete(stored.id)

    _clear_refresh_cookie(response)


@router.get("/me", response_model=UserRead)
async def get_me(
    current_user: User = Depends(get_current_active_user),
) -> User:
    return current_user


@router.get("/admin/ping")
async def admin_ping(
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict[str, str]:
    return {"status": "ok", "admin": current_user.email}
