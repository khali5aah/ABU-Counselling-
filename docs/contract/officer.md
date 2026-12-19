# Officer contract

The staff API is rooted at `/officer/api/v1/`. Unsafe requests require the session cookie and `X-CSRF-Token`. Registry responses use `Cache-Control: no-store`; search text is sent in the request body and never in a URL.

## Staff login

`POST /officer/api/v1/auth/login/`

Request:

```json
{ "username": "officer01", "password": "example-password" }
```

Success sets an HttpOnly, SameSite=Strict session cookie and returns `{ "account_type": "officer", "csrf_token": "example-token" }`.

Possible error: `invalid_credentials` (mock: unknown username and incorrect password produce the same response).

## Create registration

`POST /officer/api/v1/registrations/`

Request:

```json
{
  "full_name": "Test Student",
  "student_id": "TEST001",
  "phone_number": "08012345678",
  "account_expiry_date": "2027-06-30",
  "emergency_contact": null
}
```

Success returns 201 with `{ "registry_id": "random-registry-uuid" }`; it returns no claim ID, count, or status.

Possible errors: `claim_already_waiting` (mock: a registration claim already exists for the phone number), `ec_not_explained` (mock: contact details supplied without the officer's explanation confirmation), and `validation_error` (mock: malformed or incomplete registry fields).

## Registry

`POST /officer/api/v1/registrations/search/` searches using a JSON request body. `GET` and `PATCH /officer/api/v1/registrations/{registry_id}/` view or edit registry fields; editing does not change claims.

