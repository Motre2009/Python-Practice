import asyncio
from collections.abc import AsyncIterator, Iterator

import pytest
from database import Base, get_db
from fastapi.testclient import TestClient
from main import app
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

test_engine = create_async_engine(
    "sqlite+aiosqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def override_get_db() -> AsyncIterator[AsyncSession]:
    async with TestingSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def prepare_database() -> Iterator[None]:
    async def create_tables() -> None:
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def drop_tables() -> None:
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)

    asyncio.run(create_tables())
    yield
    asyncio.run(drop_tables())


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


def create_user(
    client: TestClient,
    username: str = "alice",
    email: str = "alice@example.com",
) -> int:
    response = client.post("/users", json={"username": username, "email": email})
    assert response.status_code == 201
    user_id: int = response.json()["id"]
    return user_id


def create_tag(client: TestClient, name: str) -> int:
    response = client.post("/tags", json={"name": name})
    assert response.status_code == 201
    tag_id: int = response.json()["id"]
    return tag_id


def create_task(
    client: TestClient,
    owner_id: int,
    title: str = "Task",
    tag_ids: list[int] | None = None,
) -> int:
    payload = {"title": title, "owner_id": owner_id, "tag_ids": tag_ids or []}
    response = client.post("/tasks", json=payload)
    assert response.status_code == 201
    task_id: int = response.json()["id"]
    return task_id


def test_create_and_list_users(client: TestClient) -> None:
    response = client.post("/users", json={"username": "alice", "email": "alice@example.com"})
    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "alice"
    assert body["email"] == "alice@example.com"
    assert body["is_active"] is True
    assert body["created_at"]

    listing = client.get("/users")
    assert listing.status_code == 200
    assert [user["username"] for user in listing.json()] == ["alice"]


def test_create_user_rejects_invalid_email(client: TestClient) -> None:
    response = client.post("/users", json={"username": "bob", "email": "not-an-email"})
    assert response.status_code == 422


def test_get_user_with_tasks(client: TestClient) -> None:
    user_id = create_user(client)
    tag_id = create_tag(client, "backend")
    create_task(client, user_id, "First", [tag_id])

    response = client.get(f"/users/{user_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == user_id
    assert len(body["tasks"]) == 1
    assert body["tasks"][0]["owner"]["id"] == user_id
    assert body["tasks"][0]["tags"] == [{"id": tag_id, "name": "backend"}]


def test_get_user_not_found(client: TestClient) -> None:
    assert client.get("/users/9999").status_code == 404


def test_create_and_list_tags(client: TestClient) -> None:
    first = client.post("/tags", json={"name": "urgent"})
    assert first.status_code == 201
    assert first.json()["name"] == "urgent"
    client.post("/tags", json={"name": "backend"})

    response = client.get("/tags")
    assert response.status_code == 200
    assert [tag["name"] for tag in response.json()] == ["urgent", "backend"]


def test_create_task_with_tags(client: TestClient) -> None:
    user_id = create_user(client)
    tag_id = create_tag(client, "api")

    response = client.post(
        "/tasks",
        json={
            "title": "Write API",
            "description": "Details",
            "priority": 5,
            "owner_id": user_id,
            "tag_ids": [tag_id],
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Write API"
    assert body["description"] == "Details"
    assert body["priority"] == 5
    assert body["status"] == "todo"
    assert body["owner"]["id"] == user_id
    assert body["tags"] == [{"id": tag_id, "name": "api"}]
    assert body["created_at"]
    assert body["updated_at"]


def test_create_task_with_unknown_owner(client: TestClient) -> None:
    response = client.post("/tasks", json={"title": "Orphan", "owner_id": 999, "tag_ids": []})
    assert response.status_code == 404


def test_list_tasks_filter_and_pagination(client: TestClient) -> None:
    user_id = create_user(client)
    create_task(client, user_id, "First")
    second = create_task(client, user_id, "Second")
    create_task(client, user_id, "Third")

    patched = client.patch(f"/tasks/{second}", json={"status": "done"})
    assert patched.status_code == 200
    assert patched.json()["status"] == "done"

    done = client.get("/tasks", params={"status": "done"})
    assert done.status_code == 200
    assert [task["id"] for task in done.json()] == [second]

    in_progress = client.get("/tasks", params={"status": "in_progress"})
    assert in_progress.status_code == 200
    assert in_progress.json() == []

    page = client.get("/tasks", params={"offset": 1, "limit": 1})
    assert page.status_code == 200
    assert [task["id"] for task in page.json()] == [second]

    assert client.get("/tasks", params={"limit": 0}).status_code == 422
    assert client.get("/tasks", params={"limit": 101}).status_code == 422
    assert client.get("/tasks", params={"offset": -1}).status_code == 422
    assert client.get("/tasks/9999").status_code == 404


def test_patch_task_updates_fields_and_tags(client: TestClient) -> None:
    user_id = create_user(client)
    old_tag = create_tag(client, "old")
    new_tag = create_tag(client, "new")
    task_id = create_task(client, user_id, "Old title", [old_tag])

    response = client.patch(
        f"/tasks/{task_id}",
        json={
            "title": "New title",
            "description": "Changed",
            "status": "in_progress",
            "priority": 9,
            "tag_ids": [new_tag],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "New title"
    assert body["description"] == "Changed"
    assert body["status"] == "in_progress"
    assert body["priority"] == 9
    assert body["tags"] == [{"id": new_tag, "name": "new"}]

    cleared = client.patch(f"/tasks/{task_id}", json={"description": None})
    assert cleared.status_code == 200
    assert cleared.json()["description"] is None

    assert client.patch("/tasks/9999", json={"title": "Nope"}).status_code == 404


def test_delete_task(client: TestClient) -> None:
    user_id = create_user(client)
    task_id = create_task(client, user_id, "Delete me")

    response = client.delete(f"/tasks/{task_id}")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/tasks/{task_id}").status_code == 404
    assert client.delete(f"/tasks/{task_id}").status_code == 404


def test_user_task_stats(client: TestClient) -> None:
    user_id = create_user(client)
    create_task(client, user_id, "Todo one")
    create_task(client, user_id, "Todo two")
    in_progress = create_task(client, user_id, "In progress")
    done = create_task(client, user_id, "Done")

    client.patch(f"/tasks/{in_progress}", json={"status": "in_progress"})
    client.patch(f"/tasks/{done}", json={"status": "done"})

    response = client.get(f"/users/{user_id}/tasks/stats")
    assert response.status_code == 200
    assert response.json() == {"todo": 2, "in_progress": 1, "done": 1}
    assert client.get("/users/9999/tasks/stats").status_code == 404
