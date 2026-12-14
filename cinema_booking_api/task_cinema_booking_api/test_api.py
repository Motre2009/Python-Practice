from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from database import Base, get_db, now
from fastapi.testclient import TestClient
from httpx import Response
from main import app
from models import Booking, BookingSeat, Showtime
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    expire_on_commit=False,
)

SHOWTIME_PAYLOAD: dict[str, Any] = {
    "movie_title": "Inception",
    "starts_at": "2027-01-15T19:00:00",
    "rows": 5,
    "seats_per_row": 5,
    "price": 100.0,
}


def override_get_db() -> Iterator[Session]:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client() -> Iterator[TestClient]:
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    try:
        yield test_client
    finally:
        test_client.close()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)


@contextmanager
def open_session() -> Iterator[Session]:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


def post_showtime(client: TestClient, **overrides: Any) -> Response:
    payload = dict(SHOWTIME_PAYLOAD)
    payload.update(overrides)
    return client.post("/showtimes", json=payload)


def create_showtime(client: TestClient, **overrides: Any) -> dict[str, Any]:
    response = post_showtime(client, **overrides)
    assert response.status_code == 201
    result: dict[str, Any] = response.json()
    return result


def make_booking(
    client: TestClient,
    showtime_id: int,
    seats: list[str] | None = None,
    index: int = 0,
) -> Response:
    return client.post(
        f"/showtimes/{showtime_id}/bookings",
        json={
            "customer_name": f"User{index}",
            "email": f"user{index}@example.com",
            "seats": seats if seats is not None else ["A1"],
        },
    )


def seat_statuses(client: TestClient, showtime_id: int) -> dict[str, str]:
    data = client.get(f"/showtimes/{showtime_id}/seats").json()
    return {seat["code"]: seat["status"] for row in data["rows"] for seat in row["seats"]}


def test_create_showtime_201(client: TestClient) -> None:
    response = post_showtime(client)
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["movie_title"] == "Inception"


def test_create_showtime_in_past_422(client: TestClient) -> None:
    response = post_showtime(client, starts_at="2020-01-01T10:00:00")
    assert response.status_code == 422


def test_list_showtimes_only_future(client: TestClient) -> None:
    create_showtime(client, movie_title="Future")
    with open_session() as db:
        db.add(
            Showtime(
                movie_title="Past",
                starts_at=now() - timedelta(days=1),
                rows=5,
                seats_per_row=5,
                price=50.0,
            )
        )
        db.commit()

    response = client.get("/showtimes")
    assert response.status_code == 200
    titles = [item["movie_title"] for item in response.json()]
    assert titles == ["Future"]


def test_seats_map_is_free(client: TestClient) -> None:
    showtime = create_showtime(client, rows=2, seats_per_row=3)
    response = client.get(f"/showtimes/{showtime['id']}/seats")
    assert response.status_code == 200
    data = response.json()
    assert len(data["rows"]) == 2
    assert data["rows"][0]["row"] == "A"
    assert data["rows"][0]["seats"][0] == {"code": "A1", "status": "free"}


def test_seats_map_unknown_showtime_404(client: TestClient) -> None:
    response = client.get("/showtimes/999/seats")
    assert response.status_code == 404


def test_create_booking_success(client: TestClient) -> None:
    showtime = create_showtime(client)
    response = make_booking(client, showtime["id"], ["A1", "A2"])
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "held"
    assert data["total_price"] == 200.0
    assert {seat["seat_code"] for seat in data["seats"]} == {"A1", "A2"}


def test_booking_all_or_nothing(client: TestClient) -> None:
    showtime = create_showtime(client)
    showtime_id = showtime["id"]
    first = make_booking(client, showtime_id, ["A1"], index=1)
    assert first.status_code == 201

    second = make_booking(client, showtime_id, ["A1", "A2"], index=2)
    assert second.status_code == 409

    statuses = seat_statuses(client, showtime_id)
    assert statuses["A1"] == "held"
    assert statuses["A2"] == "free"


def test_booking_duplicate_seat_422(client: TestClient) -> None:
    showtime = create_showtime(client)
    response = make_booking(client, showtime["id"], ["A1", "A1"])
    assert response.status_code == 422


def test_booking_seat_outside_layout_422(client: TestClient) -> None:
    showtime = create_showtime(client, rows=2, seats_per_row=2)
    response = make_booking(client, showtime["id"], ["C1"])
    assert response.status_code == 422


def test_booking_too_many_seats_422(client: TestClient) -> None:
    showtime = create_showtime(client, rows=5, seats_per_row=5)
    seats = ["A1", "A2", "A3", "A4", "A5", "B1", "B2"]
    response = make_booking(client, showtime["id"], seats)
    assert response.status_code == 422


def test_booking_unknown_showtime_404(client: TestClient) -> None:
    response = make_booking(client, 999, ["A1"])
    assert response.status_code == 404


def test_booking_started_showtime_400(client: TestClient) -> None:
    with open_session() as db:
        showtime = Showtime(
            movie_title="Started",
            starts_at=now() - timedelta(hours=1),
            rows=5,
            seats_per_row=5,
            price=100.0,
        )
        db.add(showtime)
        db.commit()
        db.refresh(showtime)
        showtime_id = showtime.id

    response = make_booking(client, showtime_id, ["A1"])
    assert response.status_code == 400


def test_confirm_booking_success(client: TestClient) -> None:
    showtime = create_showtime(client)
    booking = make_booking(client, showtime["id"], ["A1"]).json()
    response = client.post(f"/bookings/{booking['id']}/confirm")
    assert response.status_code == 200
    assert response.json()["status"] == "confirmed"


def test_confirm_twice_409(client: TestClient) -> None:
    showtime = create_showtime(client)
    booking = make_booking(client, showtime["id"], ["A1"]).json()
    assert client.post(f"/bookings/{booking['id']}/confirm").status_code == 200
    response = client.post(f"/bookings/{booking['id']}/confirm")
    assert response.status_code == 409


def test_confirm_cancelled_409(client: TestClient) -> None:
    showtime = create_showtime(client)
    booking = make_booking(client, showtime["id"], ["A1"]).json()
    assert client.delete(f"/bookings/{booking['id']}").status_code == 204
    response = client.post(f"/bookings/{booking['id']}/confirm")
    assert response.status_code == 409


def test_confirm_expired_410(client: TestClient) -> None:
    showtime = create_showtime(client)
    booking = make_booking(client, showtime["id"], ["A1"]).json()
    with open_session() as db:
        record = db.get(Booking, booking["id"])
        assert record is not None
        record.expires_at = now() - timedelta(minutes=1)
        db.commit()

    response = client.post(f"/bookings/{booking['id']}/confirm")
    assert response.status_code == 410
    stored = client.get(f"/bookings/{booking['id']}").json()
    assert stored["status"] == "expired"
    assert seat_statuses(client, showtime["id"])["A1"] == "free"


def test_confirm_unknown_booking_404(client: TestClient) -> None:
    response = client.post("/bookings/999/confirm")
    assert response.status_code == 404


def test_confirm_already_expired_410(client: TestClient) -> None:
    showtime = create_showtime(client)
    booking = make_booking(client, showtime["id"], ["A1"]).json()
    with open_session() as db:
        record = db.get(Booking, booking["id"])
        assert record is not None
        record.expires_at = now() - timedelta(minutes=1)
        db.commit()

    assert client.get(f"/showtimes/{showtime['id']}/seats").status_code == 200

    response = client.post(f"/bookings/{booking['id']}/confirm")
    assert response.status_code == 410


def test_cancel_releases_seats(client: TestClient) -> None:
    showtime = create_showtime(client)
    showtime_id = showtime["id"]
    booking = make_booking(client, showtime_id, ["A1", "A2"]).json()

    response = client.delete(f"/bookings/{booking['id']}")
    assert response.status_code == 204

    statuses = seat_statuses(client, showtime_id)
    assert statuses["A1"] == "free"
    assert statuses["A2"] == "free"

    again = make_booking(client, showtime_id, ["A1"], index=2)
    assert again.status_code == 201


def test_cancel_twice_409(client: TestClient) -> None:
    showtime = create_showtime(client)
    booking = make_booking(client, showtime["id"], ["A1"]).json()
    assert client.delete(f"/bookings/{booking['id']}").status_code == 204
    response = client.delete(f"/bookings/{booking['id']}")
    assert response.status_code == 409


def test_cancel_expired_409(client: TestClient) -> None:
    showtime = create_showtime(client)
    booking = make_booking(client, showtime["id"], ["A1"]).json()
    with open_session() as db:
        record = db.get(Booking, booking["id"])
        assert record is not None
        record.expires_at = now() - timedelta(minutes=1)
        db.commit()

    response = client.delete(f"/bookings/{booking['id']}")
    assert response.status_code == 409


def test_cancel_started_showtime_400(client: TestClient) -> None:
    showtime = create_showtime(client)
    showtime_id = showtime["id"]
    booking = make_booking(client, showtime_id, ["A1"]).json()
    with open_session() as db:
        record = db.get(Showtime, showtime_id)
        assert record is not None
        record.starts_at = now() - timedelta(hours=1)
        db.commit()

    response = client.delete(f"/bookings/{booking['id']}")
    assert response.status_code == 400


def test_cancel_unknown_booking_404(client: TestClient) -> None:
    response = client.delete("/bookings/999")
    assert response.status_code == 404


def test_get_booking(client: TestClient) -> None:
    showtime = create_showtime(client)
    booking = make_booking(client, showtime["id"], ["A1"]).json()
    response = client.get(f"/bookings/{booking['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == booking["id"]


def test_get_unknown_booking_404(client: TestClient) -> None:
    response = client.get("/bookings/999")
    assert response.status_code == 404


def test_get_expired_booking_marks_expired(client: TestClient) -> None:
    showtime = create_showtime(client)
    booking = make_booking(client, showtime["id"], ["A1"]).json()
    with open_session() as db:
        record = db.get(Booking, booking["id"])
        assert record is not None
        record.expires_at = now() - timedelta(minutes=1)
        db.commit()

    response = client.get(f"/bookings/{booking['id']}")
    assert response.status_code == 200
    assert response.json()["status"] == "expired"
    assert seat_statuses(client, showtime["id"])["A1"] == "free"


def test_expired_holds_released_lazily(client: TestClient) -> None:
    showtime = create_showtime(client)
    showtime_id = showtime["id"]
    booking = make_booking(client, showtime_id, ["A1"]).json()
    with open_session() as db:
        record = db.get(Booking, booking["id"])
        assert record is not None
        record.expires_at = now() - timedelta(minutes=1)
        db.commit()

    assert seat_statuses(client, showtime_id)["A1"] == "free"
    assert client.get(f"/bookings/{booking['id']}").json()["status"] == "expired"
    again = make_booking(client, showtime_id, ["A1"], index=2)
    assert again.status_code == 201


def test_db_rejects_duplicate_active_seat(client: TestClient) -> None:
    showtime = create_showtime(client)
    with open_session() as db:
        booking = Booking(
            showtime_id=showtime["id"],
            customer_name="Db",
            email="db@example.com",
            status="held",
            created_at=now(),
            expires_at=now() + timedelta(minutes=10),
            total_price=100.0,
        )
        db.add(booking)
        db.commit()
        db.refresh(booking)
        db.add(
            BookingSeat(
                booking_id=booking.id,
                showtime_id=showtime["id"],
                seat_code="B2",
                active=True,
            )
        )
        db.commit()

        db.add(
            BookingSeat(
                booking_id=booking.id,
                showtime_id=showtime["id"],
                seat_code="B2",
                active=True,
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_concurrent_booking_single_seat(tmp_path: Path) -> None:
    db_path = tmp_path / "concurrent.db"
    file_engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False, "timeout": 30},
    )
    Base.metadata.create_all(bind=file_engine)
    file_session = sessionmaker(
        bind=file_engine,
        autoflush=False,
        expire_on_commit=False,
    )

    def override_file_db() -> Iterator[Session]:
        db = file_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_file_db
    try:
        setup_client = TestClient(app)
        showtime = setup_client.post("/showtimes", json=SHOWTIME_PAYLOAD).json()
        showtime_id = int(showtime["id"])
        setup_client.close()

        def book(index: int) -> int:
            thread_client = TestClient(app)
            try:
                response = make_booking(thread_client, showtime_id, ["A1"], index)
                return response.status_code
            finally:
                thread_client.close()

        with ThreadPoolExecutor(max_workers=10) as executor:
            statuses = list(executor.map(book, range(10)))
    finally:
        app.dependency_overrides.clear()
        file_engine.dispose()

    assert statuses.count(201) == 1
    assert statuses.count(409) == 9
