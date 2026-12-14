from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Annotated

from database import HOLD_MINUTES, Base, engine, get_db, now
from fastapi import Depends, FastAPI, HTTPException, Query
from models import Booking, BookingSeat, Showtime, release_expired_holds
from schemas import (
    BookingCreate,
    BookingOut,
    SeatMapOut,
    SeatOut,
    SeatRowOut,
    ShowtimeCreate,
    ShowtimeOut,
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

DbSession = Annotated[Session, Depends(get_db)]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Cinema Booking API", lifespan=lifespan)


def valid_seat_codes(showtime: Showtime) -> set[str]:
    codes: set[str] = set()
    for row_index in range(showtime.rows):
        row_letter = chr(ord("A") + row_index)
        for seat_number in range(1, showtime.seats_per_row + 1):
            codes.add(f"{row_letter}{seat_number}")
    return codes


def ensure_seat_codes(showtime: Showtime, codes: list[str]) -> None:
    if len(codes) != len(set(codes)):
        raise HTTPException(status_code=422, detail="Duplicate seat codes")
    available = valid_seat_codes(showtime)
    for seat_code in codes:
        if seat_code not in available:
            raise HTTPException(
                status_code=422,
                detail=f"Seat code is outside the hall layout: {seat_code}",
            )


@app.post("/showtimes", response_model=ShowtimeOut, status_code=201)
def create_showtime(payload: ShowtimeCreate, db: DbSession) -> Showtime:
    showtime = Showtime(
        movie_title=payload.movie_title,
        starts_at=payload.starts_at,
        rows=payload.rows,
        seats_per_row=payload.seats_per_row,
        price=payload.price,
    )
    db.add(showtime)
    db.commit()
    db.refresh(showtime)
    return showtime


@app.get("/showtimes", response_model=list[ShowtimeOut])
def list_showtimes(
    db: DbSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
) -> list[Showtime]:
    stmt = (
        select(Showtime)
        .where(Showtime.starts_at > now())
        .order_by(Showtime.starts_at)
        .offset(offset)
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


@app.get("/showtimes/{showtime_id}/seats", response_model=SeatMapOut)
def get_seats(showtime_id: int, db: DbSession) -> SeatMapOut:
    release_expired_holds(db)
    showtime = db.get(Showtime, showtime_id)
    if showtime is None:
        raise HTTPException(status_code=404, detail="Showtime not found")

    stmt = (
        select(BookingSeat.seat_code, Booking.status)
        .join(Booking, Booking.id == BookingSeat.booking_id)
        .where(BookingSeat.showtime_id == showtime_id, BookingSeat.active.is_(True))
    )
    status_map: dict[str, str] = {}
    for seat_code, status in db.execute(stmt).all():
        status_map[seat_code] = "booked" if status == "confirmed" else "held"

    rows: list[SeatRowOut] = []
    for row_index in range(showtime.rows):
        row_letter = chr(ord("A") + row_index)
        seats: list[SeatOut] = []
        for seat_number in range(1, showtime.seats_per_row + 1):
            code = f"{row_letter}{seat_number}"
            seats.append(SeatOut(code=code, status=status_map.get(code, "free")))
        rows.append(SeatRowOut(row=row_letter, seats=seats))

    return SeatMapOut(showtime_id=showtime.id, rows=rows)


@app.post(
    "/showtimes/{showtime_id}/bookings",
    response_model=BookingOut,
    status_code=201,
)
def create_booking(
    showtime_id: int,
    payload: BookingCreate,
    db: DbSession,
) -> Booking:
    release_expired_holds(db)

    showtime = db.get(Showtime, showtime_id)
    if showtime is None:
        raise HTTPException(status_code=404, detail="Showtime not found")
    if showtime.starts_at <= now():
        raise HTTPException(status_code=400, detail="Showtime has already started")

    ensure_seat_codes(showtime, payload.seats)

    taken_stmt = select(BookingSeat.seat_code).where(
        BookingSeat.showtime_id == showtime_id,
        BookingSeat.active.is_(True),
        BookingSeat.seat_code.in_(payload.seats),
    )
    taken = set(db.scalars(taken_stmt).all())
    if taken:
        raise HTTPException(status_code=409, detail="One or more seats are already taken")

    current = now()
    booking = Booking(
        showtime_id=showtime_id,
        customer_name=payload.customer_name,
        email=payload.email,
        status="held",
        created_at=current,
        expires_at=current + timedelta(minutes=HOLD_MINUTES),
        total_price=showtime.price * len(payload.seats),
    )
    db.add(booking)
    db.flush()
    for seat_code in payload.seats:
        db.add(
            BookingSeat(
                booking_id=booking.id,
                showtime_id=showtime_id,
                seat_code=seat_code,
                active=True,
            )
        )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="One or more seats are already taken",
        ) from None

    db.refresh(booking)
    return booking


@app.post("/bookings/{booking_id}/confirm", response_model=BookingOut)
def confirm_booking(booking_id: int, db: DbSession) -> Booking:
    release_expired_holds(db)

    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status == "expired":
        raise HTTPException(status_code=410, detail="Booking has expired")
    if booking.status in ("confirmed", "cancelled"):
        raise HTTPException(
            status_code=409,
            detail=f"Booking is already {booking.status}",
        )
    if booking.expires_at <= now():
        booking.status = "expired"
        for seat in booking.seats:
            seat.active = False
        db.commit()
        raise HTTPException(status_code=410, detail="Booking has expired")

    booking.status = "confirmed"
    db.commit()
    db.refresh(booking)
    return booking


@app.delete("/bookings/{booking_id}", status_code=204)
def cancel_booking(booking_id: int, db: DbSession) -> None:
    release_expired_holds(db)

    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status in ("cancelled", "expired"):
        raise HTTPException(
            status_code=409,
            detail=f"Booking is already {booking.status}",
        )

    showtime = db.get(Showtime, booking.showtime_id)
    if showtime is not None and showtime.starts_at <= now():
        raise HTTPException(status_code=400, detail="Showtime has already started")

    booking.status = "cancelled"
    for seat in booking.seats:
        seat.active = False
    db.commit()


@app.get("/bookings/{booking_id}", response_model=BookingOut)
def get_booking(booking_id: int, db: DbSession) -> Booking:
    release_expired_holds(db)

    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    return booking
