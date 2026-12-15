import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:piko_flutter/behavior/behavior.dart';
import 'package:piko_flutter/core/pet.dart';
import 'package:piko_flutter/persistence/save_store.dart';
import 'package:piko_flutter/physics/motion.dart';

void main() {
  test('care, sleep and outfit progression match Python', () {
    final pet = Pet(lastActive: 0);
    final behavior = Behavior(pet, 0, random: Random(3));
    for (final care in Care.values) {
      expect(behavior.interact(care, 1), isTrue);
    }
    expect(pet.xp, 5);
    expect(pet.inventory, {'plain', 'leaf'});
    expect(behavior.state, State.yawning);
    behavior.tick(2.36, near: false);
    expect(behavior.state, State.sleeping);
    expect(behavior.deadline, closeTo(182.36, .001));
  });

  test('three close drops cry after fainting and only love soothes', () {
    final pet = Pet(lastActive: 0);
    final behavior = Behavior(pet, 0);
    behavior.land(2, 40);
    behavior.land(5, 60);
    behavior.land(9, 180);
    expect(behavior.state, State.fainted);
    expect(behavior.interact(Care.love, 11), isFalse);
    behavior.tick(12, near: false);
    expect(behavior.state, State.crying);
    expect(behavior.interact(Care.feed, 13), isFalse);
    expect(behavior.interact(Care.love, 13), isTrue);
    expect(behavior.state, State.walking);
    expect(behavior.fallStreak, 0);
  });

  test('offline needs lapse eight hours at most and health stays nonfatal', () {
    final pet = Pet(lastActive: 0)..advance(24 * 3600, offline: true);
    expect(pet.ageSeconds, 24 * 3600);
    expect(pet.needs[Need.satiety], 57);
    for (var i = 0; i < 100; i++) {
      pet.advance(8 * 3600);
    }
    expect(pet.needs[Need.health], 15);
  });

  test('fall distance is independent of frame rate and respects scale', () {
    final fast = Motion()..release();
    final slow = Motion()..release();
    for (var i = 0; i < 30; i++) {
      expect(fast.fall(1 / 60, 500, 1.25), isFalse);
    }
    for (var i = 0; i < 5; i++) {
      expect(slow.fall(.1, 500, 1.25), isFalse);
    }
    expect(fast.y, closeTo(slow.y, 1e-8));
    expect(slow.dropHeight(500, 1.25), 400);
    expect(slow.fall(.5, 500, 1.25), isTrue);
    expect(slow.y, 500);
    expect(slow.walk(1, -80, -50, 50), isTrue);
    expect(slow.x, -50);
  });

  test('Python backup is preserved before import and survives restart', () {
    final folder = Directory.systemTemp.createTempSync('piko-migration-test-');
    addTearDown(() => folder.deleteSync(recursive: true));
    final python = Directory('${folder.path}/Popo Desktop Companion')
      ..createSync();
    final original = File('${python.path}/pet.backup.json')
      ..writeAsStringSync(
        jsonEncode({
          'version': 1,
          'pet': {
            'name': 'Popo',
            'xp': 17,
            'needs': {'bond': 44},
            'settings': {'size': 160, 'topmost': false},
            'inventory': ['plain', 'leaf'],
            'outfit': 'leaf',
            'position': [-1400, 800],
            'last_active': 100,
          },
        }),
      );
    final store = SaveStore(Directory('${folder.path}/Piko Flutter'));
    expect(store.lock(), isTrue);
    addTearDown(store.close);
    store.importPython(folder, 100);
    final pet = store.load(100);
    expect(pet.name, 'Piko');
    expect(pet.position, const Point(-1400, 800));
    expect(pet.needs[Need.bond], 44);
    expect(pet.xp, 17);
    expect(pet.outfit, 'leaf');
    expect(pet.settings.scale, 1.6);
    expect(pet.settings.topmost, isFalse);
    pet.xp++;
    store.save(pet, 100);
    expect(
      store.file('python-import.backup.json').readAsBytesSync(),
      original.readAsBytesSync(),
    );
    expect(store.load(100).xp, 18);
    store.file('pet.json').writeAsStringSync('{');
    expect(store.load(100).xp, 17);
  });

  test('future save blocks loading and writing', () {
    final folder = Directory.systemTemp.createTempSync('piko-future-test-');
    addTearDown(() => folder.deleteSync(recursive: true));
    final store = SaveStore(folder);
    const future = '{"version":2,"pet":{}}';
    store.file('pet.json').writeAsStringSync(future);
    expect(() => store.load(100), throwsA(isA<FutureSave>()));
    expect(
      () => store.save(Pet(lastActive: 100), 100),
      throwsA(isA<FutureSave>()),
    );
    expect(store.file('pet.json').readAsStringSync(), future);
  });
}
