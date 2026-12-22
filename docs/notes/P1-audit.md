# P1 M1 Audit

## Keep

- The existing Django/DRF project, password validation, and reusable input validation are a useful foundation.
- The React + TypeScript + Vite frontend and its mock mode can be retained as the officer app's UI foundation.
- Existing phone normalization and API error handling can inform the shared `backend/common/` implementation.

## Refactor

- Replace the M1 `User` model, which links a user to `StudentRegistration`, exposes `date_joined`, and updates `last_login`, with the M3 platform account model. Keep registry data separate from accounts.
- Replace SimpleJWT access/refresh tokens and the refresh blacklist with opaque, hashed `auth_token` values and signed requests.
- Replace OTP/setup/password-reset flows with claim start, confirm, activation, and login flows. Store only keyed code hashes and keep rate-limit counters in memory.
- Replace the student-facing web registration portal with the officer login, registration, and registry workflows. Keep React and the frontend's mock mode, but remove student account setup from the portal.
- Rework the existing single `default` database connection into the `platform`, `claims`, `officer`, and `migrator` aliases with mandatory explicit routing.
- Replace the current broad Django admin/account management path with the specified officer session/API and `create_officer` command.

## Remove or disable

- The public `POST /api/v1/registrations/` account-registration path and the student `/register` form that invokes it.
- The public OTP request/verify, setup-account, password-reset, refresh, `/me`, and JWT logout paths; they do not follow the M3 claim flow.
- The development OTP-code endpoint outside `DJANGO_ENV=test`.
- Registration-linked user identity fields and account/OTP/reset timestamps that violate the M3 separation or no-time-column invariants.
- M1 case-management API paths and data from this M3 delivery; M3 must expose no case endpoints.

## Evidence reviewed

- `backend/config/urls.py`, `backend/config/settings.py`
- `backend/apps/authentication/models.py`, `views.py`, `serializers.py`, and `urls.py`
- `backend/apps/registrations/`
- `web/src/App.tsx`, `web/src/pages/RegisterPage.tsx`, `web/src/pages/RegisteredPage.tsx`, and `web/src/api/registrations.ts`

