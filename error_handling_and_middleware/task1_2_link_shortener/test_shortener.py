import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app, base_url="http://localhost")


@pytest.fixture(autouse=True)
def reset_rate_limiter() -> Iterator[None]:
    app.middleware_stack = app.build_middleware_stack()
    yield


def test_create_and_redirect() -> None:
    resp = client.post("/shorten", json={"original_url": "https://example.com"})
    assert resp.status_code == 201
    data = resp.json()
    assert "short_code" in data
    assert data["original_url"] == "https://example.com"

    redirect_resp = client.get(f"/{data['short_code']}", follow_redirects=False)
    assert redirect_resp.status_code in (302, 307)
    assert redirect_resp.headers["location"] == "https://example.com"


def test_not_found() -> None:
    resp = client.get("/nonexistent")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"] == "LINK_NOT_FOUND"
    assert body["message"] == "Посилання з кодом 'nonexistent' не знайдено"


def test_admin_forbidden() -> None:
    resp = client.get("/admin/links")
    assert resp.status_code == 403


def test_request_id_header() -> None:
    resp = client.get("/nonexistent")
    assert "X-Request-ID" in resp.headers
    uuid.UUID(resp.headers["X-Request-ID"])


def test_custom_alias_conflict() -> None:
    payload = {"original_url": "https://example.com", "custom_alias": "my-link"}
    assert client.post("/shorten", json=payload).status_code == 201
    resp = client.post("/shorten", json=payload)
    assert resp.status_code == 400


def test_validation_errors() -> None:
    resp = client.post(
        "/shorten",
        json={"original_url": "not-a-url", "custom_alias": "ab"},
    )
    assert resp.status_code == 422
    errors = resp.json()["errors"]
    assert errors["original_url"].startswith("Input should be a valid URL")
    assert errors["custom_alias"] == "String should have at least 3 characters"


def test_admin_access_with_key() -> None:
    headers = {"X-Admin-Key": "admin-secret-2024"}
    resp = client.get("/admin/links", headers=headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_delete_link() -> None:
    headers = {"X-Admin-Key": "admin-secret-2024"}
    created = client.post(
        "/shorten",
        json={"original_url": "https://example.com", "custom_alias": "delete-me"},
    )
    assert created.status_code == 201
    deleted = client.delete("/admin/links/delete-me", headers=headers)
    assert deleted.status_code == 204
    assert client.get("/delete-me", follow_redirects=False).status_code == 404


def test_rate_limit_returns_429() -> None:
    for _ in range(10):
        assert client.get("/nonexistent").status_code == 404
    resp = client.get("/nonexistent")
    assert resp.status_code == 429
