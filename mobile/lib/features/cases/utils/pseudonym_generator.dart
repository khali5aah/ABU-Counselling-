import 'dart:math';

class PseudonymGenerator {
  static final Random _random = Random.secure();

  static const List<String> _colors = [
    'Pink',
    'Yellow',
    'Blue',
    'Green',
    'Purple',
    'Amber',
    'Crimson',
    'Silver',
  ];

  static const List<String> _nouns = [
    'Flame',
    'Sun',
    'River',
    'Shield',
    'Sparrow',
    'Beacon',
    'Horizon',
    'Breeze',
  ];

  /// Generates an anonymous identifier like "Pink Flame" or "Yellow Sun 42".
  static String generate({bool includeNumber = false, Random? random}) {
    final rng = random ?? _random;
    final color = _colors[rng.nextInt(_colors.length)];
    final noun = _nouns[rng.nextInt(_nouns.length)];

    if (includeNumber) {
      final number = rng.nextInt(90) + 10;
      return '$color $noun $number';
    }
    return '$color $noun';
  }
}