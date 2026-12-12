from datetime import UTC, datetime
from enum import Enum
from typing import Annotated, Any, Self

from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class OrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PREPARING = "preparing"
    DELIVERING = "delivering"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


FINAL_STATUSES = {OrderStatus.DELIVERED, OrderStatus.CANCELLED}


def validate_phone(value: str) -> str:
    if not value.startswith("+380") or len(value) != 13 or not value[1:].isdigit():
        raise ValueError("Телефон має бути у форматі +380XXXXXXXXX")
    return value


def validate_promo_code(value: str | None) -> str | None:
    if value is not None and not value.startswith("FOOD"):
        raise ValueError("Промокод має починатися з FOOD")
    return value


class OrderItemBase(BaseModel):
    product_name: str = Field(min_length=2, max_length=100)
    quantity: int = Field(ge=1, le=99)
    price: float = Field(gt=0)


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=100)
    customer_phone: str
    delivery_address: str = Field(min_length=10, max_length=300)
    items: list[OrderItemBase] = Field(min_length=1)
    promo_code: str | None = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "customer_name": "Олена Петрівна",
                "customer_phone": "+380501234567",
                "delivery_address": "вул. Хрещатик, 1, кв. 42, Київ",
                "items": [
                    {"product_name": "Піца Маргарита", "quantity": 2, "price": 199.0},
                    {"product_name": "Кока-кола", "quantity": 2, "price": 35.0},
                ],
                "promo_code": "FOOD2024",
            }
        }
    )

    @field_validator("customer_phone")
    @classmethod
    def check_phone(cls, value: str) -> str:
        return validate_phone(value)

    @field_validator("promo_code")
    @classmethod
    def check_promo_code(cls, value: str | None) -> str | None:
        return validate_promo_code(value)


class OrderRead(OrderCreate):
    id: int
    status: OrderStatus = OrderStatus.PENDING
    created_at: datetime
    total_price: float = 0.0

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="after")
    def set_total_price(self) -> Self:
        self.total_price = round(sum(item.price * item.quantity for item in self.items), 2)
        return self


class OrderUpdate(BaseModel):
    customer_name: str | None = None
    customer_phone: str | None = None
    delivery_address: str | None = None
    items: list[OrderItemBase] | None = None
    promo_code: str | None = None
    status: OrderStatus | None = None

    @field_validator("customer_name")
    @classmethod
    def check_customer_name(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("customer_name не можна скинути в null")
        return value

    @field_validator("customer_phone")
    @classmethod
    def check_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_phone(value)

    @field_validator("promo_code")
    @classmethod
    def check_promo_code(cls, value: str | None) -> str | None:
        return validate_promo_code(value)


orders_db: list[OrderRead] = []
order_id_counter = 1

app = FastAPI(title="Orders API")


@app.post(
    "/api/v1/orders",
    status_code=status.HTTP_201_CREATED,
    response_model=OrderRead,
)
def create_order(order_data: OrderCreate) -> OrderRead:
    global order_id_counter
    order = OrderRead(
        id=order_id_counter,
        status=OrderStatus.PENDING,
        created_at=datetime.now(UTC),
        **order_data.model_dump(),
    )
    order_id_counter += 1
    orders_db.append(order)
    return order


@app.get("/api/v1/orders", response_model=list[OrderRead])
def list_orders(
    status_filter: Annotated[OrderStatus | None, Query(alias="status")] = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> list[OrderRead]:
    filtered = [
        order for order in orders_db if status_filter is None or order.status == status_filter
    ]
    return filtered[skip : skip + limit]


@app.get("/api/v1/orders/{order_id}", response_model=OrderRead)
def get_order(order_id: int) -> OrderRead:
    for order in orders_db:
        if order.id == order_id:
            return order
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Замовлення з ID {order_id} не знайдено",
    )


@app.patch("/api/v1/orders/{order_id}", response_model=OrderRead)
def update_order(order_id: int, order_update: OrderUpdate) -> OrderRead:
    index = next((i for i, order in enumerate(orders_db) if order.id == order_id), None)
    if index is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Замовлення з ID {order_id} не знайдено",
        )

    order = orders_db[index]
    updates: dict[str, Any] = order_update.model_dump(exclude_unset=True)

    for field in ("customer_phone", "delivery_address", "items"):
        if field in updates and updates[field] is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Поле {field} не може бути null",
            )

    if "status" in updates:
        if updates["status"] is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Статус не може бути порожнім",
            )
        if order.status in FINAL_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Не можна змінювати фінальний статус замовлення",
            )

    merged = {**order.model_dump(), **updates}
    updated_order = OrderRead.model_validate(merged)
    orders_db[index] = updated_order
    return updated_order
