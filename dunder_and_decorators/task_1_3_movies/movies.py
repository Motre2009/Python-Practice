import functools
import sys
from typing import Any

sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]


@functools.total_ordering
class Movie:
    def __init__(
        self,
        title: str,
        year: int,
        director: str,
        genre: str,
        rating: float,
    ) -> None:
        self.title = title
        self.year = year
        self.director = director
        self.genre = genre
        self.rating = rating

    def __repr__(self) -> str:
        return (
            f"Movie(title={self.title!r}, year={self.year!r}, "
            f"director={self.director!r}, genre={self.genre!r}, "
            f"rating={self.rating!r})"
        )

    def __str__(self) -> str:
        return f"{self.title} ({self.year}) — {self.rating} ★"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Movie):
            return NotImplemented
        return self.title == other.title and self.year == other.year

    def __hash__(self) -> int:
        return hash((self.title, self.year))

    def __lt__(self, other: Movie) -> bool:
        if not isinstance(other, Movie):
            return NotImplemented
        return self.rating < other.rating

    @classmethod
    def from_csv(cls, csv_line: str) -> Movie:
        title, year, director, genre, rating = [
            part.strip() for part in csv_line.split(",")
        ]
        return cls(title, int(year), director, genre, float(rating))

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Movie:
        return cls(
            title=data["title"],
            year=data["year"],
            director=data["director"],
            genre=data["genre"],
            rating=data["rating"],
        )

    @staticmethod
    def validate_rating(rating: float) -> bool:
        return 0.0 <= rating <= 10.0


def main() -> None:
    movies = [
        Movie("Inception", 2010, "Christopher Nolan", "Sci-Fi", 8.8),
        Movie("The Dark Knight", 2008, "Christopher Nolan", "Action", 9.0),
        Movie("Interstellar", 2014, "Christopher Nolan", "Sci-Fi", 8.6),
        Movie("The Shawshank Redemption", 1994, "Frank Darabont", "Drama", 9.3),
    ]

    for movie in movies:
        print(f"repr: {movie!r}")
        print(f"str:  {movie}")
        print()

    print("Відсортовані за рейтингом:")
    for index, movie in enumerate(sorted(movies), start=1):
        print(f"  {index}. {movie}")

    duplicate = Movie("Inception", 2010, "Christopher Nolan", "Sci-Fi", 8.8)
    movie_set = set([*movies, duplicate])
    print()
    print(f"set(): { {movie.title for movie in movie_set} }")

    ratings = {
        movie.title: movie.rating
        for movie in movies
        if movie.title in {"Inception", "The Dark Knight"}
    }
    print(f"dict: {ratings}")


if __name__ == "__main__":
    main()
