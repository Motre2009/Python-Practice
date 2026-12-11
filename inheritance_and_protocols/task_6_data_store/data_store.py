from abc import ABC, abstractmethod


class DataStore(ABC):
    @property
    @abstractmethod
    def connection_string(self) -> str: ...

    @classmethod
    @abstractmethod
    def from_config(cls, config: dict) -> "DataStore": ...

    @staticmethod
    @abstractmethod
    def validate_config(config: dict) -> bool: ...

    @abstractmethod
    def execute(self, query: str) -> list: ...


class PostgreSQLStore(DataStore):
    def __init__(self, host: str, port: int, db: str) -> None:
        self._conn_str = f"postgresql://{host}:{port}/{db}"

    @property
    def connection_string(self) -> str:
        return self._conn_str

    @classmethod
    def from_config(cls, config: dict) -> "PostgreSQLStore":
        host = str(config["host"])
        port = int(config.get("port", 5432))
        db = str(config["db"])
        return cls(host, port, db)

    @staticmethod
    def validate_config(config: dict) -> bool:
        return "host" in config and "db" in config

    def execute(self, query: str) -> list:
        print(f"[PG] Виконання: {query}")
        return []


def main() -> None:
    config = {"host": "localhost", "db": "mydb"}
    print("validate_config:", PostgreSQLStore.validate_config(config))
    store = PostgreSQLStore.from_config(config)
    print("connection_string:", store.connection_string)
    print("execute:", store.execute("SELECT 1"))


if __name__ == "__main__":
    main()
