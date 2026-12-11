class Book:
    def __init__(self, title: str, author: str, pages: int, price: float) -> None:
        self.title = title
        self.author = author
        self.pages = pages
        self.price = price

    def __repr__(self) -> str:
        return (
            f"Book(title={self.title!r}, author={self.author!r}, "
            f"pages={self.pages}, price={self.price})"
        )

    def apply_discount(self, percent: float) -> None:
        self.price -= self.price * percent / 100


def main() -> None:
    book1 = Book("Dune", "Frank Herbert", 412, 450.0)
    book2 = Book("1984", "George Orwell", 328, 320.0)
    book3 = Book("The Hobbit", "J.R.R. Tolkien", 310, 280.0)

    print(book1)
    print(book2)
    print(book3)

    book1.apply_discount(15)
    print(f"Після знижки 15%: {book1}")


if __name__ == "__main__":
    main()
