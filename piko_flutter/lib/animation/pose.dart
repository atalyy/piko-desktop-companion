import 'dart:math' as math;

import '../behavior/behavior.dart';

class Pose {
  double stretch = 0;
  double lift = 0;
  double lean = 0;
  double stride = 0;
  double arm = 0;
  double gazeX = 0;
  double gazeY = 0;
  double prone = 0;

  void approach(Pose target, double ease) {
    stretch += (target.stretch - stretch) * ease;
    lift += (target.lift - lift) * ease;
    lean += (target.lean - lean) * ease;
    stride += (target.stride - stride) * ease;
    arm += (target.arm - arm) * ease;
    gazeX += (target.gazeX - gazeX) * ease;
    gazeY += (target.gazeY - gazeY) * ease;
    prone += (target.prone - prone) * ease;
  }
}

class PoseAnimator {
  final _random = math.Random();
  final pose = Pose();
  double nextBlink = 2;
  double blink = 0;

  void sample(
    Behavior behavior,
    double now,
    double dt,
    double gazeX,
    double gazeY,
    double fallPitch,
  ) {
    final state = behavior.state;
    final t = math.max(0, now - behavior.started);
    final breath = math.sin(now * (state == State.sleeping ? 1.9 : 2.6));
    final target = Pose()
      ..stretch = breath * .022
      ..gazeX = gazeX
      ..gazeY = gazeY;
    switch (state) {
      case State.walking || State.running:
        final running = state == State.running;
        final stride = math.sin(t * (running ? 15 : 10));
        target.stride = stride * (running ? 13 : 9);
        target.lift = stride.abs() * (running ? 6 : 3);
        target.arm = -stride * 5;
        target.lean = behavior.direction * (running ? 9.0 : 5.0);
      case State.sitting || State.sleeping:
        target.stretch -= .12;
        target.lean = state == State.sleeping ? -6 : 0;
      case State.playing:
        final jump = math.sin(
          math.pi * math.min(1, t < .72 ? t / .72 : (t - .72) / .65),
        );
        target.lift = 25 * jump;
        target.stretch += .16 * jump - .11 * math.pow(1 - jump, 4);
        target.arm = 7 * jump;
      case State.happy:
        target.arm = math.sin(t * 15) * math.max(0, 7 - 3 * t);
      case State.dragged:
        target.stretch += .14;
        target.lean = 5 * math.sin(t * 7);
        target.arm = 5 * math.sin(t * 10);
      case State.falling:
        target.stretch += .15;
        target.arm = 8;
        target.prone = .65 * fallPitch;
      case State.landing:
        target.stretch -= .27 * math.max(0, 1 - t / .28);
      case State.fainted:
        target.stretch = -.12 * math.exp(-10 * t);
        target.prone = 1;
      case State.crying:
        final sob = math.sin(t * 11);
        target.stretch = -.08 + .035 * sob;
        target.lean = sob * 3;
        target.arm = 2 * sob;
      default:
        break;
    }
    pose.approach(target, 1 - math.exp(-18 * dt));
    if (now > nextBlink + .22)
      nextBlink = now + 2.7 + _random.nextDouble() * 3.3;
    final phase = (now - nextBlink) / .22;
    blink = phase >= 0 && phase <= 1 ? math.sin(math.pi * phase) : 0;
  }
}
