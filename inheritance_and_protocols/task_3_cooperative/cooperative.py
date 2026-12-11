from typing import Any


class A:
    def greet(self) -> str:
        return "A"


class B(A):
    def greet(self) -> str:
        return f"B → {super().greet()}"


class C(A):
    def greet(self) -> str:
        return f"C → {super().greet()}"


class D(B, C):
    def greet(self) -> str:
        return f"D → {super().greet()}"


class GraphicElement:
    def __init__(self, color: str = "black", **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.color = color


class ClickableElement:
    def __init__(self, on_click: str = "none", **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.on_click = on_click


class Button(GraphicElement, ClickableElement):
    def __init__(self, label: str, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.label = label


def main() -> None:
    print("D.__mro__:", D.__mro__)
    print("D().greet():", D().greet())

    btn = Button(label="OK", color="blue", on_click="submit")
    print("color:", btn.color)
    print("on_click:", btn.on_click)
    print("label:", btn.label)


if __name__ == "__main__":
    main()
