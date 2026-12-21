import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class ProtectedNumberStorage {
  ProtectedNumberStorage({FlutterSecureStorage? storage})
      : _storage = storage ??
            const FlutterSecureStorage(
              aOptions: AndroidOptions(
              ),
              iOptions: IOSOptions(
                accessibility: KeychainAccessibility.first_unlock_this_device,
                accountName: 'ng.chdc.counselling',
                synchronizable: false,
              ),
            );

  final FlutterSecureStorage _storage;
  static const _ownNumberKey = 'protected.own_phone';
  static const _contactNumberKey = 'protected.contact_phone';

  Future<void> saveStudentNumbers({
    required String ownNumber,
    required String? contactNumber,
  }) async {
    await _storage.write(key: _ownNumberKey, value: ownNumber);
    if (contactNumber == null) {
      await _storage.delete(key: _contactNumberKey);
    } else {
      await _storage.write(key: _contactNumberKey, value: contactNumber);
    }
  }

  Future<String?> readOwnNumber() =>
      _storage.read(key: _ownNumberKey);

  Future<String?> readContactNumber() =>
      _storage.read(key: _contactNumberKey);

  Future<void> discardContactNumber() =>
      _storage.delete(key: _contactNumberKey);

  Future<void> clear() async {
    await _storage.deleteAll();
  }
}
