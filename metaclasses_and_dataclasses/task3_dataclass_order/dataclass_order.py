import sys
from dataclasses import dataclass, field, fields, replace
from datetime import datetime
from enum import Enum, auto


class OrderStatus(Enum):
    PENDING = auto()
    CONFIRMED = auto()
    PAID = auto()
    SHIPPED = auto()
    DELIVERED = auto()
    CANCELLED = auto()
    REFUNDED = auto()


@dataclass(frozen=True, slots=True, order=True, kw_only=True)
class OrderItem:
    product_id: int
    name: str
    quantity: int = field(default=1, compare=False)
    unit_price: float

    @property
    def subtotal(self) -> float:
        return self.quantity * self.unit_price

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("quantity має бути більше нуля")
        if self.unit_price < 0:
            raise ValueError("unit_price не може бути від'ємним")


@dataclass(frozen=True, slots=True, order=True)
class Order:
    order_id: int
    customer: str
    items: list[OrderItem] = field(default_factory=list, compare=False)
    status: OrderStatus = field(default=OrderStatus.PENDING, compare=False)
    created_at: datetime = field(default_factory=datetime.now, compare=False)

    def total(self) -> float:
        return sum(item.subtotal for item in self.items)

    def add_item(self, item: OrderItem) -> "Order":
        return replace(self, items=[*self.items, item])


@dataclass(frozen=True)
class PlainOrder:
    order_id: int
    customer: str
    items: list[OrderItem] = field(default_factory=list, compare=False)
    status: OrderStatus = field(default=OrderStatus.PENDING, compare=False)
    created_at: datetime = field(default_factory=datetime.now, compare=False)


@dataclass
class BaseEntity:
    id: int
    created_at: datetime = field(default_factory=datetime.now)


@dataclass(kw_only=True)
class Product(BaseEntity):
    name: str
    price: float
    category: str = "general"


def main() -> None:
    print("--- Створення замовлення ---")
    book = OrderItem(product_id=1, name="Python книга", quantity=1, unit_price=499.0)
    keyboard = OrderItem(product_id=2, name="Клавіатура", quantity=1, unit_price=1800.0)
    print(book)
    print(keyboard)
    order = Order(order_id=1001, customer="Іван Петренко", items=[book, keyboard])
    print(order)
    print(f"Сума: {order.total():.2f}")

    print("\n--- Додавання товару (replace) ---")
    hub = OrderItem(product_id=3, name="USB-хаб", quantity=2, unit_price=350.0)
    order2 = order.add_item(hub)
    print(order2)
    print(f"Сума: {order2.total():.2f}")
    print(f"Оригінал не змінився, сума: {order.total():.2f}")

    print("\n--- Зміна статусу через replace ---")
    confirmed = replace(order, status=OrderStatus.CONFIRMED)
    print(confirmed)

    print("\n--- Сортування за order_id (order=True) ---")
    order_1002 = Order(order_id=1002, customer="Марія Шевченко")
    print(sorted([order2, order_1002]))

    print("\n--- Використання як ключ словника (frozen=True) ---")
    cache: dict[Order, str] = {order: "processed"}
    print(f"cache[order] = {cache[order]!r}")
    print(f"order in cache: {order in cache}")

    print("\n--- Пам'ять ---")
    plain = PlainOrder(order_id=1001, customer="Іван Петренко", items=[book, keyboard])
    plain_dict_size = sys.getsizeof(vars(plain))
    print(f"Order (slots=True): {sys.getsizeof(order)} байт (без __dict__)")
    print(
        f"Order (slots=False): {sys.getsizeof(plain)} + {plain_dict_size} = "
        f"{sys.getsizeof(plain) + plain_dict_size} байт"
    )

    print("\n--- Порядок полів Product ---")
    print([item.name for item in fields(Product)])
    product = Product(id=1, name="Мишка", price=750.0)
    print(product)


if __name__ == "__main__":
    main()
