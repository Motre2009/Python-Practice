import json
import random
from datetime import datetime
from pathlib import Path

PRODUCTS: list[dict[str, object]] = [
    {"name": "Миша", "price": 850.0},
    {"name": "Клавіатура", "price": 1200.0},
    {"name": "Монітор", "price": 7500.0},
    {"name": "Навушники", "price": 2300.0},
]

CUSTOMERS: list[str] = [
    "Іван Мельник",
    "Олена Петренко",
    "Марія Коваль",
    "Петро Шевченко",
]

OUTPUT_FILE = Path(__file__).resolve().parent / "orders.json"


def generate_random_order(order_id: int) -> dict[str, object]:
    customer = random.choice(CUSTOMERS)
    product = random.choice(PRODUCTS)
    return {
        "id": order_id,
        "customer": customer,
        "product": product["name"],
        "price": product["price"],
        "timestamp": datetime.now().isoformat(),
    }


def main() -> None:
    orders = [generate_random_order(order_id) for order_id in range(1, 6)]

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(orders, file, ensure_ascii=False, indent=4)

    print(f"Збережено {len(orders)} замовлень у {OUTPUT_FILE.name}")
    print(json.dumps(orders, ensure_ascii=False, indent=4))


if __name__ == "__main__":
    main()
