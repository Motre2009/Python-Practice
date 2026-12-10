import platform
import sys


def main():
    name = input("Як тебе звати? ")
    print(f"Привіт, {name}!")
    print(f"Python версія: {sys.version}")
    print(f"ОС: {platform.system()} {platform.release()}")
    print(f"Архітектура: {platform.machine()}")

    # Порахуємо факторіал
    n = 5
    result = 1
    for i in range(1, n + 1):
        result *= i
    print(f"{n}! = {result}")

    # Робота зі списком
    fruits = ["яблуко", "банан", "апельсин", "груша"]
    print(f"\nФрукти: {', '.join(fruits)}")
    print(f"Кількість фруктів: {len(fruits)}")
    print(f"Зворотній порядок: {', '.join(reversed(fruits))}")


if __name__ == "__main__":
    main()
