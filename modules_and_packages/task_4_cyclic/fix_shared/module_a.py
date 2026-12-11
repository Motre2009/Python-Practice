from common import get_a_name, get_b_name


def describe_a() -> str:
    return get_a_name()


def run() -> None:
    print(f"Running A and calling B: {get_b_name()}")
