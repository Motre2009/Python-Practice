import requests


def main() -> None:
    response = requests.get("https://httpbin.org/get", timeout=10)
    print(f"Статус-код: {response.status_code}")
    print("JSON-відповідь:")
    print(response.json())


if __name__ == "__main__":
    main()
