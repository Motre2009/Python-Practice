import functools
import sys
import time
from collections.abc import Callable
from typing import ParamSpec, TypeVar

sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]

P = ParamSpec("P")
R = TypeVar("R")


def timed(func: Callable[P, R]) -> Callable[P, R]:
    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        started = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - started
        print(f"[timed] {func.__name__} → {elapsed:.4f}с")
        return result

    return wrapper


def retry(
    max_attempts: int = 3,
    delay: float = 1.0,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            last_error: Exception | None = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as exc:
                    last_error = exc
                    print(f"[retry] Спроба {attempt}/{max_attempts} не вдалася: {exc}")
                    if attempt < max_attempts:
                        time.sleep(delay)
            raise RuntimeError(
                f"Не вдалося виконати {func.__name__} за {max_attempts} спроб"
            ) from last_error

        return wrapper

    return decorator


_call_count = 0


@timed
@retry(max_attempts=3, delay=0.1)
def unstable_api_call(url: str) -> str:
    """Симулює нестабільний API-виклик."""
    global _call_count
    _call_count += 1
    if _call_count < 3:
        raise ConnectionError("З'єднання втрачено")
    return f"200 OK: {url}"


def main() -> None:
    response = unstable_api_call("https://api.example.com/data")
    print(response)
    print(f"Ім'я функції: {unstable_api_call.__name__}")
    print(f"Документація: {unstable_api_call.__doc__}")


if __name__ == "__main__":
    main()
