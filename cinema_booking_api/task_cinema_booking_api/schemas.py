from datetime import UTC, datetime

from database import now
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


class ShowtimeCreate(BaseModel):
    movie_title: str = Field(min_length=1, max_length=255)
    starts_at: datetime
    rows: int = Field(ge=1, le=26)
    seats_per_row: int = Field(ge=1, le=30)
    price: float = Field(gt=0)

    @field_validator("starts_at")
    @classmethod
    def normalize_starts_at(cls, value: datetime) -> datetime:
        if value.tzinfo is not None:
            return value.astimezone(UTC).replace(tzinfo=None)
        return value

    @model_validator(mode="after")
    def check_future(self) -> "ShowtimeCreate":
        if self.starts_at <= now():
            raise ValueError("starts_at must be in the future")
        return self


class ShowtimeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    movie_title: str
    starts_at: datetime
    rows: int
    seats_per_row: int
    price: float


class SeatOut(BaseModel):
    code: str
    status: str


class SeatRowOut(BaseModel):
    row: str
    seats: list[SeatOut]


class SeatMapOut(BaseModel):
    showtime_id: int
    rows: list[SeatRowOut]


class BookingCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    seats: list[str] = Field(min_length=1, max_length=6)


class BookingSeatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    seat_code: str
    active: bool


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    showtime_id: int
    customer_name: str
    email: str
    status: str
    created_at: datetime
    expires_at: datetime
    total_price: float
    seats: list[BookingSeatOut]
