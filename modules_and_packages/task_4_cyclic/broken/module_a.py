import module_b


def get_a_name() -> str:
    return "Module A"


def run() -> None:
    print(f"Running A and calling B: {module_b.get_b_name()}")


print(module_b.get_b_name())
