#!/usr/bin/env bash
set -euo pipefail

if ! command -v sudo >/dev/null 2>&1; then
    echo "sudo is required." >&2
    exit 1
fi

sudo apt-get update
sudo apt-get install -y softhsm2 opensc python3-pkcs11 python3-cryptography

ensure_service_user() {
    user_name="$1"
    group_name="$2"
    if ! getent group "$group_name" >/dev/null; then
        sudo groupadd --system "$group_name"
    fi
    if ! id "$user_name" >/dev/null 2>&1; then
        sudo useradd --system --gid "$group_name" --home-dir "/var/lib/$user_name" \
            --create-home --shell /usr/sbin/nologin "$user_name"
    fi
}

ensure_service_user chdc-api chdc-api
ensure_service_user chdc-expiry chdc-expiry
ensure_service_user chdc-broker chdc-broker

token_dir=/var/lib/chdc-broker/softhsm-tokens
config_file=/var/lib/chdc-broker/softhsm2.conf
sudo install -d -o chdc-broker -g chdc-broker -m 0700 "$token_dir"
printf 'directories.tokendir = %s\nobjectstore.backend = file\nlog.level = ERROR\n' \
    "$token_dir" | sudo tee "$config_file" >/dev/null
sudo chown chdc-broker:chdc-broker "$config_file"
sudo chmod 0600 "$config_file"

if [ -z "${SOFTHSM_SO_PIN:-}" ]; then
    read -r -s -p "SoftHSM security officer PIN: " SOFTHSM_SO_PIN
    printf '\n'
fi
if [ -z "${SOFTHSM_USER_PIN:-}" ]; then
    read -r -s -p "SoftHSM token user PIN: " SOFTHSM_USER_PIN
    printf '\n'
fi

if ! sudo -u chdc-broker env SOFTHSM2_CONF="$config_file" \
    softhsm2-util --show-slots | grep -q 'Token label: chdc-m3-dev'; then
    sudo -u chdc-broker env SOFTHSM2_CONF="$config_file" \
        softhsm2-util --init-token --free --label chdc-m3-dev \
        --so-pin "$SOFTHSM_SO_PIN" --pin "$SOFTHSM_USER_PIN"
fi

module=/usr/lib/softhsm/libsofthsm2.so
mechanisms=$(sudo -u chdc-broker env SOFTHSM2_CONF="$config_file" \
    pkcs11-tool --module "$module" -M)
printf '%s\n' "$mechanisms" | grep -F 'ECDH1-DERIVE'
