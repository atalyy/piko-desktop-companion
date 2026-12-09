from dataclasses import dataclass, fields
from math import exp, pi, sin
from random import Random

from core.state_machine import State, StateMachine


@dataclass
class Pose:
    stretch: float = 0
    lift: float = 0
    lean: float = 0
    stride: float = 0
    arm: float = 0
    gaze_x: float = 0
    gaze_y: float = 0
    prone: float = 0


class Animator:
    def __init__(self, now: float):
        self.random = Random()
        self.next_blink = now + 2
        self.pose = Pose()

    def sample(self, fsm: StateMachine, now: float, dt: float, facing: int,
               gaze: tuple[float, float], *, fall_pitch: float = 0.0) -> tuple[Pose, float]:
        state = fsm.state
        t = max(0, now - fsm.started)
        breath = sin(now * (1.9 if state is State.SLEEPING else 2.6))
        target = Pose(stretch=breath * .022, gaze_x=gaze[0], gaze_y=gaze[1])
        if state in {State.WALKING, State.RUNNING}:
            running = state is State.RUNNING
            stride = sin(t * (15 if running else 10))
            target.stride = stride * (13 if running else 9)
            target.lift = abs(stride) * (6 if running else 3)
            target.arm = -stride * 5
            target.lean = facing * (9 if running else 5)
        elif state in {State.SITTING, State.SLEEPING}:
            target.stretch -= .12
            target.lean = -6 if state is State.SLEEPING else 0
        elif state is State.PLAYING:
            jump = sin(pi * min(1, t / .72)) if t < .72 else sin(pi * min(1, (t - .72) / .65))
            target.lift = 25 * jump
            target.stretch += .16 * jump - .11 * (1 - jump) ** 4
            target.arm = 7 * jump
        elif state is State.HAPPY:
            target.arm = sin(t * 15) * max(0, 7 - 3 * t)
        elif state is State.DRAGGED:
            target.stretch += .14
            target.lean = 5 * sin(t * 7)
            target.arm = 5 * sin(t * 10)
        elif state is State.FALLING:
            target.stretch += .15
            target.arm = 8
            target.prone = .65 * fall_pitch
        elif state is State.LANDING:
            target.stretch -= .27 * max(0, 1 - t / .28)
        elif state is State.FAINTED:
            target.stretch = -.12 * exp(-10 * t)
            target.prone = 1
        elif state is State.CRYING:
            sob = sin(t * 11)
            target.stretch = -.08 + .035 * sob
            target.lean = sob * 3
            target.arm = 2 * sob

        ease = 1 - exp(-18 * dt)
        for field in fields(Pose):
            current = getattr(self.pose, field.name)
            value = getattr(target, field.name)
            setattr(self.pose, field.name, current + (value - current) * ease)

        if now > self.next_blink + .22:
            self.next_blink = now + self.random.uniform(2.7, 6.0)
        blink_phase = (now - self.next_blink) / .22
        blink = sin(pi * blink_phase) if 0 <= blink_phase <= 1 else 0.0
        return self.pose, blink
