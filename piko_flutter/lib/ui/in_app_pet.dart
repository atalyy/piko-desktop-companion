import 'dart:math' as math;

import 'package:flutter/widgets.dart' as widgets show State;
import 'package:material_ui/material_ui.dart' hide State;

import '../animation/pose.dart';
import '../behavior/behavior.dart';
import '../character/piko_painter.dart';
import '../core/pet.dart';
import 'desktop_controls.dart';

/// In-app rendering entry point for platforms without a desktop overlay.
class InAppPet extends StatefulWidget {
  const InAppPet(this.pet, this.words, {super.key});
  final Pet pet;
  final Map<String, String> words;

  @override
  widgets.State<InAppPet> createState() => _InAppPetState();
}

class _InAppPetState extends widgets.State<InAppPet>
    with SingleTickerProviderStateMixin {
  final _clock = Stopwatch()..start();
  final _layers = CharacterLayers();
  final _animator = PoseAnimator();
  late final _behavior = Behavior(widget.pet, 0);
  late final _controller = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 1),
  )..repeat();
  var _last = 0.0;

  double get _now => _clock.elapsedMicroseconds / 1e6;

  @override
  void dispose() {
    _controller.dispose();
    _layers.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: pikoTheme(),
    home: Scaffold(
      appBar: AppBar(title: Text(widget.pet.name)),
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            RepaintBoundary(
              child: SizedBox(
                width: characterWidth * 1.5,
                height: characterHeight * 1.5,
                child: CustomPaint(
                  painter: _InAppPainter(_controller, _sample),
                ),
              ),
            ),
            Wrap(
              alignment: WrapAlignment.center,
              spacing: 8,
              children: [
                for (final care in Care.values)
                  OutlinedButton(
                    onPressed: () => _behavior.interact(care, _now),
                    child: Text(widget.words[care.name] ?? care.name),
                  ),
              ],
            ),
          ],
        ),
      ),
    ),
  );

  PikoPainter _sample() {
    final time = _now;
    final elapsed = math.min(.25, time - _last);
    widget.pet.advance(
      time - _last,
      sleeping: _behavior.state == State.sleeping,
    );
    _last = time;
    _behavior.tick(time, near: false);
    _animator.sample(_behavior, time, elapsed, 0, 0, 0);
    return PikoPainter(
      _layers,
      _animator.pose,
      _behavior.state,
      _animator.blink,
      time - _behavior.started,
      widget.pet.outfit,
    );
  }
}

class _InAppPainter extends CustomPainter {
  _InAppPainter(Listenable clock, this.sample) : super(repaint: clock);
  final PikoPainter Function() sample;

  @override
  void paint(Canvas canvas, Size size) => sample().paint(canvas, size);

  @override
  bool shouldRepaint(_InAppPainter oldDelegate) => true;
}
