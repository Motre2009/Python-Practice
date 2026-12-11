import asyncio

bank_balance = 1000
lock = asyncio.Lock()


async def withdraw_unsafe(amount: int, client_id: int) -> None:
    global bank_balance

    if bank_balance >= amount:
        print(f"[Клієнт {client_id}] Баланс достатній ({bank_balance} грн). Знімаю {amount} грн...")
        await asyncio.sleep(0.01)
        bank_balance -= amount
        print(f"[Клієнт {client_id}] Знято {amount} грн. Залишок: {bank_balance} грн")
    else:
        print(f"[Клієнт {client_id}] Недостатньо коштів")


async def withdraw_safe(amount: int, client_id: int) -> None:
    global bank_balance

    async with lock:
        if bank_balance >= amount:
            print(
                f"[Клієнт {client_id}] Баланс достатній ({bank_balance} грн). "
                f"Знімаю {amount} грн..."
            )
            await asyncio.sleep(0.01)
            bank_balance -= amount
            print(f"[Клієнт {client_id}] Знято {amount} грн. Залишок: {bank_balance} грн")
        else:
            print(f"[Клієнт {client_id}] Недостатньо коштів")


async def test_without_lock() -> None:
    global bank_balance
    bank_balance = 1000
    print("=== Без Lock ===")
    print(f"Початковий баланс: {bank_balance} грн\n")

    await asyncio.gather(*(withdraw_unsafe(300, client_id) for client_id in range(1, 6)))

    print(f"\nФінальний баланс: {bank_balance} грн")
    print("Очікувалося: -500 грн (deficit), якщо race condition\n")


async def test_with_lock() -> None:
    global bank_balance
    bank_balance = 1000
    print("=== З Lock ===")
    print(f"Початковий баланс: {bank_balance} грн\n")

    await asyncio.gather(*(withdraw_safe(300, client_id) for client_id in range(1, 6)))

    print(f"\nФінальний баланс: {bank_balance} грн")
    print("Очікувалося: 100 грн (3 клієнти успішно, 2 відмовлено)\n")


async def main() -> None:
    await test_without_lock()
    await test_with_lock()


if __name__ == "__main__":
    asyncio.run(main())
