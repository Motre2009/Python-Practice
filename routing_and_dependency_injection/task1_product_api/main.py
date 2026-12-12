from collections.abc import Awaitable, Callable
from typing import Annotated, Any, Literal

from fastapi import FastAPI, Header, HTTPException, Path, Query, Request, status
from pydantic import BaseModel, Field
from starlette.responses import Response


class ProductBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=50)
    price: float = Field(gt=0)
    stock: int = Field(ge=0, default=0)


class ProductCreate(ProductBase):
    pass


class Product(ProductBase):
    id: int


class Review(BaseModel):
    user: str
    rating: int
    date: str


products_db: list[Product] = [
    Product(id=1, name="Ноутбук", category="electronics", price=45000, stock=10),
    Product(id=2, name="Смартфон", category="electronics", price=25000, stock=0),
    Product(id=3, name="Навушники", category="electronics", price=3000, stock=50),
    Product(id=4, name="Футболка", category="clothing", price=800, stock=200),
    Product(id=5, name="Джинси", category="clothing", price=2500, stock=0),
    Product(id=6, name="Кросівки", category="clothing", price=4500, stock=30),
    Product(id=7, name="Хліб", category="food", price=35, stock=100),
    Product(id=8, name="Кава", category="food", price=600, stock=25),
]

reviews_db: dict[int, list[Review]] = {
    1: [
        Review(user="Олена", rating=5, date="2026-06-01"),
        Review(user="Іван", rating=4, date="2026-06-15"),
    ],
    3: [Review(user="Марія", rating=5, date="2026-05-20")],
}

requests_log: list[dict[str, Any]] = []

app = FastAPI(title="Product API")


@app.middleware("http")
async def log_request(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    response = await call_next(request)
    requests_log.append(
        {
            "method": request.method,
            "path": request.url.path,
            "query": request.url.query,
            "user_agent": request.headers.get("user-agent", ""),
            "status_code": response.status_code,
        }
    )
    if len(requests_log) > 100:
        del requests_log[0]
    return response


@app.get("/products", response_model=list[Product])
def list_products(
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
    category: Annotated[str | None, Query()] = None,
    price_min: Annotated[float | None, Query(ge=0)] = None,
    price_max: Annotated[float | None, Query(ge=0)] = None,
    in_stock: Annotated[bool | None, Query()] = None,
) -> list[Product]:
    if price_min is not None and price_max is not None and price_min > price_max:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="price_min не може бути більшим за price_max",
        )

    filtered = list(products_db)
    if category is not None:
        filtered = [product for product in filtered if product.category == category]
    if price_min is not None:
        filtered = [product for product in filtered if product.price >= price_min]
    if price_max is not None:
        filtered = [product for product in filtered if product.price <= price_max]
    if in_stock:
        filtered = [product for product in filtered if product.stock > 0]
    return filtered[skip : skip + limit]


@app.get("/products/{product_id}", response_model=Product)
def get_product(product_id: Annotated[int, Path(ge=1)]) -> Product:
    for product in products_db:
        if product.id == product_id:
            return product
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Товар з ID {product_id} не знайдено",
    )


@app.get("/products/{product_id}/reviews", response_model=list[Review])
def get_product_reviews(
    product_id: Annotated[int, Path(ge=1)],
    sort_by: Annotated[Literal["date", "rating"], Query()] = "date",
    order: Annotated[Literal["asc", "desc"], Query()] = "desc",
) -> list[Review]:
    if not any(product.id == product_id for product in products_db):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Товар з ID {product_id} не знайдено",
        )

    reviews = list(reviews_db.get(product_id, []))
    reverse = order == "desc"
    if sort_by == "date":
        return sorted(reviews, key=lambda review: review.date, reverse=reverse)
    return sorted(reviews, key=lambda review: review.rating, reverse=reverse)


@app.post("/products", status_code=status.HTTP_201_CREATED, response_model=Product)
def create_product(product_data: ProductCreate) -> Product:
    new_id = max((product.id for product in products_db), default=0) + 1
    product = Product(id=new_id, **product_data.model_dump())
    products_db.append(product)
    return product


@app.get("/admin/requests-log")
def get_requests_log(
    x_admin_key: Annotated[str | None, Header(alias="X-Admin-Key")] = None,
) -> list[dict[str, Any]]:
    if x_admin_key != "admin-secret":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ заборонено",
        )
    return requests_log
