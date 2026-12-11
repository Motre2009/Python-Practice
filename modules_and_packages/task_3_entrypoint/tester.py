import math_ops


def main() -> None:
    number = 5.0
    result = math_ops.double(number)
    print(f"double({number}) = {result}")
    print(f"__name__ модуля math_ops при імпорті: {math_ops.__name__}")


if __name__ == "__main__":
    main()
