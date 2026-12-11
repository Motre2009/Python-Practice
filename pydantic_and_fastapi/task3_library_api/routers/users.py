from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Path, Query, status
from pydantic import BaseModel, EmailStr, Field

from routers.books import books_db

router = APIRouter(prefix="/api/v1/users", tags=["Users (Читачі)"])


class UserCreate(BaseModel):
    full_name: str = Field(min_length=3, max_length=100)
    email: EmailStr
    phone: str = Field(pattern=r"^\+380\d{9}$")


class UserRead(UserCreate):
    id: int
    borrowed_books: list[int] = Field(default_factory=list)


class BorrowResponse(BaseModel):
    user_id: int
    book_id: int
    days: int
    remaining_copies: int


users_db: dict[int, UserRead] = {}
user_id_counter = 1


def get_user_or_404(user_id: int) -> UserRead:
    user = users_db.get(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id={user_id} not found",
        )
    return user


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(user: UserCreate) -> UserRead:
    global user_id_counter
    if any(existing.email == user.email for existing in users_db.values()):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists",
        )
    new_user = UserRead(id=user_id_counter, **user.model_dump(), borrowed_books=[])
    users_db[new_user.id] = new_user
    user_id_counter += 1
    return new_user


@router.get("/me", response_model=UserRead)
def get_me(x_user_id: Annotated[int, Header(alias="X-User-ID")]) -> UserRead:
    return get_user_or_404(x_user_id)


@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: Annotated[int, Path(ge=1)]) -> UserRead:
    return get_user_or_404(user_id)


@router.post("/{user_id}/borrow/{book_id}", response_model=BorrowResponse)
def borrow_book(
    user_id: Annotated[int, Path(ge=1)],
    book_id: Annotated[int, Path(ge=1)],
    days: Annotated[int, Query(ge=1, le=90)] = 14,
) -> BorrowResponse:
    user = get_user_or_404(user_id)
    book = books_db.get(book_id)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with id={book_id} not found",
        )
    if book.available_copies <= 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No available copies for this book",
        )
    book.available_copies -= 1
    user.borrowed_books.append(book_id)
    return BorrowResponse(
        user_id=user.id,
        book_id=book.id,
        days=days,
        remaining_copies=book.available_copies,
    )
