# P2 OTP and SMS audit

## Keep

- `common.phone.normalize_phone_number` and its validation error are reusable
  for claim phone input.
- `common.codes.hash_code` and `verify_code` provide the keyed, constant-time
  code verification needed by claims.
- `common.protocols.SmsSender` and `SmsDeliveryError` define the shared SMS
  boundary used by the officer API.

## Refactor

- Replace the old OTP-specific `BaseOtpProvider` flow with the `SmsSender`
  protocol and a memory sender for tests plus an SMTP-to-Mailpit adapter for
  local integration.
- Keep code generation and claim/challenge state in `claims`; send messages
  through the common SMS interface only after database work commits.

## Remove from the active M3 flow

- Do not use the legacy console OTP provider: it logs phone numbers and
  plaintext codes.
- Do not use or extend the legacy Termii or Sendar adapters. M3 has no real SMS
  provider; a production adapter can be added separately when approved.
- Do not use `dev_codes` as a claim-code store. It caches plaintext codes and
  is coupled to the retired OTP provider.
- Do not retain the old M1 OTP delivery-error type; shared callers use
  `common.protocols.SmsDeliveryError`.
