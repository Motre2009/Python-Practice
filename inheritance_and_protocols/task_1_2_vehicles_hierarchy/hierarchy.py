from vehicles import Car, ElectricCar, Vehicle


def all_subclasses(cls: type) -> list[type]:
    result: list[type] = []
    subclasses: list[type] = cls.__subclasses__()
    for subclass in subclasses:
        result.append(subclass)
        result.extend(all_subclasses(subclass))
    return result


def main() -> None:
    print("ElectricCar.__base__:", ElectricCar.__base__)
    print("ElectricCar.__bases__:", ElectricCar.__bases__)
    print("ElectricCar.__mro__:", ElectricCar.__mro__)
    print("Vehicle.__subclasses__():", Vehicle.__subclasses__())
    print("Car.__subclasses__():", Car.__subclasses__())

    tesla = ElectricCar("Tesla", 2024, 75.0)
    print("isinstance(tesla, ElectricCar):", isinstance(tesla, ElectricCar))
    print("isinstance(tesla, Car):", isinstance(tesla, Car))
    print("isinstance(tesla, Vehicle):", isinstance(tesla, Vehicle))
    print("isinstance(tesla, object):", isinstance(tesla, object))

    pairs: list[tuple[type, type]] = [
        (ElectricCar, Car),
        (ElectricCar, Vehicle),
        (Car, Vehicle),
        (Vehicle, Car),
        (Car, ElectricCar),
        (ElectricCar, object),
    ]
    for child, parent in pairs:
        print(
            f"issubclass({child.__name__}, {parent.__name__}):",
            issubclass(child, parent),
        )

    print("All Vehicle subclasses:", all_subclasses(Vehicle))


if __name__ == "__main__":
    main()
