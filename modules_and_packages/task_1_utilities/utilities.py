VAT_RATE = 0.20


def calculate_vat(price: float) -> float:
    return price * VAT_RATE


def format_currency(amount: float) -> str:
    return f"{amount:.2f} грн"
