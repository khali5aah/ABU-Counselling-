# P3 M3 Assumptions

- Existing prototype case code remains compiled behind a disabled M3 route until P1/P2 confirm removal is not needed for migration. No M3 account, claim, or key is tied to case data.
- M3 activation will use native platform channels for P-256 keys. Dart mock keys are used only in `USE_MOCK=true`.
- The staging IP is taken from `API_BASE_URL`; Android cleartext is enabled only for debug/build variants, and iOS staging release configuration will be supplied by P1 once the final Contabo address and build configuration are frozen.
- No P2 emergency-contact widget implementation is modified by P3.
