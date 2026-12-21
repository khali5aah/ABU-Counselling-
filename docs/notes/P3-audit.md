# P3 M1 Audit

## Keep

- Flutter routing, Provider wiring, the mock `ApiClient`, secure token storage, and the existing auth UI can be retained as integration seams.
- `flutter_secure_storage`, `local_auth`, `http`, and `cryptography` are useful for M3.
- `StudentHome` and `EmergencyContactHome` are already separated; the role folders must export only those widgets.

## Refactor

- Replace M1 OTP/setup endpoints with claim `start`, `confirm`, `activate`, and `link-existing`.
- Replace refresh/JWT sessions and `me()` identity fields with opaque bearer tokens and M3 login/EC-status responses.
- Add a platform-channel `KeyService`; device and approval keys must come from Android Keystore or iOS Secure Enclave.
- Move phone and emergency-contact numbers out of general models and into this-device-only protected storage.
- Add exact M3 signing to login, activation, EC-status, and all signed post-login calls.
- Route after login using `account_type`, not an identity record or a separate client-side role field.

## Remove

- Public OTP request/verify/setup-account flows and their setup tokens.
- Account fields that mirror registry identity: `id`, `phoneNumber`, and `dateJoined` on platform users.
- Prototype case tables, APIs, and case navigation from M3. Existing case code is retained temporarily only to avoid unrelated build breakage, but it is outside M3 and must not authenticate or route students.
- Arbitrary `NSAllowsArbitraryLoads` and Android application-wide cleartext traffic.

## Evidence reviewed

- `mobile/lib/features/auth/*`
- `mobile/lib/core/api/*`
- `mobile/lib/core/storage/token_storage.dart`
- `mobile/lib/core/secuirty/*`
- `mobile/lib/config/routes.dart`
- `mobile/android/app/src/main/AndroidManifest.xml`
- `mobile/ios/Runner/Info.plist`
