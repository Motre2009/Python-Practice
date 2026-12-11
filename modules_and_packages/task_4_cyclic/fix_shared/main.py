import module_a
import module_b


def main() -> None:
    module_a.run()
    module_b.run()
    print(f"A: {module_a.describe_a()}")
    print(f"B: {module_b.describe_b()}")


if __name__ == "__main__":
    main()
