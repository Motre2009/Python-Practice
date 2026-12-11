import asyncio
import time


async def cook_soup() -> str:
    print("[Суп] Починаю готувати суп...")
    await asyncio.sleep(3)
    print("[Суп] Суп готовий!")
    return "Суп"


async def cook_main_dish() -> str:
    print("[Основна страва] Починаю готувати основну страву...")
    await asyncio.sleep(5)
    print("[Основна страва] Основна страва готова!")
    return "Основна страва"


async def bake_dessert() -> str:
    print("[Десерт] Починаю пекти десерт...")
    await asyncio.sleep(2)
    print("[Десерт] Десерт готовий!")
    return "Десерт"


async def sequential_cooking() -> None:
    print("=== Послідовне приготування ===")
    start = time.perf_counter()

    await cook_soup()
    await cook_main_dish()
    await bake_dessert()

    elapsed = time.perf_counter() - start
    print(f"Загальний час: {elapsed:.2f}s\n")


async def concurrent_cooking() -> None:
    print("=== Конкурентне приготування ===")
    start = time.perf_counter()

    await asyncio.gather(cook_soup(), cook_main_dish(), bake_dessert())

    elapsed = time.perf_counter() - start
    print(f"Загальний час: {elapsed:.2f}s\n")


async def main() -> None:
    await sequential_cooking()
    await concurrent_cooking()


if __name__ == "__main__":
    asyncio.run(main())
