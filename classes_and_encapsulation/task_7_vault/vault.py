class SecureVault:
    def __init__(self, owner: str) -> None:
        self.owner = owner
        self._location = "Швейцарський банк"
        self.__passcode = "1234-5678-super-secret"


def main() -> None:
    my_vault = SecureVault("Олександр")

    print(f"Публічний owner: {my_vault.owner}")
    print(f"Захищений _location: {my_vault._location}")

    try:
        print(my_vault.__passcode)
    except AttributeError as error:
        print(f"Прямий доступ до __passcode: {error}")

    my_vault._SecureVault__passcode = "0000-1111-new-secret"  # type: ignore[attr-defined]
    print(f"Після Name Mangling: {my_vault._SecureVault__passcode}")  # type: ignore[attr-defined]


if __name__ == "__main__":
    main()
