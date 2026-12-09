from dataclasses import dataclass
from enum import Enum, auto
from math import inf


class State(Enum):
    IDLE = auto()
    WALKING = auto()
    RUNNING = auto()
    SITTING = auto()
    SLEEPING = auto()
    EATING = auto()
    PLAYING = auto()
    CURIOUS = auto()
    HAPPY = auto()
    SAD = auto()
    DRAGGED = auto()
    FALLING = auto()
    LANDING = auto()
    FAINTED = auto()
    CRYING = auto()
    YAWNING = auto()


@dataclass
class StateMachine:
    state: State = State.IDLE
    started: float = 0.0
    deadline: float = inf

    def enter(self, state: State, now: float, duration: float = inf) -> None:
        self.state = state
        self.started = now
        self.deadline = now + duration

    def expired(self, now: float) -> bool:
        return now >= self.deadline
