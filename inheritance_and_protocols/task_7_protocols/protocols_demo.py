from typing import Protocol, runtime_checkable


class Notifier(Protocol):
    def send(self, user_id: int, message: str) -> bool: ...

    def close(self) -> None: ...


class EmailTransport:
    def send(self, user_id: int, message: str) -> bool:
        print(f"[EMAIL] → user {user_id}: {message}")
        return True

    def close(self) -> None:
        print("[EMAIL] закрито.")


class SlackTransport:
    def send(self, user_id: int, message: str) -> bool:
        print(f"[SLACK] → user {user_id}: {message}")
        return True

    def close(self) -> None:
        print("[SLACK] закрито.")


@runtime_checkable
class Drawable(Protocol):
    def draw(self, x: int, y: int) -> None: ...

    def resize(self, factor: float) -> None: ...


class Circle:
    def draw(self, x: int, y: int) -> None:
        print(f"Circle.draw({x}, {y})")

    def resize(self, factor: float) -> None:
        print(f"Circle.resize({factor})")


class Square:
    def draw(self, x: int, y: int) -> None:
        print(f"Square.draw({x}, {y})")


def send_notification(transport: Notifier, user_id: int, message: str) -> bool:
    return transport.send(user_id, message)


def main() -> None:
    email = EmailTransport()
    slack = SlackTransport()
    print("email send:", send_notification(email, 1, "Привіт"))
    print("slack send:", send_notification(slack, 2, "Привіт"))
    email.close()
    slack.close()

    circle = Circle()
    square = Square()
    print("isinstance(circle, Drawable):", isinstance(circle, Drawable))
    print("isinstance(square, Drawable):", isinstance(square, Drawable))


if __name__ == "__main__":
    main()
