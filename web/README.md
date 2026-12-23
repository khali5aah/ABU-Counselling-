# CHDC Officer Web App

The React + TypeScript app provides the M3 officer sign-in, student registration,
and registry search/edit workflows. Students do not create accounts in this
portal; the mobile app activates accounts from one-time claims.

## Run locally

```sh
cp .env.example .env.local
npm install
npm run dev
```

Mock mode uses only in-memory data. To use the API, set `VITE_USE_MOCK=false`;
Vite proxies relative `/api/` and `/officer/api/` requests to Django at
`http://localhost:8000`.

The sign-in page shows a Mailpit shortcut during local development, pointing to
`http://127.0.0.1:8025/mails/` (start the Mailpit dev service to use it). For staging,
set `VITE_SHOW_MAILPIT_LINK=true` to show a shortcut to the protected `/mails/`
inbox. Leave it false for the main site. Set `VITE_MAILPIT_URL` to override the
inbox link when needed.

## Routes

- `/login` — officer sign-in.
- `/register` — officer-only claim creation.
- `/registry` and `/registry/<registry_id>` — officer-only registry search and edit.
- `/registered` — public install instructions with no personal data.
- `/logout` — end the officer session.

The app does not store registry data in browser storage. Officer API responses
are no-store, and search text is sent in a POST body rather than a URL.

## Checks

```sh
npm test
npm run lint
npm run build
```
