import module_a


def get_b_name() -> str:
    return "Module B"


def run() -> None:
    print(f"Running B and calling A: {module_a.get_a_name()}")
