from dataclasses import dataclass


def clamp(value: float) -> float:
    return max(0.0, min(100.0, value))


@dataclass
class Needs:
    satiety: float = 85
    happiness: float = 75
    energy: float = 85
    hygiene: float = 90
    health: float = 100
    bond: float = 10

    def change(self, **changes: float) -> None:
        for name, delta in changes.items():
            setattr(self, name, clamp(getattr(self, name) + delta))

    def advance(self, seconds: float, *, sleeping: bool = False, offline: bool = False) -> None:
        hours = max(0, seconds) / 3600
        if offline:
            hours = min(hours, 8)
        self.change(
            satiety=-hours * 3.5,
            happiness=-hours * 1.6,
            hygiene=-hours * 1.8,
            energy=hours * (600 if sleeping else -2.8),
        )
        neglected = min(self.satiety, self.hygiene) < 22
        self.change(health=hours * (-1.5 if neglected else 2))
        self.health = max(15.0, self.health)
