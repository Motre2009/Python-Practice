class Product:
    def __init__(self, name: str, price: float) -> None:
        self.name = name
        self.price = price

    @property
    def price(self) -> float:
        return self._price

    @price.setter
    def price(self, value: float) -> None:
        if not isinstance(value, (int, float)):
            raise TypeError("Ціна має бути числом (int або float)")
        if value < 0:
            raise ValueError("Ціна не може бути від'ємною")
        self._price = float(value)

    @price.deleter
    def price(self) -> None:
        raise AttributeError("Ціну не можна видалити")


def main() -> None:
    product = Product("Ноутбук", 25000)
    print(f"Початкова ціна: {product.price}")

    try:
        product.price = "дорого"  # type: ignore[assignment]
    except TypeError as error:
        print(f"TypeError: {error}")

    try:
        product.price = -100
    except ValueError as error:
        print(f"ValueError: {error}")

    try:
        del product.price
    except AttributeError as error:
        print(f"AttributeError: {error}")

    product.price = 24000
    print(f"Оновлена ціна: {product.price}")


if __name__ == "__main__":
    main()
