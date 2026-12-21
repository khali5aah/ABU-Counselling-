import 'dart:convert';

import 'package:cryptography/cryptography.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

const _bech32Alphabet = 'qpzry9x8gf2tvdw0s3jn54khce6mua7l';
const _contactSecretStorageKey = 'contact.age.secret';

String encodeAgeRecipient(List<int> publicKey) {
  if (publicKey.length != 32 ||
      publicKey.any((byte) => byte < 0 || byte > 255)) {
    throw ArgumentError.value(publicKey, 'publicKey', 'Expected 32 bytes.');
  }

  const hrp = 'age';
  final data = _convertBits(publicKey, 8, 5, pad: true);
  final checksum = _createChecksum(hrp, data);
  final encoded =
      [...data, ...checksum].map((value) => _bech32Alphabet[value]).join();
  return '${hrp}1$encoded';
}

class AgeKeyService {
  AgeKeyService({FlutterSecureStorage? storage})
      : _storage = storage ??
            const FlutterSecureStorage(
              aOptions: AndroidOptions(),
              iOptions: IOSOptions(
                accessibility: KeychainAccessibility.first_unlock_this_device,
                accountName: 'ng.chdc.counselling',
                synchronizable: false,
              ),
            );

  final FlutterSecureStorage _storage;

  Future<String> createAndStoreRecipient() async {
    final keyPair = await X25519().newKeyPair();
    final secretBytes = await keyPair.extractPrivateKeyBytes();
    final publicKey = await keyPair.extractPublicKey();
    await _storage.write(
      key: _contactSecretStorageKey,
      value: base64Url.encode(secretBytes),
    );
    return encodeAgeRecipient(publicKey.bytes);
  }

  Future<SecretKey?> readSecretKey() async {
    final encoded = await _storage.read(key: _contactSecretStorageKey);
    if (encoded == null) return null;
    return SecretKey(base64Url.decode(encoded));
  }
}

List<int> _convertBits(List<int> data, int from, int to, {required bool pad}) {
  var accumulator = 0;
  var bits = 0;
  final result = <int>[];
  final maxValue = (1 << to) - 1;
  final accumulatorMask = (1 << (from + to - 1)) - 1;

  for (final value in data) {
    if (value < 0 || (value >> from) != 0) {
      throw ArgumentError.value(value, 'data', 'Value exceeds input width.');
    }
    accumulator = ((accumulator << from) | value) & accumulatorMask;
    bits += from;
    while (bits >= to) {
      bits -= to;
      result.add((accumulator >> bits) & maxValue);
    }
  }

  if (pad) {
    if (bits > 0) result.add((accumulator << (to - bits)) & maxValue);
  } else if (bits >= from || ((accumulator << (to - bits)) & maxValue) != 0) {
    throw ArgumentError('Invalid bit conversion padding.');
  }
  return result;
}

List<int> _createChecksum(String hrp, List<int> data) {
  final values = [
    ...hrp.codeUnits.map((value) => value >> 5),
    0,
    ...hrp.codeUnits.map((value) => value & 31),
    ...data,
    0,
    0,
    0,
    0,
    0,
    0,
  ];
  final polymod = _polymod(values) ^ 1;
  return List<int>.generate(
    6,
    (index) => (polymod >> (5 * (5 - index))) & 31,
  );
}

int _polymod(List<int> values) {
  const generators = [
    0x3b6a57b2,
    0x26508e6d,
    0x1ea119fa,
    0x3d4233dd,
    0x2a1462b3
  ];
  var checksum = 1;

  for (final value in values) {
    final top = checksum >> 25;
    checksum = ((checksum & 0x1ffffff) << 5) ^ value;
    for (var index = 0; index < generators.length; index++) {
      if (((top >> index) & 1) != 0) checksum ^= generators[index];
    }
  }
  return checksum;
}
