from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/books", tags=["Books (Книги)"])


class BookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    author: str = Field(min_length=1, max_length=100)
    isbn: str = Field(pattern=r"^\d{3}-\d-\d{4}-\d{4}-\d$")
    year: int = Field(ge=1800, le=2030)
    available_copies: int = Field(ge=0)


class BookRead(BookCreate):
    id: int


class BookUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    author: str | None = Field(default=None, min_length=1, max_length=100)
    isbn: str | None = Field(default=None, pattern=r"^\d{3}-\d-\d{4}-\d{4}-\d$")
    year: int | None = Field(default=None, ge=1800, le=2030)
    available_copies: int | None = Field(default=None, ge=0)


books_db: dict[int, BookRead] = {}
book_id_counter = 1


def get_book_or_404(book_id: int) -> BookRead:
    book = books_db.get(book_id)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with id={book_id} not found",
        )
    return book


@router.post("", response_model=BookRead, status_code=status.HTTP_201_CREATED)
def create_book(book: BookCreate) -> BookRead:
    global book_id_counter
    new_book = BookRead(id=book_id_counter, **book.model_dump())
    books_db[new_book.id] = new_book
    book_id_counter += 1
    return new_book


@router.get("", response_model=list[BookRead])
def list_books(
    author: Annotated[str | None, Query()] = None,
    year_from: Annotated[int | None, Query(ge=1800, le=2030)] = None,
    year_to: Annotated[int | None, Query(ge=1800, le=2030)] = None,
    available_only: Annotated[bool, Query()] = False,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
) -> list[BookRead]:
    result = list(books_db.values())
    if author is not None:
        result = [book for book in result if author.lower() in book.author.lower()]
    if year_from is not None:
        result = [book for book in result if book.year >= year_from]
    if year_to is not None:
        result = [book for book in result if book.year <= year_to]
    if available_only:
        result = [book for book in result if book.available_copies > 0]
    return result[skip : skip + limit]


@router.get("/{book_id}", response_model=BookRead)
def get_book(book_id: Annotated[int, Path(ge=1)]) -> BookRead:
    return get_book_or_404(book_id)


@router.patch("/{book_id}", response_model=BookRead)
def update_book(book_id: Annotated[int, Path(ge=1)], data: BookUpdate) -> BookRead:
    book = get_book_or_404(book_id)
    changes = data.model_dump(exclude_unset=True)
    updated = BookRead(**{**book.model_dump(), **changes})
    books_db[book_id] = updated
    return updated


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book_id: Annotated[int, Path(ge=1)]) -> None:
    get_book_or_404(book_id)
    del books_db[book_id]
