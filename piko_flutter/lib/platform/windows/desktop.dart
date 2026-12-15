import 'dart:ffi';

import 'package:flutter/services.dart';

class Monitor {
  Monitor(Map<Object?, Object?> data)
    : bounds = _rect(data['bounds'] as List),
      work = _rect(data['work'] as List),
      ratio = (data['dpi'] as int) / 96,
      primary = data['primary'] as bool;

  final Rect bounds;
  final Rect work;
  final double ratio;
  final bool primary;

  static Rect _rect(List values) => Rect.fromLTRB(
    (values[0] as int).toDouble(),
    (values[1] as int).toDouble(),
    (values[2] as int).toDouble(),
    (values[3] as int).toDouble(),
  );

  Rect get logicalBounds => bounds.topLeft & (bounds.size / ratio);
  Offset toPhysical(Offset position) =>
      bounds.topLeft + (position - bounds.topLeft) * ratio;
  Offset toLogical(Offset position) =>
      bounds.topLeft + (position - bounds.topLeft) / ratio;
}

class WindowsDesktop {
  static const _channel = MethodChannel('piko/desktop');
  final _user32 = DynamicLibrary.open('user32.dll');

  late final doubleClickDelay = Duration(
    milliseconds: _user32.lookupFunction<Uint32 Function(), int Function()>(
      'GetDoubleClickTime',
    )(),
  );

  void handle(Future<void> Function(MethodCall)? handler) =>
      _channel.setMethodCallHandler(handler);

  Future<Map<Object?, Object?>> sample() async =>
      (await _channel.invokeMapMethod<Object?, Object?>('sample'))!;

  Future<Map<Object?, Object?>> present(
    Uint8List pixels,
    int width,
    int height,
    Offset position, {
    bool bubble = false,
  }) async => (await _channel.invokeMapMethod<Object?, Object?>(
    bubble ? 'bubble' : 'present',
    {
      'pixels': pixels,
      'width': width,
      'height': height,
      'x': position.dx.round(),
      'y': position.dy.round(),
    },
  ))!;

  Future<void> configure({
    required bool visible,
    required bool manual,
    required bool topmost,
  }) => _channel.invokeMethod<void>('configure', {
    'visible': visible,
    'manual': manual,
    'topmost': topmost,
  });

  Future<void> startup(bool enabled) =>
      _channel.invokeMethod<void>('startup', {'enabled': enabled});

  Future<void> showControls() => _channel.invokeMethod<void>('controls');
  Future<void> hideControls() => _channel.invokeMethod<void>('closeControls');
  Future<void> hideBubble() => _channel.invokeMethod<void>('hideBubble');
  Future<void> sound(Uint8List bytes) =>
      _channel.invokeMethod<void>('sound', bytes);
  Future<void> fatal(String message) =>
      _channel.invokeMethod<void>('fatal', message);
  Future<void> quit() => _channel.invokeMethod<void>('quit');
}
