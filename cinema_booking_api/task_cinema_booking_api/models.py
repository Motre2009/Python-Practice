from datetime import datetime

from database import Base, now
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    select,
    text,
)
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship


class Showtime(Base):
    __tablename__ = "showtimes"

    id: Mapped[int] = mapped_column(primary_key=True)
    movie_title: Mapped[str] = mapped_column(String(255), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    rows: Mapped[int] = mapped_column(Integer, nullable=False)
    seats_per_row: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)

    __table_args__ = (
        CheckConstraint("rows >= 1 AND rows <= 26", name="ck_showtime_rows"),
        CheckConstraint(
            "seats_per_row >= 1 AND seats_per_row <= 30",
            name="ck_showtime_seats_per_row",
        ),
        CheckConstraint("price > 0", name="ck_showtime_price"),
    )


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    showtime_id: Mapped[int] = mapped_column(ForeignKey("showtimes.id"), nullable=False)
    customer_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="held")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    total_price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)

    seats: Mapped[list["BookingSeat"]] = relationship(
        back_populates="booking",
        cascade="all, delete-orphan",
    )


class BookingSeat(Base):
    __tablename__ = "booking_seats"

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id"), nullable=False)
    showtime_id: Mapped[int] = mapped_column(ForeignKey("showtimes.id"), nullable=False)
    seat_code: Mapped[str] = mapped_column(String(10), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    booking: Mapped[Booking] = relationship(back_populates="seats")

    __table_args__ = (
        Index(
            "uq_active_seat",
            "showtime_id",
            "seat_code",
            unique=True,
            sqlite_where=text("active = 1"),
        ),
    )


def release_expired_holds(session: Session) -> None:
    current = now()
    expired = session.scalars(
        select(Booking).where(
            Booking.status == "held",
            Booking.expires_at <= current,
        )
    ).all()
    if not expired:
        return
    for booking in expired:
        booking.status = "expired"
        for seat in booking.seats:
            seat.active = False
    session.commit()
