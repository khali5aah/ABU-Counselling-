# Claims and messaging contract

Claims endpoints are rooted at `/api/v1/claims/`. Requests and responses use
JSON and snake_case. SMS codes are six digits, expire after 10 minutes, and
are stored only as an HMAC. The server allows three starts per number per
hour, five wrong codes per challenge, and a per-client in-memory limit.

## Endpoints

| Endpoint | Request | Success |
|---|---|---|
| `POST start/` | `{"phone_number":"<E.164>"}` | 200 `{"challenge_id":"<uuid>"}` |
| `POST confirm/` | `{"challenge_id":"<uuid>","code":"<six digits>"}` | 200 `{"claim_type":"registration\|emergency_contact","ec_phone_number":null}` |
| `POST activate/` | `challenge_id`, `username`, `password`, `device_key_public`, `approval_key_public`; emergency contacts also send `share_public_key` | 201 empty body |
| `POST link-existing/` | `{"challenge_id":"<uuid>"}`; bearer token and device signature required | 200 empty body |

`start` selects an unexpired registration claim before an emergency-contact
claim. Missing and expired-but-undeleted claims have the same 404 response:
`no_registration` — `No registration found for this number. Please visit the
counseling office.` Claim codes are sent after the challenge row is committed.

Activation verifies the signed request and confirmed challenge, locks the
claim row, then creates the account, any contact key-list/audit records and
pairing data, and deletes the claim and challenge in one transaction. Account
rows and audit events do not receive claim identifiers or phone numbers.
Alerts for key-list changes are sent after commit and contain no personal
data. `share_public_key` is required for an emergency-contact claim and
rejected for a student claim. `link-existing` only accepts `challenge_id` and
never creates an account or key.

## Error scenarios

These are safe mock inputs; no live phone numbers or codes belong in fixtures.

| Code | HTTP | Mock scenario and response message |
|---|---:|---|
| `no_registration` | 404 | Start with reserved test number `+2348000000009` and no claim: `No registration found for this number. Please visit the counseling office.` |
| `invalid_phone` | 422 | Start with `not-a-phone`: `Enter a valid phone number.` |
| `rate_limited` | 429 | Start the same reserved test number four times within an hour: `Too many requests. Please wait and try again.` |
| `invalid_code` | 400 | Confirm a live challenge with any wrong six-digit test value: `The code is incorrect.` |
| `challenge_not_found` | 404 | Confirm with an unknown challenge UUID: `Challenge not found.` |
| `challenge_blocked` | 423 | Submit five wrong codes for one challenge: `Too many incorrect attempts. Request a new code.` |
| `challenge_not_confirmed` | 400 | Activate or link an unconfirmed challenge: `The challenge has not been confirmed.` |
| `invalid_signature` | 400 | Activate with an invalid signature: `A valid request signature is required.` |
| `stale_request` | 400 | Activate with a request time more than 300 seconds from server time: `The request is stale.` |
| `username_taken` | 409 | Activate with the reserved test username `taken_user`: `This username is already taken.` |
| `weak_password` | 422 | Activate with a password rejected by Django's password validators: `Choose a stronger password.` |
| `wrong_claim_type` | 403 | Call `link-existing` for a student claim or as a non-contact account: `This claim cannot be linked to the signed-in account.` |
| `unauthorized` | 401 | Call `link-existing` without a valid bearer token: `Authentication is required.` |
| `validation_error` | 400 | Omit a required field, or include `share_public_key` on a student claim / omit it on a contact claim: `Please correct the supplied fields.` |
| `server_error` | 500 | Make the configured SMS transport fail: `Something went wrong. Please try again.` |

## Mailbox

In local development, open the Mailpit inbox at `http://127.0.0.1:8025`.
Find the SMS message addressed to `<digits-only-phone>@sms.test`; its subject
is `SMS to +234...` and its plain-text body contains the test code. Alert
emails appear in the same inbox addressed to the configured admin email.
Staging uses the protected `/mails/` proxy path and must contain test data
only. The Mailpit API's `GET /api/v1/message/latest/headers` endpoint can be
used to verify the latest recipient and subject in an integration check.
