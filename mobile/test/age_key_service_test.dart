import 'package:flutter_test/flutter_test.dart';
import 'package:chdc_counselling/core/secuirty/age_key_service.dart';

void main() {
  test('age recipient encodes a 32-byte X25519 public key', () {
    final recipient = encodeAgeRecipient(List<int>.filled(32, 0));

    expect(recipient.startsWith('age1'), isTrue);
    expect(recipient.length, 62);
    expect(
      RegExp(r'^age1[qpzry9x8gf2tvdw0s3jn54khce6mua7l]+$').hasMatch(recipient),
      isTrue,
    );
  });

  test('age recipient rejects a public key with the wrong length', () {
    expect(
      () => encodeAgeRecipient(List<int>.filled(31, 0)),
      throwsArgumentError,
    );
  });
}
