import 'dart:math' as math;

/// The original drag release starts a vertical fall from rest.
class Motion {
  double x = 0;
  double y = 0;
  double _releaseY = 0;
  double _fallTime = 0;

  void release() {
    _releaseY = y;
    _fallTime = 0;
  }

  double dropHeight(double floor, double scale) => (floor - _releaseY) / scale;

  bool fall(double seconds, double floor, double scale) {
    _fallTime += seconds;
    const gravity = 1500.0;
    const terminal = 1400.0;
    const maximumTime = terminal / gravity;
    final accelerationTime = math.min(_fallTime, maximumTime);
    final distance =
        .5 * gravity * accelerationTime * accelerationTime +
        terminal * math.max(0, _fallTime - maximumTime);
    y = math.min(floor, _releaseY + distance * scale);
    return y >= floor;
  }

  bool walk(double seconds, double speed, double left, double right) {
    final next = x + seconds * speed;
    x = next.clamp(left, math.max(left, right));
    return next != x;
  }
}
