# CCR 009: Fix activation key-channel failures and surface errors

The Android identity-key channel currently returns `signature.sign().toList()`
from Kotlin, while Dart reads its result as `List<Object?>`. This mismatched
platform-channel representation can throw before the signed activation request
is sent. `AccountSetupScreen` catches only `ApiException`, so a
`PlatformException`, cast error, or other activation exception leaves the
officer/student without visible feedback.

Please return signature bytes using a `ByteArray`/`Uint8List` representation,
decode them as `List<int>` in Dart, and display a safe fallback message for
non-API exceptions in account setup. Also normalize transport errors in
`_signedRequest` to the existing `ApiException.networkError`. Keep step-specific,
safe user feedback so device-key, activation, sign-in, and protected-storage
failures are distinguishable without exposing credentials or identifiers. Add
a focused channel test and activation error-state test.
