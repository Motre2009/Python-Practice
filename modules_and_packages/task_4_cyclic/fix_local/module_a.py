def get_a_name() -> str:
    return "Module A"


def run() -> None:
    from module_b import get_b_name

    print(f"Running A and calling B: {get_b_name()}")
