#!/usr/bin/env bash
set -euo pipefail

if [[ ${EUID} -ne 0 ]]; then
  echo "Run this script with sudo." >&2
  exit 1
fi

deploy_user=${CHDC_DEPLOY_USER:-chdc}
ssh_public_key=${SSH_PUBLIC_KEY:-}

if [[ -z "$ssh_public_key" ]]; then
  echo "Set SSH_PUBLIC_KEY to the deploy user's public SSH key." >&2
  exit 1
fi

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y \
  docker.io \
  docker-compose-v2 \
  ufw \
  unattended-upgrades

if ! id "$deploy_user" >/dev/null 2>&1; then
  useradd --create-home --shell /bin/bash "$deploy_user"
  passwd --lock "$deploy_user"
fi

usermod -aG sudo,docker "$deploy_user"
install -d -m 0700 -o "$deploy_user" -g "$deploy_user" "/home/$deploy_user/.ssh"
touch "/home/$deploy_user/.ssh/authorized_keys"
chown "$deploy_user:$deploy_user" "/home/$deploy_user/.ssh/authorized_keys"
chmod 0600 "/home/$deploy_user/.ssh/authorized_keys"
grep -qxF "$ssh_public_key" "/home/$deploy_user/.ssh/authorized_keys" ||
  printf '%s\n' "$ssh_public_key" >>"/home/$deploy_user/.ssh/authorized_keys"

systemctl enable --now docker
systemctl enable --now unattended-upgrades

ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp
ufw allow 80/tcp
ufw --force enable

echo "Server setup complete. Log in as $deploy_user and clone the repository."
