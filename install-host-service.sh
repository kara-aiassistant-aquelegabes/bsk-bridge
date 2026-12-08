#!/usr/bin/env bash
# Install the bsk bridge as a systemd service on the host that owns the browser.
#
# What belongs to the HOST (this script):
#   - a system user able to execute the bsk binary
#   - an .env with the token and the bsk path
#   - a systemd unit that survives a reboot
#
# What belongs to the CALLING side (see docs/AGENT-SETUP.md):
#   - BSK_BRIDGE_URL and the same token
#
# This script never guesses a path, an address or a token. Anything it cannot
# read from its arguments or its environment it refuses to install.
#
# Usage:
#   sudo BSK_PROXY_TOKEN=... BSK_PROXY_BSK=/path/to/bsk \
#     ./install-host-service.sh [--dry-run]
#
# The copy that runs must have Unix line endings. A file copied from Windows
# arrives with CRLF, and bash fails on the first line before running any guard
# inside it, so normalise from outside: `sed -i 's/\r$//' install-host-service.sh`.

set -euo pipefail

DRY_RUN=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    *) echo "unknown argument: $arg" >&2; exit 2 ;;
  esac
done

UNIT_NAME="bsk-bridge"
INSTALL_DIR="${BSK_INSTALL_DIR:-/opt/bsk-bridge}"
SERVICE_USER="${BSK_SERVICE_USER:-bsk-bridge}"
LISTEN_PORT="${BSK_PROXY_PORT:-5280}"
LISTEN_BIND="${BSK_PROXY_BIND:-127.0.0.1}"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

fail() { echo "ERROR: $*" >&2; exit 1; }

# ── preconditions ─────────────────────────────────────────────────────────────
if [ -z "${BSK_PROXY_TOKEN:-}" ] || [ "${#BSK_PROXY_TOKEN}" -lt 16 ]; then
  fail "BSK_PROXY_TOKEN is required: at least 16 characters of [A-Za-z0-9_-].
       Generate one with: openssl rand -hex 32"
fi
if [ -z "${BSK_PROXY_BSK:-}" ]; then
  fail "BSK_PROXY_BSK is required: the absolute path to the bsk binary.
       Find it with: command -v bsk   (or the full .exe path on Windows/WSL)"
fi
if [ ! -x "$BSK_PROXY_BSK" ]; then
  fail "BSK_PROXY_BSK does not point at an executable: $BSK_PROXY_BSK"
fi
if [ "$(id -u)" -ne 0 ] && [ "$DRY_RUN" -eq 0 ]; then
  fail "run as root (sudo), or pass --dry-run to check the inputs only"
fi
command -v python3 >/dev/null 2>&1 || fail "python3 is required on the host"

echo "install dir : $INSTALL_DIR"
echo "service user: $SERVICE_USER"
echo "listen      : $LISTEN_BIND:$LISTEN_PORT"
echo "bsk binary  : $BSK_PROXY_BSK"

if [ "$DRY_RUN" -eq 1 ]; then
  echo "dry run: inputs accepted, nothing written"
  exit 0
fi

# ── user ──────────────────────────────────────────────────────────────────────
if ! id -u "$SERVICE_USER" >/dev/null 2>&1; then
  useradd --system --no-create-home --shell /usr/sbin/nologin "$SERVICE_USER"
  echo "created system user $SERVICE_USER"
fi

# ── files ─────────────────────────────────────────────────────────────────────
install -d -m 0755 "$INSTALL_DIR"
install -m 0755 "$SRC_DIR/bsk-pyproxy.py" "$INSTALL_DIR/bsk-pyproxy.py"

umask 077
cat > "$INSTALL_DIR/.env" <<EOF
BSK_PROXY_TOKEN=$BSK_PROXY_TOKEN
BSK_PROXY_PORT=$LISTEN_PORT
BSK_PROXY_BIND=$LISTEN_BIND
BSK_PROXY_BSK=$BSK_PROXY_BSK
EOF
chmod 600 "$INSTALL_DIR/.env"

# The audit log lives beside the code, so the service user must own both.
chown -R "$SERVICE_USER:$SERVICE_USER" "$INSTALL_DIR"
echo "wrote $INSTALL_DIR/.env (mode 600)"

# ── unit ──────────────────────────────────────────────────────────────────────
cat > "/etc/systemd/system/${UNIT_NAME}.service" <<EOF
[Unit]
Description=bsk bridge: HTTP access to the BrowserSkill CLI
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$SERVICE_USER
Group=$SERVICE_USER
WorkingDirectory=$INSTALL_DIR
ExecStart=$(command -v python3) $INSTALL_DIR/bsk-pyproxy.py
Restart=on-failure
RestartSec=10s
NoNewPrivileges=yes
PrivateTmp=yes

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now "$UNIT_NAME"
echo "service $UNIT_NAME enabled and started"

# ── verify ────────────────────────────────────────────────────────────────────
for _ in $(seq 1 20); do
  if python3 - "$LISTEN_BIND" "$LISTEN_PORT" <<'PY'
import json, sys, urllib.request
host, port = sys.argv[1], sys.argv[2]
if host in ("0.0.0.0", "::"):
    host = "127.0.0.1"
with urllib.request.urlopen(f"http://{host}:{port}/health", timeout=2) as r:
    body = json.load(r)
    print("health:", body)
    sys.exit(0 if body.get("status") == "ok" else 1)
PY
  then
    echo "install complete"
    echo
    echo "Next, on the CALLING side, point your agent at this host:"
    echo "  BSK_BRIDGE_URL=http://<this-host>:$LISTEN_PORT"
    echo "  BSK_BRIDGE_TOKEN=<the token you just set>"
    exit 0
  fi
  sleep 1
done

fail "the service started but /health never answered on $LISTEN_BIND:$LISTEN_PORT
       Check: journalctl -u $UNIT_NAME -n 50"
