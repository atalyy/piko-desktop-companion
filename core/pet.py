from dataclasses import dataclass, field
from time import time

from core.needs import Needs


@dataclass
class Settings:
    size: int = 100
    volume: int = 35
    movement: int = 50
    speech: int = 40
    topmost: bool = True
    quiet: bool = False
    hide_fullscreen: bool = True
    startup: bool = False


@dataclass
class Pet:
    name: str = "Popo"
    needs: Needs = field(default_factory=Needs)
    settings: Settings = field(default_factory=Settings)
    age_seconds: float = 0
    xp: int = 0
    inventory: list[str] = field(default_factory=lambda: ["plain"])
    outfit: str = "plain"
    position: tuple[int, int] | None = None
    last_active: float = field(default_factory=time)

    def care(self, action: str) -> None:
        changes = {
            "feed": dict(satiety=22, happiness=2),
            "love": dict(happiness=5, bond=2),
            "play": dict(happiness=14, energy=-7, satiety=-3, hygiene=-3, bond=2),
            "clean": dict(hygiene=28, health=3),
            "sleep": dict(bond=1),
        }
        self.needs.change(**changes[action])
        self.xp += 1
        if self.xp >= 5 and "leaf" not in self.inventory:
            self.inventory.append("leaf")
