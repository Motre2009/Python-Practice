def decimal_to_binary(n):
    """Конвертує десяткове число у двійкове."""
    if n == 0:
        return "0"
    result = ""
    while n > 0:
        result = str(n % 2) + result
        n //= 2
    return result


def decimal_to_hex(n):
    """Конвертує десяткове число у шістнадцяткове."""
    hex_chars = "0123456789ABCDEF"
    if n == 0:
        return "0"
    result = ""
    while n > 0:
        result = hex_chars[n % 16] + result
        n //= 16
    return result


def binary_to_decimal(binary_str):
    """Конвертує двійкове число у десяткове."""
    result = 0
    for char in binary_str:
        result = result * 2 + int(char)
    return result


def main():
    print("=== Конвертер числових систем ===\n")

    # Демонстрація конвертації
    numbers = [0, 1, 5, 10, 16, 255, 1024]

    print(f"{'Десяткова':<12} {'Двійкова':<16} {'Шістнадцяткова':<16}")
    print("-" * 44)

    for num in numbers:
        binary = decimal_to_binary(num)
        hex_val = decimal_to_hex(num)
        print(f"{num:<12} {binary:<16} {hex_val:<16}")

    # Інтерактивна частина
    print("\n--- Інтерактивний режим ---")
    while True:
        print("\nОберіть опцію:")
        print("1. Десяткова -> Двійкова")
        print("2. Десяткова -> Шістнадцяткова")
        print("3. Двійкова -> Десяткова")
        print("4. Вихід")

        choice = input("\nВаш вибір (1-4): ")

        if choice == "4":
            print("До побачення!")
            break

        if choice == "1":
            n = int(input("Введіть десяткове число: "))
            print(f"Результат: {decimal_to_binary(n)}")
        elif choice == "2":
            n = int(input("Введіть десяткове число: "))
            print(f"Результат: {decimal_to_hex(n)}")
        elif choice == "3":
            b = input("Введіть двійкове число: ")
            print(f"Результат: {binary_to_decimal(b)}")
        else:
            print("Невідома опція. Спробуйте ще раз.")


if __name__ == "__main__":
    main()
