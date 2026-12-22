# Platform contract

M3 platform endpoints are rooted at `/api/v1/`. JSON fields use `snake_case`; errors use `{ "error": { "code": "...", "message": "..." } }`. Signed requests use the headers and canonical string defined in the M3 master prompt.

## Login

`POST /api/v1/auth/login/`

Request:

```json
{ "username": "student01", "password": "example-password" }
```

Success:

```json
{
  "access_token": "opaque-token",
  "account_type": "student",
  "account_expiry_date": "2027-06-30",
  "expires_in": 1800
}
```

Possible errors: `invalid_credentials` (mock: an unknown username and a wrong password return the same response), `wrong_device` (mock: correct password signed by another device), and `stale_request` (mock: request time is outside the permitted window or its request ID has been replayed).

## Emergency-contact status

`GET /api/v1/account/ec-status/` returns `{ "status": "none|pending|linked|setup_failed" }`. `POST /api/v1/account/ec-status/ack/` returns 204 and clears an acknowledged `setup_failed` state.

Possible error: `unauthorized` (mock: missing, invalid, or expired bearer token).

