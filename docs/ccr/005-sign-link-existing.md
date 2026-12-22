Status: resolved
Resolution: `link-existing` is included in the default signed-path prefixes.

# CCR 005: Apply request-signature middleware to `link-existing`

## Request

Add `/api/v1/claims/link-existing/` to `SIGNED_PATH_PREFIXES` in
`backend/config/settings.py`.

## Why

The M3 contract requires a device signature on endpoint 4. The current
middleware captures the raw request body and validates request metadata only
for configured prefixes; without this prefix, `link-existing` cannot verify
the signature against the exact bytes that were signed.

## Invariant

The request is authenticated with both the caller's bearer token and stored
device key, and its request ID is consumed once by the signature middleware.
