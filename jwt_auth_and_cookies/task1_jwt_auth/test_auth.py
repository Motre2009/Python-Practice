from collections.abc import AsyncIterator

import pytest_asyncio
from app.core.security import decode_access_token
from app.db.session import get_db
from app.main import app
from app.models import Base
from app.models.role import UserRole
from app.repositories.user import UserRepository
from httpx import ASGITransport, AsyncClient, Response
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
REFRESH_URL = "/api/v1/auth/refresh"
LOGOUT_URL = "/api/v1/auth/logout"
ME_URL = "/api/v1/auth/me"
ADMIN_PING_URL = "/api/v1/auth/admin/ping"

USER = {
    "email": "user@example.com",
    "display_name": "Test User",
    "password": "supersecret123",
}


@pytest_asyncio.fixture
async def session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield factory
    await engine.dispose()


@pytest_asyncio.fixture
async def client(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncClient]:
    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="https://test") as test_client:
        yield test_client
    app.dependency_overrides.clear()


async def register(client: AsyncClient, email: str = USER["email"]) -> Response:
    return await client.post(REGISTER_URL, json={**USER, "email": email})


async def login(client: AsyncClient, email: str = USER["email"]) -> Response:
    return await client.post(
        LOGIN_URL,
        data={"username": email, "password": USER["password"]},
    )


async def test_register_sets_secure_cookie_and_hides_refresh_token(
    client: AsyncClient,
) -> None:
    response = await register(client)

    assert response.status_code == 201
    body = response.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"
    assert "refresh_token" not in body

    set_cookie_headers = response.headers.get_list("set-cookie")
    assert len(set_cookie_headers) == 1
    cookie = set_cookie_headers[0].lower()
    assert "refresh_token=" in cookie
    assert "httponly" in cookie
    assert "secure" in cookie
    assert "samesite=strict" in cookie
    assert "path=/api/v1/auth" in cookie
    assert client.cookies.get("refresh_token")


async def test_login_returns_access_token_and_refresh_cookie(
    client: AsyncClient,
) -> None:
    await register(client)
    client.cookies.clear()

    response = await login(client)

    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert "refresh_token" not in body
    assert client.cookies.get("refresh_token")


async def test_login_with_wrong_password_returns_401(client: AsyncClient) -> None:
    await register(client)
    client.cookies.clear()

    response = await client.post(
        LOGIN_URL,
        data={"username": USER["email"], "password": "wrong-password"},
    )

    assert response.status_code == 401


async def test_register_duplicate_email_returns_409(client: AsyncClient) -> None:
    await register(client)

    response = await register(client)

    assert response.status_code == 409


async def test_me_requires_and_accepts_access_token(client: AsyncClient) -> None:
    response = await register(client)
    access_token = response.json()["access_token"]

    unauthorized = await client.get(ME_URL)
    assert unauthorized.status_code == 401

    authorized = await client.get(
        ME_URL,
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert authorized.status_code == 200
    body = authorized.json()
    assert body["email"] == USER["email"]
    assert body["display_name"] == USER["display_name"]
    assert body["role"] == "user"
    assert body["is_active"] is True


async def test_refresh_rotates_cookie_and_rejects_old_token(
    client: AsyncClient,
) -> None:
    await register(client)
    old_refresh = client.cookies.get("refresh_token")
    assert old_refresh

    response = await client.post(REFRESH_URL)

    assert response.status_code == 200
    assert "refresh_token" not in response.json()
    new_refresh = client.cookies.get("refresh_token")
    assert new_refresh
    assert new_refresh != old_refresh

    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="https://test",
        cookies={"refresh_token": old_refresh},
    ) as replay_client:
        replay = await replay_client.post(REFRESH_URL)
    assert replay.status_code == 401

    again = await client.post(REFRESH_URL)
    assert again.status_code == 200


async def test_refresh_without_cookie_returns_401(client: AsyncClient) -> None:
    response = await client.post(REFRESH_URL)

    assert response.status_code == 401


async def test_logout_clears_cookie_and_revokes_refresh_token(
    client: AsyncClient,
) -> None:
    await register(client)

    response = await client.post(LOGOUT_URL)

    assert response.status_code == 204
    cookie = response.headers.get_list("set-cookie")[0].lower()
    assert "refresh_token=" in cookie
    assert "max-age=0" in cookie
    assert not client.cookies.get("refresh_token")

    after_logout = await client.post(REFRESH_URL)
    assert after_logout.status_code == 401


async def test_rbac_forbidden_for_regular_user_and_allowed_for_admin(
    client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    response = await register(client)
    access_token = response.json()["access_token"]

    forbidden = await client.get(
        ADMIN_PING_URL,
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert forbidden.status_code == 403

    async with session_factory() as session:
        user = await UserRepository(session).get_by_email(USER["email"])
        assert user is not None
        user.role = UserRole.ADMIN
        await session.commit()

    client.cookies.clear()
    login_response = await login(client)
    admin_access_token = login_response.json()["access_token"]

    payload = decode_access_token(admin_access_token)
    assert payload is not None
    assert payload["role"] == "admin"

    allowed = await client.get(
        ADMIN_PING_URL,
        headers={"Authorization": f"Bearer {admin_access_token}"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["admin"] == USER["email"]
