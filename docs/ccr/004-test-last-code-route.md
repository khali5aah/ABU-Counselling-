Status: resolved
Resolution: The root test-code route is registered only when `DJANGO_ENV=test`.

# CCR 004: Register the test-only claim-code route

## Request

P2 provides `claims.views.last_code`, guarded so it returns a code only when
`DJANGO_ENV=test`. Please register it in `backend/config/urls.py` at
`/api/v1/_test/last-code/`.

## Why

The M3 contract fixes the test hook at that root path. The current root URL
configuration is owned by P1; the claims URL include is already mounted at
`/api/v1/claims/` and cannot provide this exact path without changing P1 code.

## Invariant

The route must not be registered outside `DJANGO_ENV=test`; it returns only
the last matching code from the in-memory SMS sender and never writes it to a
log or database.
