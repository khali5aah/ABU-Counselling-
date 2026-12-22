# P1 Assumptions

- The shared skeleton will be committed on `m3/p1-foundation`; it will not be pushed directly to `main`, because the master prompt also says never to push to `main` and requires PR-based merges.
- `CODEOWNERS` is omitted because the prompts identify roles as P1/P2/P3 but provide no GitHub handles, and the user requested omission rather than guessed mappings.
- No team chat or teammate clones are available in this environment, so hand-off paths and hashes will be reported in the task response rather than announced externally.
- The required mobile stubs will live at `mobile/lib/features/student/student_home.dart` and `mobile/lib/features/emergency_contact/emergency_contact_home.dart`; the current app has no role-specific router importing these widgets yet.

