import re
from typing import Any


class Field:
    pass


def _to_snake_case(name: str) -> str:
    first_pass = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", first_pass).lower()


class ModelMeta(type):
    _registry: dict[str, type] = {}

    def __new__(
        mcs,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[str, Any],
        **kwargs: Any,
    ) -> type:
        is_base = not any(base is not object for base in bases)
        abstract = bool(kwargs.pop("abstract", namespace.pop("abstract", False)))

        if not is_base:
            fields = {key: value for key, value in namespace.items() if isinstance(value, Field)}
            if not abstract and not fields:
                raise TypeError(f"Модель '{name}' не має жодного поля Field")
            if "__tablename__" not in namespace:
                namespace["__tablename__"] = _to_snake_case(name)

        cls = super().__new__(mcs, name, bases, namespace, **kwargs)
        if not is_base:
            tablename = str(namespace["__tablename__"])
            type.__setattr__(cls, "__tablename__", tablename)
            type.__setattr__(cls, "__abstract__", abstract)
            ModelMeta._registry[tablename] = cls
        return cls

    def __init__(
        cls,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[str, Any],
        **kwargs: Any,
    ) -> None:
        super().__init__(name, bases, namespace)
        if not any(base is not object for base in bases):
            return
        tablename = getattr(cls, "__tablename__", "")
        abstract = bool(getattr(cls, "__abstract__", False))
        suffix = " (abstract=True)" if abstract else ""
        print(f"[ModelMeta] Зареєстровано: {name} → таблиця '{tablename}'{suffix}")


class Model(metaclass=ModelMeta, abstract=True):
    pass


class User(Model):
    id = Field()
    username = Field()
    email = Field()


class Article(Model):
    id = Field()
    title = Field()
    content = Field()


class AbstractBase(Model, abstract=True):
    pass


try:

    class BadModel(Model):
        pass

except TypeError as error:
    print(f"TypeError: {error}")


def main() -> None:
    user = User()
    article = Article()
    print(f"User(): {user!r}")
    print(f"Article(): {article!r}")
    print(f"Реєстр: {ModelMeta._registry}")
    restored = ModelMeta._registry["user"]()
    print(f"З реєстру user: {restored!r}")
    print(f"Той самий клас: {type(restored) is User}")


if __name__ == "__main__":
    main()
