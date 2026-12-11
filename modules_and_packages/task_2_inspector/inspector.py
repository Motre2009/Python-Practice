import os
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
TASK_1_DIR = PROJECT_DIR.parent / "task_1_utilities"
EXTRA_LIBS_DIR = PROJECT_DIR / "extra_libs"

sys.path.insert(0, str(TASK_1_DIR))

import utilities


def show_sys_path() -> None:
    print(f"Тип sys.path: {type(sys.path)}")
    print("Вміст sys.path:")
    for index, entry in enumerate(sys.path):
        resolved = Path(entry or ".").resolve()
        marker = "  <-- директорія проєкту" if resolved == PROJECT_DIR else ""
        print(f"  {index}: {entry}{marker}")


def try_import_helper_without_path() -> None:
    try:
        import helper
    except ModuleNotFoundError as error:
        print(f"ModuleNotFoundError: {error}")


def main() -> None:
    show_sys_path()
    print(f"\nПоточна директорія (os.getcwd): {os.getcwd()}")
    print(f"Директорія проєкту (__file__): {PROJECT_DIR}")

    print(f"\n'utilities' у sys.modules: {'utilities' in sys.modules}")
    vat = utilities.calculate_vat(100.0)
    print(f"ПДВ для 100 грн: {utilities.format_currency(vat)}")

    print("\n--- Спроба import helper без зміни sys.path ---")
    try_import_helper_without_path()

    print("\n--- Додаємо extra_libs до sys.path ---")
    sys.path.append(str(EXTRA_LIBS_DIR))
    import helper

    helper.say_hello()
    print(f"'helper' у sys.modules: {'helper' in sys.modules}")


if __name__ == "__main__":
    main()
