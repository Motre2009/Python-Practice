from shop import __version__, create_order, format_customer_info, get_product


def main() -> None:
    print(f"Версія пакета shop: {__version__}")

    product = get_product(2)
    print(f"Товар з id=2: {product}")

    print(format_customer_info("Іван Мельник", "ivan@example.com"))

    create_order("Іван Мельник", 1)
    create_order("Олена Петренко", 99)


if __name__ == "__main__":
    main()
