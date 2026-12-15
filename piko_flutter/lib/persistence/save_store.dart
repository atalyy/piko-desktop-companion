import 'dart:convert';
import 'dart:io';
import 'dart:math';

import '../core/pet.dart';

class FutureSave implements Exception {
  const FutureSave();
}

double wallTime() => DateTime.now().millisecondsSinceEpoch / 1000;

num _number(Object? value, num fallback, num min, num max) =>
    value is num && value >= min && value <= max ? value : fallback;

String petName(String value, String fallback) {
  final printable = value
      .replaceAll(RegExp(r'[\p{C}\p{Zl}\p{Zp}]', unicode: true), '')
      .trim();
  return printable.isEmpty
      ? fallback
      : String.fromCharCodes(printable.runes.take(24));
}

Pet decodeSave(Object? raw, double now) {
  if (raw is! Map || raw['version'] is! int) {
    throw const FormatException('Invalid save envelope');
  }
  if ((raw['version'] as int) > 1) throw const FutureSave();
  final data = raw['pet'];
  if (raw['version'] != 1 || data is! Map) {
    throw const FormatException('Unsupported save envelope');
  }
  final pet = Pet(lastActive: now);
  final name = data['name'];
  if (name is String) pet.name = petName(name, pet.name);
  final settings = data['settings'];
  if (settings is Map) {
    for (final entry in defaultNumbers.entries) {
      final size = entry.key == 'size';
      pet.settings.numbers[entry.key] = _number(
        settings[entry.key],
        entry.value,
        size ? 64 : 0,
        size ? 180 : 100,
      ).toInt();
    }
    for (final key in defaultSwitches.keys) {
      final value = settings[key];
      if (value is bool) pet.settings.switches[key] = value;
    }
  }
  final needs = data['needs'];
  if (needs is Map) {
    for (final need in Need.values) {
      pet.needs[need] = _number(
        needs[need.name],
        initialNeeds[need]!,
        0,
        100,
      ).toDouble();
    }
  }
  pet.ageSeconds = _number(data['age_seconds'], 0, 0, 1e12).toDouble();
  pet.xp = _number(data['xp'], 0, 0, 1e9).toInt();
  pet.lastActive = _number(data['last_active'], now, 0, now).toDouble();
  final position = data['position'];
  if (position case [int x, int y] when x.abs() < 100000 && y.abs() < 100000) {
    pet.position = Point(x, y);
  }
  final inventory = data['inventory'];
  if (inventory is List && inventory.contains('leaf'))
    pet.inventory.add('leaf');
  final outfit = data['outfit'];
  if (outfit is String && pet.inventory.contains(outfit)) pet.outfit = outfit;
  return pet;
}

class SaveStore {
  SaveStore(this.directory);

  final Directory directory;
  RandomAccessFile? _lock;

  File file(String name) => File('${directory.path}/$name');

  bool lock() {
    directory.createSync(recursive: true);
    final handle = file('flutter.lock').openSync(mode: FileMode.append);
    try {
      handle.lockSync(FileLock.exclusive);
    } on FileSystemException {
      handle.closeSync();
      return false;
    }
    _lock = handle;
    return true;
  }

  void close() {
    _lock?.closeSync();
    _lock = null;
  }

  (Pet, List<int>)? _read(File source, double now) {
    if (!source.existsSync()) return null;
    try {
      final bytes = source.readAsBytesSync();
      return (decodeSave(jsonDecode(utf8.decode(bytes)), now), bytes);
    } on FormatException {
      return null;
    } on StackOverflowError {
      return null;
    }
  }

  void importPython(Directory parent, double now) {
    final current = file('pet.json');
    if (current.existsSync() || file('pet.backup.json').existsSync()) return;
    var sourcesFound = false;
    for (final folder in ['Piko', 'Popo Desktop Companion']) {
      for (final name in ['pet.json', 'pet.backup.json']) {
        final source = File('${parent.path}/$folder/$name');
        sourcesFound |= source.existsSync();
        final result = _read(source, now);
        if (result == null) continue;
        final (pet, bytes) = result;
        _replace(file('python-import.backup.json'), bytes);
        if (folder.startsWith('Popo') && pet.name == 'Popo') {
          pet.name = 'Piko';
          save(pet, now);
        } else {
          _replace(current, bytes);
        }
        return;
      }
      if (sourcesFound) break;
    }
    if (sourcesFound) throw const FormatException('Unreadable Python save');
  }

  Pet load(double now) {
    for (final filename in ['pet.json', 'pet.backup.json']) {
      final result = _read(file(filename), now);
      if (result == null) continue;
      final (pet, _) = result;
      pet.advance(now - pet.lastActive, offline: true);
      pet.lastActive = now;
      return pet;
    }
    return Pet(lastActive: now);
  }

  void save(Pet pet, double now) {
    directory.createSync(recursive: true);
    final current = file('pet.json');
    final previous = _read(current, now);
    if (previous != null) _replace(file('pet.backup.json'), previous.$2);
    final data = {
      'version': 1,
      'pet': {
        'name': pet.name,
        'settings': {...pet.settings.numbers, ...pet.settings.switches},
        'needs': pet.needs.map((key, value) => MapEntry(key.name, value)),
        'age_seconds': pet.ageSeconds,
        'xp': pet.xp,
        'inventory': pet.inventory.toList(),
        'outfit': pet.outfit,
        'position': switch (pet.position) {
          final Point<int> point => [point.x, point.y],
          null => null,
        },
        'last_active': pet.lastActive,
      },
    };
    _replace(
      current,
      utf8.encode(const JsonEncoder.withIndent('  ').convert(data)),
    );
  }

  void _replace(File target, List<int> bytes) {
    final temporary = directory.createTempSync('.piko-');
    try {
      final candidate = File('${temporary.path}/save.json');
      candidate.writeAsBytesSync(bytes, flush: true);
      candidate.renameSync(target.path);
    } finally {
      temporary.deleteSync(recursive: true);
    }
  }
}
