import 'dart:ui';

import 'package:flutter_test/flutter_test.dart';
import 'package:piko_flutter/animation/pose.dart';
import 'package:piko_flutter/behavior/behavior.dart';
import 'package:piko_flutter/character/piko_painter.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test(
    'all character states paint saturated body pixels on transparent corners',
    () async {
      final layers = CharacterLayers();
      addTearDown(layers.dispose);
      for (final state in State.values) {
        final recorder = PictureRecorder();
        PikoPainter(
          layers,
          Pose(),
          state,
          0,
          .3,
          'leaf',
        ).paint(Canvas(recorder), const Size(characterWidth, characterHeight));
        final picture = recorder.endRecording();
        final image = await picture.toImage(
          characterWidth.toInt(),
          characterHeight.toInt(),
        );
        final pixels = (await image.toByteData())!;
        expect(pixels.getUint8(3), 0, reason: state.name);
        final body = (80 * image.width + 68) * 4;
        expect(pixels.getUint8(body + 3), 255, reason: state.name);
        expect(pixels.getUint8(body), greaterThan(180), reason: state.name);
        image.dispose();
        picture.dispose();
      }
    },
  );
}
