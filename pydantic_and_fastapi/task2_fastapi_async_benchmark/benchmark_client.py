import asyncio
import io
import sys
import time
from typing import Any

import httpx

ENDPOINTS = [
    "cpu-bound-sync",
    "cpu-bound-async",
    "io-bound-sync",
    "io-bound-async",
]
REQUEST_COUNT = 10
BASE_URL = "http://127.0.0.1:8000"


async def send_requests(
    endpoint: str, count: int = REQUEST_COUNT
) -> tuple[float, list[httpx.Response]]:
    url = f"{BASE_URL}/{endpoint}"
    start = time.perf_counter()

    async with httpx.AsyncClient(timeout=120.0) as client:
        tasks = [client.get(url) for _ in range(count)]
        responses = await asyncio.gather(*tasks)

    total_time = time.perf_counter() - start
    return total_time, list(responses)


def response_durations(responses: list[httpx.Response]) -> list[float]:
    durations: list[float] = []
    for response in responses:
        data: dict[str, Any] = response.json()
        durations.append(float(data["duration"]))
    return durations


def print_row(
    endpoint: str, total: float, durations: list[float], statuses: str
) -> None:
    print(
        f"{endpoint:<18} | {total:>8.2f} | "
        f"{min(durations):>7.2f} | {max(durations):>7.2f} | {statuses}"
    )


async def main() -> None:
    print(f"Запуск benchmark: {REQUEST_COUNT} паралельних запитів на кожен ендпоінт\n")
    print(f"{'Ендпоінт':<18} | {'Всього':>8} | {'Мін':>7} | {'Макс':>7} | Статуси")
    print("-" * 70)

    for endpoint in ENDPOINTS:
        total_time, responses = await send_requests(endpoint)
        durations = response_durations(responses)
        statuses = ",".join(
            sorted({str(response.status_code) for response in responses})
        )
        print_row(endpoint, total_time, durations, statuses)

    print()


if __name__ == "__main__":
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main())
