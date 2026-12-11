import sys
import tracemalloc


class RegularPoint:
    def __init__(self, x: float, y: float, z: float) -> None:
        self.x = x
        self.y = y
        self.z = z


class SlottedPoint:
    __slots__ = ("x", "y", "z")

    def __init__(self, x: float, y: float, z: float) -> None:
        self.x = x
        self.y = y
        self.z = z


def measure_regular_memory() -> float:
    tracemalloc.start()
    _points = [RegularPoint(i, i * 2, i * 3) for i in range(100_000)]
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak / 1024 / 1024


def measure_slotted_memory() -> float:
    tracemalloc.start()
    _points = [SlottedPoint(i, i * 2, i * 3) for i in range(100_000)]
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak / 1024 / 1024


def main() -> None:
    regular = RegularPoint(1.0, 2.0, 3.0)
    slotted = SlottedPoint(1.0, 2.0, 3.0)

    print(f"Розмір RegularPoint: {sys.getsizeof(regular)} байт")
    print(f"Розмір SlottedPoint: {sys.getsizeof(slotted)} байт")
    print(f"RegularPoint peak memory: {measure_regular_memory():.2f} MB")
    print(f"SlottedPoint peak memory: {measure_slotted_memory():.2f} MB")

    regular.color = "red"  # type: ignore[attr-defined]
    print(f"RegularPoint.color: {regular.color}")  # type: ignore[attr-defined]

    try:
        slotted.color = "red"  # type: ignore[attr-defined]
    except AttributeError as error:
        print(f"SlottedPoint AttributeError: {error}")


if __name__ == "__main__":
    main()
