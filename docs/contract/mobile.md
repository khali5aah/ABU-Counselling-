# P3 Mobile Contract

## Screens

- Welcome: activate a claim or sign in.
- Phone: enter a phone number and start a claim.
- Code: confirm the SMS challenge.
- Account setup: choose username/password, check biometric availability, create keys, and activate.
- Login: username/password signed with the stored device key.
- Home router: `student` opens `StudentHome`; `emergency_contact` opens `EmergencyContactHome`.
- Student home: polls `account/ec-status/` and clears/displays M3 status.

## Platform channel

Channel: `ng.chdc.counselling/identity_keys`

Methods:

- `isBiometricAvailable`
- `createDeviceKey`
- `createApprovalKey`
- `devicePublicKeyDer`
- `approvalPublicKeyDer`
- `signWithDeviceKey`
- `signWithApprovalKey`

Public keys are base64 SubjectPublicKeyInfo DER. Signatures are DER ECDSA/SHA-256.

## Storage

Android app-data backup and device transfer are disabled. Student and emergency-contact phone numbers are stored only in encrypted, this-device-only secure storage.

## Running

Mock:

```bash
flutter run --dart-define=USE_MOCK=true
```

Staging:

```bash
flutter run --dart-define=USE_MOCK=false --dart-define=API_BASE_URL=http://<server-address>/api/v1
```

The staging server is plain HTTP; debug cleartext is limited to Android debug/network-security configuration. Release builds disable cleartext.
