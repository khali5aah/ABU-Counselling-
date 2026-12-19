#!/usr/bin/env sh
set -eu

if [ -f deploy/dev-only/mailpit.env ]; then
    container_logs=$(docker compose \
        -f docker-compose.yml \
        -f deploy/docker-compose.staging.yml \
        -f deploy/dev-only/docker-compose.mailpit.yml \
        logs --no-color backend expiry proxy)
else
    container_logs=$(docker compose logs --no-color backend expiry)
fi
system_logs=$(sudo journalctl -u docker --no-pager -n 2000)

if printf '%s\n%s\n' "$container_logs" "$system_logs" | python3 -c '
import ipaddress
import re
import sys

content = sys.stdin.read()
if re.search(r"\+234[0-9]{7,14}|\b(claim|activate)\b", content, re.I):
    raise SystemExit(1)
for candidate in re.findall(r"(?<![A-Za-z0-9])[0-9a-fA-F:.]+(?![A-Za-z0-9])", content):
    candidate = candidate.strip(":.")
    try:
        ipaddress.ip_address(candidate)
    except ValueError:
        continue
    raise SystemExit(1)
'; then
    :
else
    echo "Log privacy check failed."
    exit 1
fi

echo "Log privacy check passed."
