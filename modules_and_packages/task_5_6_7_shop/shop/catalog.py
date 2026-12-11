products: list[dict[str, int | str | float]] = [
    {"id": 1, "name": "Миша", "price": 850.0},
    {"id": 2, "name": "Клавіатура", "price": 1200.0},
    {"id": 3, "name": "Монітор", "price": 7500.0},
]


def get_product(product_id: int) -> dict[str, int | str | float] | None:
    for product in products:
        if product["id"] == product_id:
            return product
    return None
