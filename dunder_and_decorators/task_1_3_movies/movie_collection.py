import sys
from collections.abc import Iterator

from movies import Movie

sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]


class MovieCollection:
    def __init__(self, movies: list[Movie] | None = None) -> None:
        self._movies: list[Movie] = list(movies) if movies is not None else []

    def __repr__(self) -> str:
        return f"MovieCollection(count={len(self._movies)})"

    def __str__(self) -> str:
        if not self._movies:
            return "  (порожньо)"
        lines = [
            f"  {index}. {movie}" for index, movie in enumerate(self._movies, start=1)
        ]
        return "\n".join(lines)

    def __len__(self) -> int:
        return len(self._movies)

    def __bool__(self) -> bool:
        return bool(self._movies)

    def __getitem__(self, index: int) -> Movie:
        return self._movies[index]

    def __contains__(self, item: object) -> bool:
        if isinstance(item, str):
            return any(movie.title == item for movie in self._movies)
        if isinstance(item, Movie):
            return item in self._movies
        return False

    def __iter__(self) -> Iterator[Movie]:
        return iter(self._movies)

    def __add__(self, other: MovieCollection) -> MovieCollection:
        result = MovieCollection(self._movies)
        seen = set(self._movies)
        for movie in other._movies:
            if movie not in seen:
                result._movies.append(movie)
                seen.add(movie)
        return result

    def add(self, movie: Movie) -> None:
        self._movies.append(movie)

    def remove(self, title: str) -> bool:
        for index, movie in enumerate(self._movies):
            if movie.title == title:
                del self._movies[index]
                return True
        return False

    def top_rated(self, n: int = 3) -> list[Movie]:
        return sorted(self._movies, key=lambda movie: movie.rating, reverse=True)[:n]


def main() -> None:
    inception = Movie("Inception", 2010, "Christopher Nolan", "Sci-Fi", 8.8)
    dark_knight = Movie("The Dark Knight", 2008, "Christopher Nolan", "Action", 9.0)
    interstellar = Movie("Interstellar", 2014, "Christopher Nolan", "Sci-Fi", 8.6)
    shawshank = Movie("The Shawshank Redemption", 1994, "Frank Darabont", "Drama", 9.3)

    collection1 = MovieCollection([inception, dark_knight, interstellar])
    collection2 = MovieCollection([dark_knight, shawshank])

    print("--- Колекція 1 (3 фільми) ---")
    print(collection1)
    print()
    print(f"len: {len(collection1)}, bool: {bool(collection1)}")
    print(f"collection[0]: {collection1[0]}")
    print(f"'Inception' in collection: {'Inception' in collection1}")

    combined = collection1 + collection2
    print()
    print(f"--- Об'єднання колекцій ({len(combined)} унікальних) ---")
    print(combined)

    print()
    print("--- Топ-2 за рейтингом ---")
    for index, movie in enumerate(combined.top_rated(2), start=1):
        print(f"  {index}. {movie}")


if __name__ == "__main__":
    main()
