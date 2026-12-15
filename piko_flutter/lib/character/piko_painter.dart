import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/rendering.dart' show CustomPainter;

import '../animation/pose.dart';
import '../behavior/behavior.dart';

const characterWidth = 134.0;
const characterHeight = 127.0;
const headroom = 34.0;
const _ink = ui.Color(0xff642811);
const _mouthInk = ui.Color(0xff823429);
const _white = ui.Color(0xfffffbdc);

ui.Path _path(double x, double y) => ui.Path()..moveTo(x, y);
ui.Paint _color(int argb) => ui.Paint()..color = ui.Color(argb);

ui.Paint _radial(
  double x,
  double y,
  double radius,
  List<int> colors,
  List<double> stops,
) => ui.Paint()
  ..shader = ui.Gradient.radial(
    ui.Offset(x, y),
    radius,
    colors.map(ui.Color.new).toList(),
    stops,
  );

ui.Paint _linear(
  double top,
  double bottom,
  List<int> colors,
  List<double> stops,
) => ui.Paint()
  ..shader = ui.Gradient.linear(
    ui.Offset(0, top),
    ui.Offset(0, bottom),
    colors.map(ui.Color.new).toList(),
    stops,
  );

void _ellipse(
  ui.Canvas canvas,
  ui.Paint paint,
  double x,
  double y,
  double w,
  double h,
) => canvas.drawOval(ui.Rect.fromLTWH(x, y, w, h), paint);

void _stroke(ui.Canvas canvas, ui.Path path, ui.Color color, double width) {
  canvas.drawPath(
    path,
    ui.Paint()
      ..color = color
      ..style = ui.PaintingStyle.stroke
      ..strokeWidth = width
      ..strokeJoin = ui.StrokeJoin.round
      ..strokeCap = ui.StrokeCap.round,
  );
}

void _fill(
  ui.Canvas canvas,
  ui.Path path,
  ui.Paint paint, [
  ui.Color? outline,
  double width = 1.5,
]) {
  canvas.drawPath(path, paint);
  if (outline != null) _stroke(canvas, path, outline, width);
}

ui.Picture _picture(void Function(ui.Canvas) draw) {
  final recorder = ui.PictureRecorder();
  draw(ui.Canvas(recorder));
  return recorder.endRecording();
}

/// Cached vector layers from the legacy QPainter paths.
class CharacterLayers {
  final body = _picture(_body);
  final arm = _picture(_arm);
  final foot = _picture(_foot);
  final shadow = _picture(_shadow);

  void dispose() {
    body.dispose();
    arm.dispose();
    foot.dispose();
    shadow.dispose();
  }

  static void _body(ui.Canvas c) {
    final outline = _path(53, 3)
      ..cubicTo(80, 2, 101, 21, 101, 48)
      ..cubicTo(102, 74, 83, 94, 53, 95)
      ..cubicTo(22, 96, 4, 79, 5, 52)
      ..cubicTo(6, 24, 23, 4, 53, 3)
      ..close();
    _fill(
      c,
      outline,
      _radial(
        45,
        27,
        84,
        [0xfffff0a0, 0xffffe88a, 0xffffdb69, 0xfff9bf43],
        [0, .62, .84, 1],
      ),
    );
    c.save();
    c.clipPath(outline);
    final rim = _path(3, 59)
      ..cubicTo(17, 77, 34, 83, 52, 84)
      ..cubicTo(76, 84, 94, 70, 104, 54)
      ..lineTo(104, 100)
      ..lineTo(0, 100)
      ..close();
    _fill(c, rim, _linear(60, 96, [0x00ffca57, 0xfff9bd47], [0, 1]));
    c.translate(35, 13);
    c.rotate(-22 * math.pi / 180);
    _ellipse(c, _color(0xe5fffce0), -9, -2.8, 18, 5.6);
    _ellipse(c, _color(0xd1fffce0), -14.4, -1.3, 3.5, 2.5);
    c.restore();
    _stroke(c, outline, _ink, 1.55);
  }

  static void _arm(ui.Canvas c) {
    final shape = _path(20.8, 11)
      ..cubicTo(18, 4, 12, 1, 7.1, 2)
      ..cubicTo(1, 3.3, -.4, 10.3, 3.2, 16.1)
      ..cubicTo(6.2, 21.1, 12.2, 22.2, 17.1, 21.4)
      ..cubicTo(21.5, 20.3, 22.2, 16.2, 20.8, 11);
    _fill(
      c,
      shape,
      _radial(12, 9, 16, [0xfffff0a3, 0xffffe487, 0xfff6b63b], [0, .57, 1]),
    );
    final edge = _path(20.6, 10.8)
      ..cubicTo(17.6, 4, 12, 1, 7.1, 2)
      ..cubicTo(1, 3.3, -.4, 10.3, 3.2, 16.1)
      ..cubicTo(6.2, 21.1, 12.6, 22.2, 17.5, 21.3);
    _stroke(c, edge, _ink, 1.5);
  }

  static void _foot(ui.Canvas c) {
    final shape = _path(7, 2)
      ..cubicTo(11, .1, 21, 1, 23, 4.8)
      ..cubicTo(23.5, 8.6, 20, 15.5, 16.4, 17.3)
      ..cubicTo(12.6, 19.7, 2.7, 19.5, 1.8, 14.7)
      ..cubicTo(.8, 11.2, 3.5, 4, 7, 2)
      ..close();
    _fill(
      c,
      shape,
      _radial(10, 13, 14, [0xfffff0a1, 0xffffdb6c, 0xffe99c29], [0, .52, 1]),
      _ink,
    );
  }

  static void _shadow(ui.Canvas c) {
    c.translate(47, 6.5);
    c.scale(1, .137);
    _ellipse(
      c,
      _radial(0, 0, 47, [0x75963532, 0x40b75d51, 0x00d57765], [0, .52, 1]),
      -47,
      -47,
      94,
      94,
    );
  }
}

class PikoPainter extends CustomPainter {
  const PikoPainter(
    this.layers,
    this.pose,
    this.state,
    this.blink,
    this.t,
    this.outfit,
  );

  final CharacterLayers layers;
  final Pose pose;
  final State state;
  final double blink;
  final double t;
  final String outfit;

  // A second pass omits decorations with no pointer interaction.
  void paintCharacter(ui.Canvas c, {bool decorations = true}) {
    c.save();
    if (decorations) {
      c.save();
      c.translate(20, 107);
      final alpha = math.max(.2, 1 - pose.lift * .027);
      if (alpha < 1)
        c.saveLayer(null, ui.Paint()..color = _white.withValues(alpha: alpha));
      c.drawPicture(layers.shadow);
      if (alpha < 1) c.restore();
      c.restore();
      if (state == State.fainted) _stars(c);
    }
    c.translate(0, -pose.lift);
    c.translate(67, 113);
    c.scale(1 + .05 * pose.prone, 1 - .49 * pose.prone);
    c.translate(-67, -113);
    final resting = state == State.sitting || state == State.sleeping;
    if (!resting) {
      for (final side in [-1, 1]) {
        final step = side * pose.stride;
        _limb(
          c,
          layers.foot,
          66 + side * (19 + 12 * pose.prone) + step * .52,
          94 - math.max(0, step) * .52 - 86 * pose.prone,
          23,
          20,
          25,
          20,
          step + side * (3 + 17 * pose.prone),
          side > 0,
        );
      }
    }
    c.translate(67, 103);
    c.rotate(pose.lean * (1 - pose.prone) * math.pi / 180);
    c.scale(1 - .47 * pose.stretch, 1 + pose.stretch);
    c.translate(-67, -103);
    c.save();
    c.translate(15, 7);
    c.drawPicture(layers.body);
    c.restore();
    for (final side in [-1, 1]) {
      final lift = pose.arm + side * pose.stride * .75;
      _limb(
        c,
        layers.arm,
        66 + side * (43 - 4 * pose.prone),
        58.3 + side * 1.5 - lift * .56 + 17 * pose.prone,
        21,
        24,
        23,
        24,
        -side * (5 + lift * 4 + 22 * pose.prone),
        side > 0,
      );
    }
    if (outfit == 'leaf') {
      final leaf = _path(67, 14)
        ..cubicTo(62, 3, 74, 1, 85, 3)
        ..cubicTo(82, 11, 75, 16, 67, 14);
      _fill(c, leaf, _color(0xff73c97a), const ui.Color(0xff368958));
    }
    final alpha = (1.65 - 2.2 * pose.prone).clamp(0.0, 1.0).toDouble();
    if (alpha > 0 && decorations) {
      if (alpha < 1)
        c.saveLayer(null, ui.Paint()..color = _white.withValues(alpha: alpha));
      c.translate(0, 64 + 30 * pose.prone);
      c.scale(1, 1 - .9 * pose.prone);
      c.translate(0, -64);
      _face(c);
      if (alpha < 1) c.restore();
    }
    c.restore();
    if (resting) {
      for (final side in [-1, 1]) {
        _limb(
          c,
          layers.foot,
          66 + side * 24.0,
          95,
          22,
          19,
          25,
          20,
          side * 14.0,
          side > 0,
        );
      }
    }
  }

  @override
  void paint(ui.Canvas canvas, ui.Size size) {
    canvas.save();
    canvas.scale(size.width / characterWidth, size.height / characterHeight);
    paintCharacter(canvas);
    canvas.restore();
  }

  @override
  bool shouldRepaint(PikoPainter oldDelegate) => true;

  void _limb(
    ui.Canvas c,
    ui.Picture picture,
    double x,
    double y,
    double width,
    double height,
    double sourceWidth,
    double sourceHeight,
    double angle,
    bool mirror,
  ) {
    c.save();
    c.translate(x, y);
    c.rotate(angle * math.pi / 180);
    if (mirror) c.scale(-1, 1);
    c.translate(-width / 2, 0);
    c.scale(width / sourceWidth, height / sourceHeight);
    c.drawPicture(picture);
    c.restore();
  }

  void _stars(ui.Canvas c) {
    for (final phase in [t * 3.2, t * 3.2 + math.pi]) {
      final x = 67 + 27 * math.cos(phase);
      final y = 13 + 39 * pose.prone + 5 * math.sin(phase);
      final radius = 5 + math.sin(phase);
      final star = _path(x, y - radius)
        ..quadraticBezierTo(x + 1.4, y - 1.4, x + radius, y)
        ..quadraticBezierTo(x + 1.4, y + 1.4, x, y + radius)
        ..quadraticBezierTo(x - 1.4, y + 1.4, x - radius, y)
        ..quadraticBezierTo(x - 1.4, y - 1.4, x, y - radius);
      _fill(c, star, _color(0xffffe17b), const ui.Color(0xffcc771c), 1.1);
    }
  }

  void _face(ui.Canvas c) {
    if (state == State.fainted) {
      for (final (x, y) in [(46, 44), (86, 42)]) {
        final cross = _path(x - 4.5, y - 4.5)
          ..lineTo(x + 4.5, y + 4.5)
          ..moveTo(x - 4.5, y + 4.5)
          ..lineTo(x + 4.5, y - 4.5);
        _stroke(c, cross, _ink, 2.3);
      }
      _paintMouth(
        c,
        ui.Path()..addOval(const ui.Rect.fromLTWH(59, 64, 16, 8)),
        64,
        72,
      );
      return;
    }
    if (state == State.crying) {
      _cry(c);
      return;
    }
    final sad = state == State.sad;
    final relaxed = state == State.sleeping || state == State.yawning || sad;
    final startled = const {
      State.curious,
      State.dragged,
      State.falling,
    }.contains(state);
    for (final side in [-1, 1]) {
      var x = 67.0 + side * 25;
      var y = 34.5 - side * 3;
      if (state == State.playing && side > 0) {
        final wink = _path(x + 12, y - 6)
          ..quadraticBezierTo(x + 3, y - 1, x - 6, y + 5)
          ..quadraticBezierTo(x + 4, y + 2, x + 12, y + 4);
        _stroke(c, wink, _ink, 2.1);
      } else if (startled && blink < .8) {
        x -= side * 5;
        y += 3.5;
        final h = 17 * (1 - blink * .76);
        _ellipse(c, ui.Paint()..color = _ink, x - 4.65, y - h / 2, 9.3, h);
        _ellipse(
          c,
          ui.Paint()..color = _white,
          x - 2.4 + pose.gazeX * .33,
          y - h * .31 + pose.gazeY * .24,
          4.8,
          h * .62,
        );
      } else if (relaxed || blink >= .72) {
        final arch = relaxed ? 7 : 2;
        _stroke(
          c,
          _path(x - 12, y)..cubicTo(
            x - 4,
            y + arch,
            x + 5,
            y + arch,
            x + 12,
            y + (relaxed ? 0 : -1),
          ),
          _ink,
          1.9,
        );
      } else {
        final arch = 7.6 - blink * 6;
        y += pose.gazeY * .22;
        x += pose.gazeX * .27;
        final corner = y + (side < 0 ? 5 : 2);
        final eye = _path(x - 14, corner)
          ..cubicTo(
            x - 7,
            y - arch,
            x + 8,
            y - arch,
            x + 14,
            y - (side < 0 ? 2 : -3),
          )
          ..cubicTo(
            x + 5,
            y - arch + 2.5,
            x - 5,
            y - arch + 4.4,
            x - 14,
            corner,
          );
        _fill(c, eye, ui.Paint()..color = _ink);
      }
    }
    if (sad) {
      _stroke(
        c,
        _path(57, 72)..quadraticBezierTo(66, 62, 76, 72),
        _mouthInk,
        2.1,
      );
    } else if (startled || relaxed || state == State.eating) {
      _roundMouth(c, startled);
    } else {
      final happy = state == State.happy;
      final drop = happy ? 1.6 + 1.1 * math.sin(9 * t) : .55 * math.sin(3 * t);
      final mouth = _path(40, 49)
        ..cubicTo(55, 41, 85, 37, 98, 41)
        ..cubicTo(98, 55, 91, 72 + drop, 77, 74 + drop)
        ..cubicTo(59, 77 + drop, 45, 71, 40, 49)
        ..close();
      _paintMouth(c, mouth, 42, 77);
      _tongue(c, 73 + pose.gazeX * .17, 62 + drop, 33, 28 + (happy ? 1.5 : 0));
    }
  }

  void _cry(ui.Canvas c) {
    for (final side in [-1, 1]) {
      final x = 67.0 + side * 22;
      final eye = _path(x - 10, 45 - side * 2.0)
        ..quadraticBezierTo(x, 39, x + 10, 45 + side * 2.0);
      _stroke(c, eye, _ink, 2.4);
      final phase = (t * 1.8 + (side < 0 ? 0 : .45)) % 1;
      final tx = x + side * (7 + 6 * phase);
      final ty = 48 + 31 * phase;
      final tear = _path(tx, ty)
        ..cubicTo(tx + 2, ty + 4, tx + 5, ty + 6, tx + 5, ty + 9)
        ..cubicTo(tx + 5, ty + 15, tx - 5, ty + 15, tx - 5, ty + 9)
        ..cubicTo(tx - 5, ty + 6, tx - 2, ty + 4, tx, ty);
      final alpha = math.min(1.0, math.min(phase * 8, (1 - phase) * 5));
      c.saveLayer(null, ui.Paint()..color = _white.withValues(alpha: alpha));
      _fill(c, tear, _color(0xff93e5fc), const ui.Color(0xff478cbe), 1.2);
      _ellipse(c, _color(0xffe9fbff), tx - 2.6, ty + 7, 2, 3.2);
      c.restore();
    }
    final height = 12 + 7 * math.sin(t * 8).abs();
    _paintMouth(
      c,
      ui.Path()..addOval(ui.Rect.fromLTWH(56, 61, 22, height)),
      61,
      61 + height,
    );
  }

  void _roundMouth(ui.Canvas c, bool startled) {
    final center = 68 + pose.gazeX * .55;
    final chew = math.sin(t * 9).abs();
    final openness = math.sin(math.pi * math.min(1, t / 1.35));
    final (w, h) = switch (state) {
      State.eating => (15 + 5 * (1 - chew), 3.8 + 11 * chew),
      State.yawning => (9 + 5 * openness, 6 + 13 * openness),
      State.sleeping => (14.0, 6 + math.sin(t * 2)),
      _ => (12.0, 19.0),
    };
    final y = startled ? 62.0 : 65.0;
    final mouth = ui.Path()..addOval(ui.Rect.fromLTWH(center - w / 2, y, w, h));
    _paintMouth(c, mouth, y, y + h);
    c.save();
    c.clipPath(mouth);
    _tongue(c, center, y + h * .42, w * .78, h * .79);
    c.restore();
  }

  void _paintMouth(ui.Canvas c, ui.Path path, double top, double bottom) {
    _fill(
      c,
      path,
      _linear(top, bottom, [0xffa63845, 0xffe8777b, 0xfff99594], [0, .52, 1]),
      _mouthInk,
      1.55,
    );
  }

  void _tongue(ui.Canvas c, double x, double y, double width, double height) {
    c.save();
    c.translate(x, y);
    c.scale(width / 33, height / 28);
    final tongue = _path(-16, 7)
      ..cubicTo(-14, 0, -6, -2, -1, .2)
      ..cubicTo(6, -5, 14, -1.5, 16, 4)
      ..cubicTo(20, 14, 13, 26, 5, 27)
      ..cubicTo(-4, 30, -13, 25, -14.5, 15)
      ..cubicTo(-15, 11, -15, 9, -16, 7)
      ..close();
    _fill(
      c,
      tongue,
      _linear(
        0,
        29,
        [0xffffaaa7, 0xffff9496, 0xffff9294, 0xffed6673],
        [0, .35, .78, 1],
      ),
      _mouthInk,
      1.35,
    );
    _stroke(
      c,
      _path(-1, .7)..cubicTo(3, 4.2, 3.9, 10.2, 4.1, 15.5),
      const ui.Color(0xffe46974),
      1.05,
    );
    _stroke(
      c,
      _path(-13.9, 6.2)..quadraticBezierTo(-9, -.35, -2.7, 1.8),
      const ui.Color(0xffffbfba),
      .95,
    );
    c.restore();
  }
}
