import asyncio
import time


async def cook_soup() -> str:
    print("[Суп] Починаю готувати суп...")
    time.sleep(3)
    print("[Суп] Суп готовий!")
    return "Суп"


async def cook_main_dish() -> str:
    print("[Основна страва] Починаю готувати основну страву...")
    time.sleep(5)
    print("[Основна страва] Основна страва готова!")
    return "Основна страва"


async def bake_dessert() -> str:
    print("[Десерт] Починаю пекти десерт...")
    time.sleep(2)
    print("[Десерт] Десерт готовий!")
    return "Десерт"


async def concurrent_cooking_with_time_sleep() -> None:
    print("=== Конкурентне приготування через asyncio.gather(), але з time.sleep() ===")
    start = time.perf_counter()

    await asyncio.gather(cook_soup(), cook_main_dish(), bake_dessert())

    elapsed = time.perf_counter() - start
    print(f"Загальний час: {elapsed:.2f}s\n")


async def main() -> None:
    await concurrent_cooking_with_time_sleep()


if __name__ == "__main__":
    asyncio.run(main())
