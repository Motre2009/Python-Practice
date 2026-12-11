from common import get_a_name, get_b_name


def describe_b() -> str:
    return get_b_name()


def run() -> None:
    print(f"Running B and calling A: {get_a_name()}")
