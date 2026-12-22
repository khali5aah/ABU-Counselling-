# CHDC E-Counselling

The M3 platform provides a signed mobile login flow, a staff-only officer
registration portal, and claim-based account activation. Student and emergency
contact accounts are created only after a claim is activated in the mobile app.
The staging deployment is plain HTTP and must contain fake data only.

## Repository map

| Path | Purpose |
|---|---|
| `backend/` | Django API, shared libraries, authentication, and officer API |
| `web/` | React + TypeScript officer portal |
| `mobile/` | Flutter mobile client |
| `docs/contract/` | Platform and officer API contracts |
| `docs/notes/P1-audit.md` | Audit of the replaced M1 account and registration flows |
| `deploy/README.md` | Staging setup, database bootstrap, and operations |

## Local development

Copy `.env.example` to `.env`, replace every placeholder with a unique random
secret, then build the web app and start the database, backend, and local
Mailpit inbox:

```sh
cp .env.example .env
cd web && npm ci && npm run build
cd ..
docker compose \
  -f docker-compose.yml \
  -f deploy/dev-only/docker-compose.mailpit.yml \
  -f deploy/dev-only/docker-compose.mailpit.dev.yml \
  up -d --build
```

Mailpit's web UI is bound to `127.0.0.1:8025`; its SMTP port is available only
inside the Compose network. Initialize database roles and migrations using
the commands in [the deployment guide](deploy/README.md). Run Django directly
on the host with Python 3.12 and the packages in `backend/requirements/base.txt`.

The officer app runs with mock data by default. From `web/`, use
`npm run dev`; set `VITE_USE_MOCK=false` to use the relative API paths proxied
by Vite to `http://localhost:8000`.

## Checks

```sh
DB_ENGINE=sqlite ./scripts/check_all.sh
cd web && npm run lint && npm run build
```

For PostgreSQL schema and role checks, run `check_all.sh` inside the Compose
network after applying migrations and `db/roles.sql`; the exact command is in
[the deployment guide](deploy/README.md).
