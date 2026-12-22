import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

void main() {
  test('Android manifest disables application and app-data backups', () {
    final manifest =
        File('android/app/src/main/AndroidManifest.xml').readAsStringSync();
    expect(manifest, contains('android:allowBackup="false"'));
    expect(manifest, contains('android:fullBackupContent="@xml/full_backup_content"'));
    expect(manifest, contains('android:dataExtractionRules="@xml/data_extraction_rules"'));
  });

  test('Android base manifest disables cleartext but debug manifest allows it', () {
    final base =
        File('android/app/src/main/AndroidManifest.xml').readAsStringSync();
    final debug =
        File('android/app/src/debug/AndroidManifest.xml').readAsStringSync();
    expect(base, contains('android:usesCleartextTraffic="false"'));
    expect(debug, contains('android:usesCleartextTraffic="true"'));
  });

  test('iOS base ATS configuration disables arbitrary cleartext', () {
    final info = File('ios/Runner/Info.plist').readAsStringSync();
    expect(info, contains('<key>NSAllowsArbitraryLoads</key>'));
    expect(info, contains('<false/>'));
  });

  test('P1 signature vector contains known request and signed string', () {
    final vectors = File('../docs/fixtures/signature-vectors.json')
        .readAsStringSync();
    expect(vectors, contains('/api/v1/auth/login/'));
    expect(vectors, contains('valid_signature_der_base64'));
  });
}
