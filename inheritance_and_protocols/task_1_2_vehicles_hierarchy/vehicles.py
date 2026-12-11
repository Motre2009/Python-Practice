class Vehicle:
    def __init__(self, brand: str, year: int) -> None:
        self.brand = brand
        self.year = year

    def start_engine(self) -> str:
        return f"Двигун {self.brand} ({self.year}) запущено."

    def __repr__(self) -> str:
        return f"Vehicle(brand={self.brand!r}, year={self.year})"


class Car(Vehicle):
    def __init__(self, brand: str, year: int, num_doors: int = 4) -> None:
        super().__init__(brand, year)
        self.num_doors = num_doors

    def start_engine(self) -> str:
        parent = super().start_engine()
        return f"{parent} [Перевірка ременів безпеки]"

    def __repr__(self) -> str:
        return (
            f"Car(brand={self.brand!r}, year={self.year}, num_doors={self.num_doors})"
        )


class ElectricCar(Car):
    def __init__(
        self, brand: str, year: int, battery_kwh: float, num_doors: int = 4
    ) -> None:
        super().__init__(brand, year, num_doors)
        self.battery_kwh = battery_kwh

    def start_engine(self) -> str:
        return f"{self.brand}: Тихий запуск. Заряд: 100%"

    def charge(self, kwh: float) -> None:
        print(f"{self.brand}: Заряджання на {kwh} кВт·год.")

    def __repr__(self) -> str:
        return (
            f"ElectricCar(brand={self.brand!r}, year={self.year}, "
            f"battery_kwh={self.battery_kwh})"
        )


def main() -> None:
    vehicles: list[Vehicle] = [
        Vehicle("Toyota", 2010),
        Car("Volvo", 2020),
        ElectricCar("Tesla", 2024, 75.0),
    ]
    for vehicle in vehicles:
        print(vehicle.start_engine())


if __name__ == "__main__":
    main()
