from abc import ABC, abstractmethod


class BaseNotifier(ABC):
    @abstractmethod
    def send(self, user_id: int, message: str) -> bool: ...

    @abstractmethod
    def close(self) -> None: ...

    def send_bulk(self, user_ids: list[int], message: str) -> dict[int, bool]:
        return {user_id: self.send(user_id, message) for user_id in user_ids}


class EmailNotifier(BaseNotifier):
    def __init__(self, server: str) -> None:
        self.server = server

    def send(self, user_id: int, message: str) -> bool:
        print(f"[EMAIL] → user {user_id}: {message}")
        return True

    def close(self) -> None:
        print("[EMAIL] З'єднання закрито.")


class SmsNotifier(BaseNotifier):
    def send(self, user_id: int, message: str) -> bool:
        print(f"[SMS] → user {user_id}: {message}")
        return True

    def close(self) -> None:
        print("[SMS] З'єднання закрито.")


class IncompleteNotifier(BaseNotifier):
    def send(self, user_id: int, message: str) -> bool:
        print(f"[INCOMPLETE] → user {user_id}: {message}")
        return True


def main() -> None:
    try:
        BaseNotifier()  # type: ignore[abstract]
    except TypeError as error:
        print("BaseNotifier error:", error)

    try:
        IncompleteNotifier()  # type: ignore[abstract]
    except TypeError as error:
        print("IncompleteNotifier error:", error)

    email = EmailNotifier("smtp")
    results = email.send_bulk([1, 2], "Привіт")
    print("send_bulk:", results)
    print("isinstance:", isinstance(email, BaseNotifier))
    print("BaseNotifier.__abstractmethods__:", BaseNotifier.__abstractmethods__)
    print("EmailNotifier.__abstractmethods__:", EmailNotifier.__abstractmethods__)


if __name__ == "__main__":
    main()
