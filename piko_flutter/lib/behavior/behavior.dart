import 'dart:math' as math;

import '../core/pet.dart';

enum State {
  idle,
  walking,
  running,
  sitting,
  sleeping,
  eating,
  playing,
  curious,
  happy,
  sad,
  dragged,
  falling,
  landing,
  fainted,
  crying,
  yawning,
}

const highFallHeight = 180.0;

class Behavior {
  Behavior(this.pet, double now, {math.Random? random})
    : random = random ?? math.Random(),
      started = now,
      nextMove = now + 8,
      nextCuriosity = now;

  final Pet pet;
  final math.Random random;
  State state = State.idle;
  double started;
  double deadline = double.infinity;
  double nextMove;
  int direction = 1;
  bool sleepRequested = false;
  bool cursorNear = false;
  double nextCuriosity;
  int fallStreak = 0;
  double lastFall = double.negativeInfinity;

  double get speed => switch (state) {
    State.walking => 47,
    State.running => 105,
    _ => 0,
  };

  void enter(State value, double now, [double duration = double.infinity]) {
    state = value;
    started = now;
    deadline = now + duration;
  }

  void rest(double now) {
    enter(State.idle, now);
    nextMove =
        now +
        (10 + 14 * random.nextDouble()) *
            50 /
            math.max(1, pet.settings.movement);
  }

  void land(double now, double height) {
    if (height > 0) {
      if (now - lastFall > 15) fallStreak = 0;
      fallStreak++;
      lastFall = now;
    }
    if (height >= highFallHeight) {
      enter(State.fainted, now, 3);
    } else if (fallStreak >= 3) {
      enter(State.crying, now);
    } else {
      enter(State.landing, now, .32);
    }
  }

  bool interact(Care action, double now) {
    if ({State.dragged, State.falling, State.fainted}.contains(state))
      return false;
    if (state == State.crying) {
      if (action != Care.love) return false;
      pet.care(action);
      fallStreak = 0;
      if (pet.settings.quiet || pet.settings.movement == 0) {
        rest(now);
      } else {
        enter(State.walking, now, 2);
      }
      return true;
    }
    pet.care(action);
    sleepRequested = action == Care.sleep;
    final (next, duration) = switch (action) {
      Care.feed => (State.eating, 2.6),
      Care.love || Care.clean => (State.happy, 1.65),
      Care.play => (State.playing, 1.5),
      Care.sleep => (State.yawning, 1.35),
    };
    enter(next, now, duration);
    return true;
  }

  void tick(double now, {required bool near}) {
    final settings = pet.settings;
    final approached = near && !cursorNear;
    cursorNear = near;
    final expired = now >= deadline;
    if (state == State.dragged || state == State.falling) return;
    if (state == State.sleeping &&
        (expired || pet.needs[Need.energy]! >= 100)) {
      rest(now);
    } else if (state == State.yawning && expired) {
      enter(State.sleeping, now, sleepRequested ? 180 : 65);
      sleepRequested = false;
    } else if (state == State.fainted && expired && fallStreak >= 3) {
      enter(State.crying, now);
    } else if (state != State.idle && expired) {
      rest(now);
    } else if (settings.quiet &&
        {State.walking, State.running, State.curious}.contains(state)) {
      rest(now);
    } else if (state == State.idle) {
      if (pet.needs[Need.energy]! < 30) {
        enter(State.yawning, now, 1.35);
      } else if (approached && !settings.quiet && now >= nextCuriosity) {
        nextCuriosity = now + 12;
        enter(State.curious, now, 2.4);
      } else if (now >= nextMove) {
        _chooseActivity(now);
      }
    }
  }

  void _chooseActivity(double now) {
    final low = [
      Need.happiness,
      Need.satiety,
      Need.health,
    ].any((need) => pet.needs[need]! < 28);
    if (low) {
      enter(State.sad, now, 5);
    } else if (pet.settings.quiet ||
        pet.settings.movement == 0 ||
        random.nextDouble() < .34) {
      enter(State.sitting, now, 6 + random.nextDouble() * 9);
    } else {
      final running = pet.needs[Need.energy]! > 65 && random.nextDouble() < .17;
      direction = random.nextBool() ? 1 : -1;
      enter(
        running ? State.running : State.walking,
        now,
        2 + random.nextDouble() * 2,
      );
    }
  }
}
