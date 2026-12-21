Status: resolved
Resolution: The Mailpit and memory senders implement the shared protocol and raise `SmsDeliveryError` on delivery failure.

# CCR 001: Messaging delivery error contract

## Request

P2 should expose `messaging.get_sms_sender()` with a sender implementing
`send(to_e164, text)` and raise `common.protocols.SmsDeliveryError` when
delivery fails.

## Why

The P1 officer registration endpoint sends its welcome message only after the
officer transaction commits. A delivery failure must be shown to the officer
without rolling back the registration. P1 catches only the explicit delivery
exception so unexpected programming or database errors remain visible.

## Invariant

No claim, phone number, registry, or account identifier is included in logs or
the delivery failure response.
