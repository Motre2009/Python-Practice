from typing import cast


class AppSettings:
    _instance: "AppSettings | None" = None

    def __new__(cls, *args: object, **kwargs: object) -> "AppSettings":
        instance = cls._instance
        if instance is None:
            instance = cast("AppSettings", super().__new__(cls))
            cls._instance = instance
        return instance

    def __init__(self, db_url: str, debug: bool = False) -> None:
        if not hasattr(self, "_initialized"):
            self.db_url = db_url
            self.debug = debug
            self._initialized = True


def main() -> None:
    settings1 = AppSettings("postgresql://localhost/db", debug=True)
    settings2 = AppSettings("mysql://prod/db", debug=False)

    print(f"settings1 is settings2: {settings1 is settings2}")
    print(f"settings2.db_url: {settings2.db_url}")
    print(f"settings2.debug: {settings2.debug}")


if __name__ == "__main__":
    main()
