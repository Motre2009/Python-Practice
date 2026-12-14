from collections.abc import AsyncGenerator

import pytest_asyncio
from database import get_session
from httpx import ASGITransport, AsyncClient
from main import app
from models import Base
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient]:
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async def override_get_session() -> AsyncGenerator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client
    app.dependency_overrides.clear()
    await engine.dispose()


async def create_user(client: AsyncClient) -> int:
    response = await client.post(
        "/users",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "hashed_password": "secret",
        },
    )
    assert response.status_code == 201
    user_id: int = response.json()["id"]
    return user_id


async def test_create_user_and_task(client: AsyncClient) -> None:
    user_id = await create_user(client)

    response = await client.post(
        "/tasks",
        json={"title": "Write migration", "description": None, "owner_id": user_id},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "todo"
    assert body["tags"] == []


async def test_filter_tasks_by_status(client: AsyncClient) -> None:
    user_id = await create_user(client)
    first = await client.post("/tasks", json={"title": "First", "owner_id": user_id})
    await client.post("/tasks", json={"title": "Second", "owner_id": user_id})

    response = await client.patch(
        f"/tasks/{first.json()['id']}/status",
        json={"status": "done"},
    )
    assert response.status_code == 200

    filtered = await client.get("/tasks", params={"status": "done"})

    assert filtered.status_code == 200
    titles = [task["title"] for task in filtered.json()]
    assert titles == ["First"]


async def test_assign_tag_to_task(client: AsyncClient) -> None:
    user_id = await create_user(client)
    task = await client.post("/tasks", json={"title": "Tag me", "owner_id": user_id})
    tag = await client.post("/tags", json={"name": "python"})

    response = await client.post(f"/tasks/{task.json()['id']}/tags/{tag.json()['id']}")

    assert response.status_code == 200
    assert [item["name"] for item in response.json()["tags"]] == ["python"]
