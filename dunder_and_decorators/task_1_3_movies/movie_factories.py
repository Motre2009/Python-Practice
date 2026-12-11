import sys

from movies import Movie

sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]


class PremiumMovie(Movie):
    def __init__(
        self,
        title: str,
        year: int,
        director: str,
        genre: str,
        rating: float,
        exclusive: bool = True,
    ) -> None:
        super().__init__(title, year, director, genre, rating)
        self.exclusive = exclusive

    def __repr__(self) -> str:
        return (
            f"PremiumMovie(title={self.title!r}, year={self.year!r}, "
            f"director={self.director!r}, genre={self.genre!r}, "
            f"rating={self.rating!r}, exclusive={self.exclusive!r})"
        )


def main() -> None:
    print("--- Створення з CSV ---")
    from_csv = Movie.from_csv("Inception,2010,Christopher Nolan,Sci-Fi,8.8")
    print(repr(from_csv))

    print()
    print("--- Створення з dict ---")
    from_dict = Movie.from_dict(
        {
            "title": "The Matrix",
            "year": 1999,
            "director": "Wachowski",
            "genre": "Sci-Fi",
            "rating": 8.7,
        }
    )
    print(repr(from_dict))

    print()
    print("--- Поліморфізм: PremiumMovie.from_csv ---")
    premium = PremiumMovie.from_csv("Dune,2021,Denis Villeneuve,Sci-Fi,8.0")
    print(repr(premium))
    print(f"Тип: {type(premium)}")

    print()
    print("--- Поліморфізм: PremiumMovie.from_dict ---")
    premium_from_dict = PremiumMovie.from_dict(
        {
            "title": "Oppenheimer",
            "year": 2023,
            "director": "Christopher Nolan",
            "genre": "Biography",
            "rating": 8.3,
        }
    )
    print(repr(premium_from_dict))

    print()
    print("--- Валідація рейтингу ---")
    print(f"Movie.validate_rating(8.5): {Movie.validate_rating(8.5)}")
    print(f"premium.validate_rating(15.0): {premium.validate_rating(15.0)}")
    print(f"premium.validate_rating(-1.0): {premium.validate_rating(-1.0)}")


if __name__ == "__main__":
    main()
