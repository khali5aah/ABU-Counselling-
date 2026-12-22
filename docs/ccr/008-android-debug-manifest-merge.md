# CCR 008: Resolve Android debug cleartext manifest merge

The staging APK build fails because the main manifest sets
`usesCleartextTraffic="false"` while the debug manifest sets it to `true`;
the Android manifest merger rejects the conflicting values.

Please add `tools:replace="android:usesCleartextTraffic"` to the debug
manifest's application element (and declare the `tools` namespace). This is
limited to debug builds and is required for the contract's permitted staging
HTTP connection. Keep the debug network security config's host allowlist
restricted to the staging server and emulator.
