import 'dart:async';
import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/foundation.dart';
import 'package:flutter/painting.dart';
import 'package:flutter/services.dart';

import '../animation/pose.dart';
import '../behavior/behavior.dart';
import '../character/piko_painter.dart';
import '../core/pet.dart';
import '../persistence/save_store.dart';
import '../physics/motion.dart';
import '../platform/windows/chirp.dart';
import '../platform/windows/desktop.dart';

class DesktopCompanion {
  DesktopCompanion(this.desktop, this.store, this.pet, this.words)
    : behavior = Behavior(pet, 0);

  final WindowsDesktop desktop;
  final SaveStore store;
  final Pet pet;
  final Map<String, String> words;
  final Behavior behavior;
  final control = ValueNotifier<String?>(null);
  final status = ValueNotifier<int>(0);
  final error = ValueNotifier<String?>(null);
  final _clock = Stopwatch()..start();
  final _animator = PoseAnimator();
  final _layers = CharacterLayers();
  final _motion = Motion();
  final _spoken = <String, double>{};
  late List<Monitor> _screens;
  late Monitor _monitor;
  Offset _cursor = Offset.zero;
  Offset? _press;
  Offset _grab = Offset.zero;
  double _lastFrame = 0;
  double _lastNeeds = wallTime();
  double _nextSpeech = 70;
  double _fallPitch = 0;
  double _lastChirp = -1;
  bool _fullscreen = false;
  bool _hidden = false;
  bool _closing = false;
  bool _doubleClick = false;
  bool _busy = false;
  Completer<void>? _pendingFrame;
  Timer? _frame;
  Timer? _house;
  Timer? _autosave;
  Timer? _flush;
  Timer? _click;
  Timer? _greet;
  Timer? _bubbleTimer;
  String? _bubble;
  ui.Image? _bubbleImage;
  (String, double)? _bubbleKey;

  String tr(String key) => words[key] ?? key;
  double get now => _clock.elapsedMicroseconds / 1e6;
  bool get _visible => !_hidden && !_fullscreen && !_closing;
  double get _scale => pet.settings.scale * _monitor.ratio;
  Size get _size => Size(
    (characterWidth * _scale).ceilToDouble(),
    ((characterHeight + headroom) * _scale).ceilToDouble(),
  );
  Offset get _position => Offset(_motion.x, _motion.y);
  double get _floor => _monitor.work.bottom - _size.height;

  Future<void> start({required bool applyStartup}) async {
    final data = await desktop.sample();
    _setScreens(data);
    _monitor = _screens.firstWhere(
      (screen) => screen.primary,
      orElse: () => _screens.first,
    );
    final saved = pet.position;
    if (saved != null) {
      final point = Offset(saved.x.toDouble(), saved.y.toDouble());
      _monitor = _nearest(point, logical: true);
      _snap(_monitor.toPhysical(point));
    } else {
      _snap(
        Offset(_monitor.work.right - _size.width - 75 * _monitor.ratio, _floor),
      );
    }
    desktop.handle(_event);
    if (applyStartup && pet.settings.startup) {
      try {
        await desktop.startup(true);
      } on PlatformException {
        error.value = tr('startup_error');
      }
    }
    await _refresh();
    _house = Timer.periodic(
      const Duration(seconds: 1),
      (_) => unawaited(_housekeeping()),
    );
    _autosave = Timer.periodic(const Duration(minutes: 1), (_) => _save());
    _greet = Timer(const Duration(milliseconds: 1600), () {
      final hour = DateTime.now().hour;
      _speak(hour >= 5 && hour < 11 ? 'morning' : 'greeting');
    });
  }

  Offset _point(Map data) =>
      Offset((data['x'] as int).toDouble(), (data['y'] as int).toDouble());

  void _setScreens(Map data) {
    final values = (data['screens'] as List).cast<Map<Object?, Object?>>();
    if (values.isNotEmpty) _screens = values.map(Monitor.new).toList();
    _cursor = _point(data);
  }

  Monitor _nearest(Offset point, {bool logical = false}) {
    double distance(Monitor screen) {
      final rect = logical ? screen.logicalBounds : screen.bounds;
      final nearest = Offset(
        point.dx.clamp(rect.left, rect.right).toDouble(),
        point.dy.clamp(rect.top, rect.bottom).toDouble(),
      );
      return (point - nearest).distanceSquared;
    }

    return _screens.reduce((a, b) => distance(a) <= distance(b) ? a : b);
  }

  void _snap(Offset point, {bool airborne = false}) {
    final work = _monitor.work;
    _motion.x = point.dx
        .clamp(work.left, math.max(work.left, work.right - _size.width))
        .toDouble();
    _motion.y = airborne
        ? point.dy.clamp(work.top, math.max(work.top, _floor)).toDouble()
        : math.max(work.top, _floor);
  }

  Future<void> _refresh() async {
    _frame?.cancel();
    if (!_visible) {
      _stopBubble();
      if (behavior.state == State.falling || behavior.state == State.dragged) {
        _press = null;
        behavior.rest(now);
        _snap(_position);
      }
    }
    await desktop.configure(
      visible: _visible,
      manual: _hidden,
      topmost: pet.settings.topmost,
    );
    if (_visible) {
      _lastFrame = now;
      _schedule(0);
    }
  }

  void _schedule(int milliseconds) {
    if (!_visible || _busy) return;
    _frame?.cancel();
    _frame = Timer(Duration(milliseconds: milliseconds), _tick);
  }

  Future<void> _tick() async {
    if (!_visible || _busy) return;
    _busy = true;
    final pending = _pendingFrame = Completer<void>();
    var interval = 200;
    try {
      final time = now;
      final elapsed = (time - _lastFrame).clamp(0.0, .25).toDouble();
      _lastFrame = time;
      final delta =
          _cursor -
          (_position + Offset(_size.width / 2, _size.height / 2 + 4 * _scale));
      final nearby = delta.distance < 145 * _scale;
      behavior.tick(time, near: nearby && control.value == null);
      final state = behavior.state;
      final speed = behavior.speed;
      if (speed != 0) {
        final work = _monitor.work;
        if (_motion.walk(
          elapsed,
          behavior.direction * speed * _scale,
          work.left,
          work.right - _size.width,
        )) {
          behavior.direction *= -1;
        }
        _motion.y = math.max(work.top, _floor);
      } else if (state == State.falling) {
        final floor = math.max(_monitor.work.top, _floor);
        final height = _motion.dropHeight(floor, _scale);
        final landed = _motion.fall(elapsed, floor, _monitor.ratio);
        _fallPitch = height >= highFallHeight
            ? math.max(0, 1 - (floor - _motion.y) / _scale / 110)
            : 0;
        if (landed) behavior.land(time, height);
      }
      final follow = nearby && !pet.settings.quiet;
      _animator.sample(
        behavior,
        time,
        elapsed,
        follow
            ? (delta.dx / _monitor.ratio / 21).clamp(-4.3, 4.3).toDouble()
            : speed != 0
            ? 2.8 * behavior.direction
            : 0,
        follow
            ? (delta.dy / _monitor.ratio / 29).clamp(-3.3, 3.3).toDouble()
            : 0,
        _fallPitch,
      );
      final active = const {
        State.walking,
        State.running,
        State.dragged,
        State.falling,
        State.landing,
        State.fainted,
        State.happy,
        State.playing,
        State.eating,
        State.yawning,
      }.contains(behavior.state);
      final blinkSoon = time - _animator.nextBlink;
      interval = state == State.crying
          ? 50
          : active || (blinkSoon >= -.18 && blinkSoon <= .25)
          ? 25
          : nearby
          ? 84
          : 200;
      if (blinkSoon < -.18) {
        interval = math.min(interval, ((-.18 - blinkSoon) * 1000).ceil());
      }
      final size = _size;
      final position = _position;
      final recorder = ui.PictureRecorder();
      final canvas = Canvas(recorder, Offset.zero & size);
      canvas.translate(0, headroom * _scale);
      PikoPainter(
        _layers,
        _animator.pose,
        behavior.state,
        _animator.blink,
        time - behavior.started,
        pet.outfit,
      ).paint(canvas, Size(characterWidth * _scale, characterHeight * _scale));
      final picture = recorder.endRecording();
      try {
        final image = await picture.toImage(
          size.width.toInt(),
          size.height.toInt(),
        );
        try {
          if (!_visible) return;
          final bytes = (await image.toByteData(
            format: ui.ImageByteFormat.rawRgba,
          ))!;
          if (!_visible) return;
          final pointer = await desktop.present(
            bytes.buffer.asUint8List(bytes.offsetInBytes, bytes.lengthInBytes),
            image.width,
            image.height,
            position,
          );
          _cursor = _point(pointer);
        } finally {
          image.dispose();
        }
      } finally {
        picture.dispose();
      }
      if (_bubble != null && _visible) await _drawBubble();
    } catch (exception, trace) {
      debugPrint('Piko frame: $exception\n$trace');
      interval = 1000;
    } finally {
      _busy = false;
      _pendingFrame = null;
      pending.complete();
      _schedule(interval);
    }
  }

  Future<void> _housekeeping() async {
    if (_closing) return;
    _advanceNeeds();
    try {
      final data = await desktop.sample();
      if (_closing) return;
      _setScreens(data);
      final monitor = _nearest(
        _position + Offset(_size.width / 2, _size.height / 2),
      );
      if (monitor.bounds != _monitor.bounds ||
          monitor.work != _monitor.work ||
          monitor.ratio != _monitor.ratio) {
        final airborne =
            behavior.state == State.dragged || behavior.state == State.falling;
        _monitor = monitor;
        _snap(_position, airborne: airborne);
      }
      final fullscreen =
          pet.settings.hideFullscreen && data['fullscreen'] == true;
      if (fullscreen != _fullscreen) {
        _fullscreen = fullscreen;
        await _refresh();
      }
      if (_visible && now >= _nextSpeech) {
        _speak(
          pet.needs[Need.satiety]! < 40
              ? 'hungry'
              : behavior.state == State.yawning || pet.needs[Need.energy]! < 35
              ? 'tired'
              : behavior.state == State.curious
              ? 'curious_chat'
              : 'idle_chat',
        );
        _nextSpeech = now + 90 + (100 - pet.settings.speech) * 3;
      }
    } catch (exception) {
      debugPrint('Piko desktop: $exception');
    }
  }

  void _advanceNeeds() {
    final wall = wallTime();
    final elapsed = math.max(0.0, wall - _lastNeeds);
    _lastNeeds = wall;
    if (!_visible && now >= behavior.deadline) behavior.tick(now, near: false);
    pet.advance(
      elapsed,
      sleeping: behavior.state == State.sleeping && elapsed < 5,
      offline: elapsed > 60,
    );
    if (control.value == 'status') status.value++;
  }

  void _speak(String key) {
    if (!_visible ||
        pet.settings.quiet ||
        pet.settings.speech == 0 ||
        _bubble != null ||
        const {
          State.dragged,
          State.sleeping,
          State.fainted,
          State.crying,
        }.contains(behavior.state) ||
        now - (_spoken[key] ?? -1000) < 300)
      return;
    _spoken[key] = now;
    _bubble = tr(key);
    _bubbleTimer = Timer(const Duration(milliseconds: 2800), _stopBubble);
    _schedule(0);
  }

  void _stopBubble() {
    _bubbleTimer?.cancel();
    _bubble = null;
    _bubbleKey = null;
    _bubbleImage?.dispose();
    _bubbleImage = null;
    unawaited(desktop.hideBubble());
  }

  Future<void> _drawBubble() async {
    final text = _bubble;
    if (text == null) return;
    final key = (text, _monitor.ratio);
    if (_bubbleKey == key) {
      // An unchanged bubble follows the character only while the character moves.
      if (behavior.speed == 0 && behavior.state != State.falling) return;
    } else {
      final ratio = key.$2;
      final paragraph = TextPainter(
        text: TextSpan(
          text: text,
          style: TextStyle(
            fontSize: 13.33 * ratio,
            fontFamily: 'Segoe UI',
            color: const Color(0xff4d3425),
          ),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      final width = (paragraph.width + 24 * ratio).ceil();
      final height = (paragraph.height + 16 * ratio).ceil();
      final recorder = ui.PictureRecorder();
      final canvas = Canvas(recorder);
      final rect = RRect.fromRectAndRadius(
        Rect.fromLTWH(1, 1, width - 2.0, height - 2.0),
        Radius.circular(10 * ratio),
      );
      canvas.drawRRect(rect, Paint()..color = const Color(0xfffff6df));
      canvas.drawRRect(
        rect,
        Paint()
          ..color = const Color(0xffe7c990)
          ..style = PaintingStyle.stroke,
      );
      paragraph.paint(canvas, Offset(12 * ratio, 8 * ratio));
      paragraph.dispose();
      final picture = recorder.endRecording();
      ui.Image image;
      try {
        image = await picture.toImage(width, height);
      } finally {
        picture.dispose();
      }
      if (_bubble != text || !_visible) {
        image.dispose();
        return;
      }
      _bubbleImage?.dispose();
      _bubbleImage = image;
      _bubbleKey = key;
    }
    final image = _bubbleImage!.clone();
    try {
      final bytes = (await image.toByteData(
        format: ui.ImageByteFormat.rawRgba,
      ))!;
      if (_bubble != text || !_visible) return;
      final work = _monitor.work;
      final x = _motion.x + (_size.width - image.width) / 2;
      final y = _motion.y + headroom * _scale - image.height;
      await desktop.present(
        bytes.buffer.asUint8List(bytes.offsetInBytes, bytes.lengthInBytes),
        image.width,
        image.height,
        Offset(
          x
              .clamp(work.left, math.max(work.left, work.right - image.width))
              .toDouble(),
          (y < work.top ? _motion.y + _size.height + 2 : y)
              .clamp(work.top, math.max(work.top, work.bottom - image.height))
              .toDouble(),
        ),
        bubble: true,
      );
    } finally {
      image.dispose();
    }
  }

  Future<void> _event(MethodCall call) async {
    if (_closing) return;
    if (call.method == 'action') {
      await action(call.arguments as String);
      return;
    }
    if (call.method == 'closeControls') {
      await closeControls();
      return;
    }
    final data = call.arguments;
    if (data is Map) _cursor = _point(data);
    switch (call.method) {
      case 'down':
        if (behavior.state != State.fainted) {
          _press = _cursor;
          _grab = (_cursor - _position) / _scale;
          _doubleClick = false;
        }
      case 'double':
        _click?.cancel();
        _press = null;
        _doubleClick = true;
        await action('status');
      case 'move':
        final press = _press;
        if (press == null) return;
        final delta = _cursor - press;
        if (behavior.state != State.dragged &&
            delta.dx.abs() + delta.dy.abs() >= 10 * _monitor.ratio) {
          if (behavior.state == State.crying) {
            _press = null;
            return;
          }
          _click?.cancel();
          _stopBubble();
          behavior.enter(State.dragged, now);
        }
        if (behavior.state == State.dragged) {
          _monitor = _nearest(_cursor);
          _snap(_cursor - _grab * _scale, airborne: true);
          _schedule(0);
        }
      case 'up' || 'cancel':
        if (behavior.state == State.dragged) {
          _motion.release();
          _fallPitch = 0;
          behavior.enter(State.falling, now);
          _schedule(0);
          _saveSoon(5);
        } else if (_press != null && !_doubleClick && call.method == 'up') {
          _click?.cancel();
          _click = Timer(
            desktop.doubleClickDelay,
            () => unawaited(action('love')),
          );
        }
        _press = null;
    }
  }

  Future<void> action(String key) async {
    if (_closing) return;
    switch (key) {
      case 'toggle':
        _hidden = !_hidden;
        await _refresh();
      case 'status' || 'wardrobe' || 'settings':
        if (control.value == null) {
          control.value = key;
          await desktop.showControls();
        }
      case 'quit':
        await _quit();
      default:
        final care = Care.values.byName(key);
        final time = now;
        if (!behavior.interact(care, time)) return;
        if (care == Care.love) _speak('happy_chat');
        if (care == Care.sleep) _speak('tired');
        if (!pet.settings.quiet &&
            pet.settings.volume != 0 &&
            time - _lastChirp > .13) {
          _lastChirp = time;
          await desktop.sound(
            chirp(pet.settings.volume, care == Care.sleep ? 440 : 640),
          );
        }
        _saveSoon(3);
        _schedule(0);
    }
  }

  Future<void> closeControls() async {
    await desktop.hideControls();
    control.value = null;
    error.value = null;
  }

  void outfit(String value) {
    if (!pet.inventory.contains(value)) return;
    pet.outfit = value;
    _saveSoon(3);
    _schedule(0);
  }

  Future<bool> settings(String name, Settings value) async {
    final old = pet.settings;
    if (value.startup != old.startup || error.value == tr('startup_error')) {
      try {
        await desktop.startup(value.startup);
      } on PlatformException {
        error.value = tr('startup_error');
        return false;
      }
    }
    pet.name = petName(name, pet.name);
    pet.settings = value;
    if (value.quiet || value.speech == 0 || value.topmost != old.topmost)
      _stopBubble();
    if (value.scale != old.scale) _snap(_position);
    await _housekeeping();
    await _refresh();
    _save();
    return true;
  }

  void _saveSoon(int seconds) {
    _flush?.cancel();
    _flush = Timer(Duration(seconds: seconds), _save);
  }

  void _save() {
    final logical = _monitor.toLogical(_position);
    pet.position = math.Point(logical.dx.round(), logical.dy.round());
    pet.lastActive = _lastNeeds;
    try {
      store.save(pet, wallTime());
    } catch (exception) {
      debugPrint('${tr('save_error')} $exception');
      error.value = tr('save_error');
    }
  }

  Future<void> _quit() async {
    _closing = true;
    for (final timer in [
      _frame,
      _house,
      _autosave,
      _flush,
      _click,
      _greet,
      _bubbleTimer,
    ]) {
      timer?.cancel();
    }
    _advanceNeeds();
    _save();
    _stopBubble();
    await _pendingFrame?.future;
    _layers.dispose();
    store.close();
    await desktop.quit();
  }
}
