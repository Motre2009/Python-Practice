def get_b_name() -> str:
    return "Module B"


def run() -> None:
    from module_a import get_a_name

    print(f"Running B and calling A: {get_a_name()}")
