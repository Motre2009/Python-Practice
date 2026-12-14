import asyncio
import random
import string
import time
import uuid
from collections import defaultdict
from collections.abc import Awaitable, Callable, Generator
from datetime import datetime
from typing import Annotated, Any

from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Request,
    Response,
    status,
)
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field, HttpUrl
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.types import ASGIApp

ADMIN_API_KEY = "admin-secret-2024"
links_db: dict[str, dict[str, Any]] = {}

app = FastAPI(title="Link Shortener")


class LinkCreate(BaseModel):
    original_url: HttpUrl
    custom_alias: str | None = Field(default=None, min_length=3)


class LinkRead(BaseModel):
    short_code: str
    original_url: str
    created_at: datetime
    clicks: int


class LinkNotFoundError(HTTPException):
    def __init__(self, short_code: str) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Link '{short_code}' not found",
        )
        self.short_code = short_code


class AdminKeyValidator:
    def __call__(
        self,
        x_admin_key: Annotated[str | None, Header(alias="X-Admin-Key")] = None,
    ) -> dict[str, str]:
        if x_admin_key != ADMIN_API_KEY:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid or missing admin key",
            )
        return {"role": "admin"}


class SimpleRateLimiter(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, limit: int, window: int) -> None:
        super().__init__(app)
        self.limit = limit
        self.window = window
        self.requests: defaultdict[str, list[float]] = defaultdict(list)
        self.lock = asyncio.Lock()

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        async with self.lock:
            recent = [moment for moment in self.requests[client_ip] if now - moment < self.window]
            self.requests[client_ip] = recent
            if len(recent) >= self.limit:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Too many requests"},
                )
            self.requests[client_ip].append(now)
        return await call_next(request)


def generate_short_code(length: int = 6) -> str:
    return "".join(random.choices(string.ascii_letters + string.digits, k=length))


def normalize_url(url: HttpUrl) -> str:
    return str(url).removesuffix("/")


def to_link_read(short_code: str, record: dict[str, Any]) -> LinkRead:
    return LinkRead(
        short_code=short_code,
        original_url=record["original_url"],
        created_at=record["created_at"],
        clicks=record["clicks"],
    )


def log_action(
    user: Annotated[dict[str, str], Depends(AdminKeyValidator())],
) -> Generator[None]:
    print(f"[ACTION] Адмін виконує операцію о {datetime.now()}")
    yield
    print("[ACTION] Операція завершена")


@app.exception_handler(LinkNotFoundError)
async def link_not_found_handler(request: Request, exc: LinkNotFoundError) -> JSONResponse:
    message = f"Посилання з кодом '{exc.short_code}' не знайдено"
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"error": "LINK_NOT_FOUND", "message": message},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors: dict[str, str] = {}
    for error in exc.errors():
        location = error.get("loc", ())
        field = str(location[-1]) if location else "body"
        message = str(error.get("msg", "Invalid value"))
        if str(error.get("type", "")).startswith("url"):
            message = "Input should be a valid URL"
        errors[field] = message
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"errors": errors},
    )


@app.post(
    "/shorten",
    response_model=LinkRead,
    status_code=status.HTTP_201_CREATED,
    tags=["links"],
)
def create_short_link(payload: LinkCreate) -> LinkRead:
    if payload.custom_alias is not None:
        if payload.custom_alias in links_db:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Custom alias is already taken",
            )
        short_code = payload.custom_alias
    else:
        short_code = generate_short_code()
        while short_code in links_db:
            short_code = generate_short_code()

    record: dict[str, Any] = {
        "original_url": normalize_url(payload.original_url),
        "created_at": datetime.now(),
        "clicks": 0,
    }
    links_db[short_code] = record
    return to_link_read(short_code, record)


admin_router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(AdminKeyValidator()), Depends(log_action)],
)


@admin_router.get("/links", response_model=list[LinkRead])
def list_links() -> list[LinkRead]:
    return [to_link_read(short_code, record) for short_code, record in links_db.items()]


@admin_router.delete("/links/{short_code}", status_code=status.HTTP_204_NO_CONTENT)
def delete_link(short_code: str) -> Response:
    if short_code not in links_db:
        raise LinkNotFoundError(short_code)
    del links_db[short_code]
    return Response(status_code=status.HTTP_204_NO_CONTENT)


app.include_router(admin_router)


@app.get("/{short_code}", status_code=status.HTTP_302_FOUND, tags=["links"])
def redirect_to_original(short_code: str) -> RedirectResponse:
    record = links_db.get(short_code)
    if record is None:
        raise LinkNotFoundError(short_code)
    record["clicks"] = int(record["clicks"]) + 1
    return RedirectResponse(url=str(record["original_url"]), status_code=status.HTTP_302_FOUND)


app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "my-frontend.example.com"],
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://my-frontend.example.com"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-Admin-Key", "X-Request-ID"],
)
app.add_middleware(SimpleRateLimiter, limit=10, window=60)


@app.middleware("http")
async def add_tracing_headers(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    started_at = time.perf_counter()
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    response = await call_next(request)
    elapsed = time.perf_counter() - started_at
    response.headers["X-Process-Time"] = f"{elapsed:.4f}s"
    response.headers["X-Request-ID"] = request_id
    return response
