import csv
import io
import json
from typing import Any, cast

import yaml


class Serializer:
    _registry: dict[str, type["Serializer"]] = {}

    def __init_subclass__(cls, format_name: str = "", **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if not format_name:
            format_name = cls.__name__.lower().replace("serializer", "")
        cls._registry[format_name] = cls
        print(f"[Registry] Зареєстровано: {format_name!r} → {cls.__name__}")

    @classmethod
    def get(cls, format_name: str) -> "Serializer":
        serializer_cls = cls._registry.get(format_name)
        if serializer_cls is None:
            raise ValueError(f"Невідомий формат: {format_name!r}. Доступні: {list(cls._registry)}")
        return serializer_cls()

    def serialize(self, data: object) -> str:
        raise NotImplementedError


class JSONSerializer(Serializer, format_name="json"):
    def serialize(self, data: object) -> str:
        return json.dumps(data, ensure_ascii=False, indent=2)


class CSVSerializer(Serializer, format_name="csv"):
    def serialize(self, data: object) -> str:
        rows = cast(list[dict[str, object]], data)
        if not rows:
            return ""
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        return buffer.getvalue().rstrip("\n")


class YAMLSerializer(Serializer):
    def serialize(self, data: object) -> str:
        return yaml.safe_dump(data, allow_unicode=True, sort_keys=False).rstrip("\n")


def main() -> None:
    print()
    print(f"Реєстр: {Serializer._registry}")

    data = [{"name": "Іван", "age": 30}, {"name": "Марія", "age": 25}]

    print("\n--- JSON ---")
    print(Serializer.get("json").serialize(data))

    print("\n--- CSV ---")
    print(Serializer.get("csv").serialize(data))

    print("\n--- YAML ---")
    print(Serializer.get("yaml").serialize(data))

    print("\n--- Невідомий формат ---")
    try:
        Serializer.get("xml")
    except ValueError as error:
        print(f"ValueError: {error}")


if __name__ == "__main__":
    main()
