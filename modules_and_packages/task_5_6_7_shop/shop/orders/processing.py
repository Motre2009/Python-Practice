from ..catalog import get_product


def create_order(customer_name: str, product_id: int) -> None:
    product = get_product(product_id)
    if product is None:
        print(f"Товар з id={product_id} не знайдено")
        return

    print(
        f"Замовлення створено для {customer_name}: "
        f"{product['name']} за ціною {product['price']} грн"
    )
