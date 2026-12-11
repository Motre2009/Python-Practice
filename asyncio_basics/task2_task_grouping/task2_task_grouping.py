import asyncio
import random


async def download_file(file_id: int, fail: bool = False) -> str:
    delay = random.uniform(0.5, 2.0)
    print(f"  [Файл {file_id}] Початок завантаження ({delay:.1f}s)...")

    if fail:
        await asyncio.sleep(delay / 2)
        raise ValueError(f"Помилка завантаження файлу {file_id}")

    await asyncio.sleep(delay)
    print(f"  [Файл {file_id}] Завантажено")
    return f"file_{file_id}.dat"


async def test_gather_no_exceptions() -> None:
    print("=== Варіант A: gather(return_exceptions=False) ===")
    random.seed(1)
    try:
        await asyncio.gather(
            download_file(1),
            download_file(2),
            download_file(3, fail=True),
            download_file(4),
            download_file(5),
        )
    except Exception as e:
        print(f"Перехоплено: {type(e).__name__}: {e}")

    await asyncio.sleep(2)
    print()


async def test_gather_with_exceptions() -> None:
    print("=== Варіант B: gather(return_exceptions=True) ===")
    random.seed(1)
    results = await asyncio.gather(
        download_file(1),
        download_file(2),
        download_file(3, fail=True),
        download_file(4),
        download_file(5),
        return_exceptions=True,
    )
    for result in results:
        print(f"  Результат: {result!r}")
    print()


async def test_task_group() -> None:
    print("=== Варіант C: TaskGroup ===")
    random.seed(1)
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(download_file(1))
            tg.create_task(download_file(2))
            tg.create_task(download_file(3, fail=True))
            tg.create_task(download_file(4))
            tg.create_task(download_file(5))
    except* ValueError as eg:
        print(f"Перехоплено групу помилок: {eg.exceptions}")
    print()


async def main() -> None:
    await test_gather_no_exceptions()
    await test_gather_with_exceptions()
    await test_task_group()


if __name__ == "__main__":
    asyncio.run(main())
