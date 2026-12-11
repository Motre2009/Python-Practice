class Calculator:
    def add(self, a: float, b: float) -> float:
        return a + b


def main() -> None:
    calc = Calculator()

    bound_result = calc.add(10, 5)
    unbound_result = Calculator.add(calc, 10, 5)

    print(f"calc.add(10, 5) = {bound_result}")
    print(f"Calculator.add(calc, 10, 5) = {unbound_result}")
    print(f"type(calc.add) = {type(calc.add)}")
    print(f"type(Calculator.add) = {type(Calculator.add)}")


if __name__ == "__main__":
    main()
