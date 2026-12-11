class BrokenTeam:
    members: list[str] = []

    def __init__(self, name: str) -> None:
        self.name = name

    def add_member(self, member_name: str) -> None:
        self.members.append(member_name)


class CorrectTeam:
    def __init__(self, name: str) -> None:
        self.name = name
        self.members: list[str] = []

    def add_member(self, member_name: str) -> None:
        self.members.append(member_name)


def main() -> None:
    team_a = BrokenTeam("Devs")
    team_b = BrokenTeam("Designers")
    team_a.add_member("Олена")

    print(f"BrokenTeam 'Devs': {team_a.members}")
    print(f"BrokenTeam 'Designers' після додавання в 'Devs': {team_b.members}")
    print(f"Спільний список: {team_a.members is team_b.members}")

    team_c = CorrectTeam("Devs")
    team_d = CorrectTeam("Designers")
    team_c.add_member("Олена")

    print(f"CorrectTeam 'Devs': {team_c.members}")
    print(f"CorrectTeam 'Designers': {team_d.members}")
    print(f"Різні списки: {team_c.members is not team_d.members}")


if __name__ == "__main__":
    main()
