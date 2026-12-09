from random import Random

from core.pet import Pet
from core.state_machine import State, StateMachine

HIGH_FALL_HEIGHT = 180
FAINT_DURATION = 3.0
FALL_STREAK_WINDOW = 15.0
FALLS_BEFORE_CRYING = 3


class Behavior:
    def __init__(self, pet: Pet, now: float, random: Random | None = None):
        self.pet = pet
        self.random = random if random is not None else Random()
        self.fsm = StateMachine(started=now)
        self.next_move = now + 8
        self.direction = 1
        self.sleep_requested = False
        self.cursor_near = False
        self.next_curiosity = now
        self.fall_streak = 0
        self.last_fall = float("-inf")

    @property
    def speed(self) -> float:
        return {State.WALKING: 47, State.RUNNING: 105}.get(self.fsm.state, 0)

    def rest(self, now: float) -> None:
        self.fsm.enter(State.IDLE, now)
        movement = max(1, self.pet.settings.movement)
        self.next_move = now + self.random.uniform(10, 24) * 50 / movement

    def land(self, now: float, drop_height: float) -> None:
        if drop_height > 0:
            if now - self.last_fall > FALL_STREAK_WINDOW:
                self.fall_streak = 0
            self.fall_streak += 1
            self.last_fall = now
        if drop_height >= HIGH_FALL_HEIGHT:
            self.fsm.enter(State.FAINTED, now, FAINT_DURATION)
        elif self.fall_streak >= FALLS_BEFORE_CRYING:
            self.fsm.enter(State.CRYING, now)
        else:
            self.fsm.enter(State.LANDING, now, .32)

    def interact(self, action: str, now: float) -> bool:
        if self.fsm.state in {State.DRAGGED, State.FALLING, State.FAINTED}:
            return False
        if self.fsm.state is State.CRYING:
            if action != "love":
                return False
            self.pet.care(action)
            self.fall_streak = 0
            if self.pet.settings.quiet or not self.pet.settings.movement:
                self.rest(now)
            else:
                self.fsm.enter(State.WALKING, now, 2)
            return True
        self.pet.care(action)
        self.sleep_requested = action == "sleep"
        state, duration = {
            "feed": (State.EATING, 2.6),
            "love": (State.HAPPY, 1.65),
            "play": (State.PLAYING, 1.5),
            "clean": (State.HAPPY, 1.65),
            "sleep": (State.YAWNING, 1.35),
        }[action]
        self.fsm.enter(state, now, duration)
        return True

    def tick(self, now: float, *, cursor_near: bool) -> None:
        settings = self.pet.settings
        needs = self.pet.needs
        state = self.fsm.state
        approached = cursor_near and not self.cursor_near
        self.cursor_near = cursor_near
        if state in {State.DRAGGED, State.FALLING}:
            return
        if state is State.SLEEPING and (self.fsm.expired(now) or needs.energy >= 100):
            self.rest(now)
        elif state is State.YAWNING and self.fsm.expired(now):
            duration = 180 if self.sleep_requested else 65
            self.sleep_requested = False
            self.fsm.enter(State.SLEEPING, now, duration)
        elif state is State.FAINTED and self.fsm.expired(now) and self.fall_streak >= FALLS_BEFORE_CRYING:
            self.fsm.enter(State.CRYING, now)
        elif state is not State.IDLE and self.fsm.expired(now):
            self.rest(now)
        elif state in {State.WALKING, State.RUNNING, State.CURIOUS} and settings.quiet:
            self.rest(now)
        elif state is State.IDLE:
            if needs.energy < 30:
                self.fsm.enter(State.YAWNING, now, 1.35)
            elif approached and not settings.quiet and now >= self.next_curiosity:
                self.next_curiosity = now + 12
                self.fsm.enter(State.CURIOUS, now, 2.4)
            elif now >= self.next_move:
                self._choose_activity(now)

    def _choose_activity(self, now: float) -> None:
        needs = self.pet.needs
        if min(needs.happiness, needs.satiety, needs.health) < 28:
            self.fsm.enter(State.SAD, now, 5)
        elif self.pet.settings.quiet or self.pet.settings.movement == 0 or self.random.random() < .34:
            self.fsm.enter(State.SITTING, now, self.random.uniform(6, 15))
        else:
            running = needs.energy > 65 and self.random.random() < .17
            self.direction = self.random.choice((-1, 1))
            state = State.RUNNING if running else State.WALKING
            self.fsm.enter(state, now, self.random.uniform(2, 4))
