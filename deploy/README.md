# Staging deployment

> **Warning:** staging uses plain HTTP and must contain fake data only. Do not enter real student or emergency-contact information. The Mailpit basic-auth credentials are readable on the network over HTTP.

## Prepare an Ubuntu 24.04 server

From a trusted workstation, install Docker, a non-root deploy user, SSH access, and a firewall that allows only SSH (22) and HTTP (80):

```sh
sudo CHDC_DEPLOY_USER=chdc SSH_PUBLIC_KEY='ssh-ed25519 YOUR_PUBLIC_KEY' ./deploy/server-setup.sh
```

Connect as that user, then clone the repository. Copy `.env.example` to `.env` and replace every `generate-*` placeholder with a unique random value. Generate values with `openssl rand -hex 32`; never commit `.env`.

Set `SERVER_HOST` to the server's IP address or hostname. Set `DJANGO_ENV=staging`, `DJANGO_DEBUG=false`, and `COOKIE_SECURE=false`. The staging Compose overlay also forces these values, uses `SMS_BACKEND=mailbox` and `ALERT_BACKEND=smtp`, and will refuse to accept `SERVER_HOST` if it is missing.

Create the staging-only Mailpit credentials file:

```sh
cp deploy/dev-only/mailpit.env.example deploy/dev-only/mailpit.env
```

Set `MAILS_USER` and replace `MAILS_PASSWORD_HASH` with a bcrypt hash generated using Caddy. Keep the hash single-quoted in `mailpit.env` so its `$` characters stay literal:

```sh
docker run --rm caddy:2-alpine caddy hash-password --plaintext 'choose-a-unique-strong-password'
```

The password is used only to generate the hash; do not put the plaintext password in `.env` or commit either value. The file is git-ignored.

Build the web app, start PostgreSQL/backend/expiry, the staging proxy, and the isolated Mailpit service:

```sh
(cd web && npm ci && npm run build)
docker compose \
  -f docker-compose.yml \
  -f deploy/docker-compose.staging.yml \
  -f deploy/dev-only/docker-compose.mailpit.yml \
  up -d --build
```

Mailpit has no public SMTP or web port. The reverse proxy exposes its inbox only at `http://SERVER_HOST/mails/`, protected by the credentials in `deploy/dev-only/mailpit.env`. For a private fallback, tunnel the HTTP proxy through SSH and open the same inbox route through the encrypted tunnel:

```sh
ssh -L 8080:127.0.0.1:80 chdc@SERVER_HOST
```

Then visit `http://localhost:8080/mails/`.

## Database setup

The first `roles.sql` invocation creates the four DB roles and grants the migrator schema permissions. Run it before migrations, then run it again after migrations to apply table grants:

```sh
docker compose \
  -f docker-compose.yml \
  -f deploy/docker-compose.staging.yml \
  -f deploy/dev-only/docker-compose.mailpit.yml \
  exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < db/roles.sql

docker compose \
  -f docker-compose.yml \
  -f deploy/docker-compose.staging.yml \
  -f deploy/dev-only/docker-compose.mailpit.yml \
  run --rm backend python manage.py migrate --database=migrator --noinput

docker compose \
  -f docker-compose.yml \
  -f deploy/docker-compose.staging.yml \
  -f deploy/dev-only/docker-compose.mailpit.yml \
  exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < db/roles.sql
```

If staging contains M1 test accounts, inspect a dry run for exact test usernames, then explicitly apply the purge. Replace `test-account` with the exact fake username; the command refuses to run outside `DJANGO_ENV=staging`.

```sh
docker compose \
  -f docker-compose.yml \
  -f deploy/docker-compose.staging.yml \
  -f deploy/dev-only/docker-compose.mailpit.yml \
  run --rm -v "$PWD/scripts:/scripts:ro" backend \
  python /scripts/purge_m1_test_accounts.py --username test-account

docker compose \
  -f docker-compose.yml \
  -f deploy/docker-compose.staging.yml \
  -f deploy/dev-only/docker-compose.mailpit.yml \
  run --rm -v "$PWD/scripts:/scripts:ro" backend \
  python /scripts/purge_m1_test_accounts.py --username test-account --apply
```

Create the first staff login interactively, run the backend/schema/role checks inside the Compose network, then open the officer login page:

```sh
docker compose \
  -f docker-compose.yml \
  -f deploy/docker-compose.staging.yml \
  -f deploy/dev-only/docker-compose.mailpit.yml \
  run --rm -it backend python manage.py create_officer

docker compose \
  -f docker-compose.yml \
  -f deploy/docker-compose.staging.yml \
  -f deploy/dev-only/docker-compose.mailpit.yml \
  run --rm -v "$PWD:/workspace" -w /workspace backend ./scripts/check_all.sh
```

Visit `http://SERVER_HOST/login`. The proxy has no access-log directive; Gunicorn access logs are disabled.

## Optional HTTPS

When a public domain points to the server, set `DOMAIN` in `.env` to that public hostname and use the optional Caddy HTTPS profile:

```sh
docker compose \
  -f docker-compose.yml \
  -f deploy/docker-compose.staging.yml \
  -f deploy/dev-only/docker-compose.mailpit.yml \
  --profile https up -d proxy-https
```

The HTTPS profile stores Caddy certificates in Docker volumes. Update the firewall to allow HTTPS (443) before enabling it. This profile is intentionally separate from the current plain-HTTP staging setup.

## Remove the staging inbox

The inbox service, route snippet, credentials template, and password file all live under `deploy/dev-only/`. To remove the inbox, stop the stack, remove the `-f deploy/dev-only/docker-compose.mailpit.yml` overlay from future commands, remove the `import` and snippet volume mount from `deploy/docker-compose.staging.yml`, then delete `deploy/dev-only/`. Never include the dev-only files in a production deployment.
