import json
from abc import ABC, abstractmethod
from typing import Protocol


class SerializerProtocol(Protocol):
    def dumps(self, data: object) -> bytes: ...

    def loads(self, raw: bytes) -> object: ...


class JsonSerializer:
    def dumps(self, data: object) -> bytes:
        return json.dumps(data).encode("utf-8")

    def loads(self, raw: bytes) -> object:
        result: object = json.loads(raw.decode("utf-8"))
        return result


class SimpleSerializer:
    def dumps(self, data: object) -> bytes:
        return str(data).encode()

    def loads(self, raw: bytes) -> object:
        return raw.decode()


class BaseStorage(ABC):
    def __init__(self, serializer: SerializerProtocol) -> None:
        self._serializer = serializer

    @abstractmethod
    def save(self, key: str, data: object) -> None: ...

    @abstractmethod
    def load(self, key: str) -> object | None: ...


class InMemoryStorage(BaseStorage):
    def __init__(self, serializer: SerializerProtocol) -> None:
        super().__init__(serializer)
        self._data: dict[str, bytes] = {}

    def save(self, key: str, data: object) -> None:
        self._data[key] = self._serializer.dumps(data)

    def load(self, key: str) -> object | None:
        raw = self._data.get(key)
        if raw is None:
            return None
        return self._serializer.loads(raw)


def main() -> None:
    json_storage = InMemoryStorage(JsonSerializer())
    json_storage.save("name", "Тарас")
    json_storage.save("count", 3)
    print("json name:", json_storage.load("name"))
    print("json count:", json_storage.load("count"))

    simple_storage = InMemoryStorage(SimpleSerializer())
    simple_storage.save("name", "Тарас")
    simple_storage.save("count", 3)
    print("simple name:", simple_storage.load("name"))
    print("simple count:", simple_storage.load("count"))


if __name__ == "__main__":
    main()
