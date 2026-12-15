import 'dart:math' as math;

enum Need { satiety, happiness, energy, hygiene, health, bond }

enum Care { feed, love, play, clean, sleep }

const initialNeeds = <Need, double>{
  Need.satiety: 85,
  Need.happiness: 75,
  Need.energy: 85,
  Need.hygiene: 90,
  Need.health: 100,
  Need.bond: 10,
};

const defaultNumbers = {
  'size': 100,
  'volume': 35,
  'movement': 50,
  'speech': 40,
};
const defaultSwitches = {
  'topmost': true,
  'quiet': false,
  'hide_fullscreen': true,
  'startup': false,
};

class Settings {
  Settings({Map<String, int>? numbers, Map<String, bool>? switches})
    : numbers = {...defaultNumbers, ...?numbers},
      switches = {...defaultSwitches, ...?switches};

  final Map<String, int> numbers;
  final Map<String, bool> switches;

  double get scale => numbers['size']! / 100;
  int get movement => numbers['movement']!;
  int get speech => numbers['speech']!;
  int get volume => numbers['volume']!;
  bool get quiet => switches['quiet']!;
  bool get topmost => switches['topmost']!;
  bool get hideFullscreen => switches['hide_fullscreen']!;
  bool get startup => switches['startup']!;

  Settings copy() => Settings(numbers: numbers, switches: switches);
}

class Pet {
  Pet({required this.lastActive});

  String name = 'Piko';
  Settings settings = Settings();
  final needs = Map<Need, double>.of(initialNeeds);
  double ageSeconds = 0;
  int xp = 0;
  final inventory = {'plain'};
  String outfit = 'plain';
  math.Point<int>? position;
  double lastActive;

  void _change(Map<Need, double> delta) {
    for (final entry in delta.entries) {
      needs[entry.key] = (needs[entry.key]! + entry.value).clamp(0, 100);
    }
  }

  void advance(double seconds, {bool sleeping = false, bool offline = false}) {
    ageSeconds += math.max(0, seconds);
    final hours = math.max(0, seconds) / 3600;
    final effective = offline ? math.min(8, hours) : hours;
    _change({
      Need.satiety: -effective * 3.5,
      Need.happiness: -effective * 1.6,
      Need.hygiene: -effective * 1.8,
      Need.energy: effective * (sleeping ? 600 : -2.8),
    });
    final neglected = math.min(needs[Need.satiety]!, needs[Need.hygiene]!) < 22;
    _change({Need.health: effective * (neglected ? -1.5 : 2)});
    needs[Need.health] = math.max(15, needs[Need.health]!);
  }

  void care(Care action) {
    _change(switch (action) {
      Care.feed => {Need.satiety: 22, Need.happiness: 2},
      Care.love => {Need.happiness: 5, Need.bond: 2},
      Care.play => {
        Need.happiness: 14,
        Need.energy: -7,
        Need.satiety: -3,
        Need.hygiene: -3,
        Need.bond: 2,
      },
      Care.clean => {Need.hygiene: 28, Need.health: 3},
      Care.sleep => {Need.bond: 1},
    });
    if (++xp >= 5) inventory.add('leaf');
  }
}
