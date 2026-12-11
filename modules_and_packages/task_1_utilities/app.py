import utilities
import utilities as utils
from utilities import calculate_vat, format_currency


def main() -> None:
    price = 100.0

    vat_via_module = utilities.calculate_vat(price)
    print(f"1) import utilities: ПДВ = {utilities.format_currency(vat_via_module)}")

    vat_via_names = calculate_vat(price)
    print(f"2) from utilities import ...: ПДВ = {format_currency(vat_via_names)}")

    vat_via_alias = utils.calculate_vat(price)
    print(f"3) import utilities as utils: ПДВ = {utils.format_currency(vat_via_alias)}")

    total = price + vat_via_module
    print(f"\nЦіна без ПДВ: {format_currency(price)}")
    print(f"ПДВ ({utilities.VAT_RATE:.0%}): {format_currency(vat_via_module)}")
    print(f"Ціна з ПДВ: {format_currency(total)}")

    print(f"\nУсі три імпорти вказують на один модуль: {utilities is utils}")


if __name__ == "__main__":
    main()
