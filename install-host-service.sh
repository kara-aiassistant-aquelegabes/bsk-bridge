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
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

fail() { echo "ERROR: $*" >&2; exit 1; }

# ── configuration source ──────────────────────────────────────────────────────
# The settings may come from an exported variable or from a .env file, so the
# operator can fill one file and run the installer without repeating every value
# on the command line. Precedence matches the proxy: the environment wins over
# the file, which wins over the default.
#
# A file is read only when it exists, and a value already exported is never
# overwritten.
ENV_FILE="${BSK_ENV_FILE:-$SRC_DIR/.env}"
load_env_file() {
  [ -f "$1" ] || return 0
  local line key value
  while IFS= read -r line || [ -n "$line" ]; do
    # A copy that came through Windows carries CRLF; strip it per line.
    line="${line%$'\r'}"
    case "$line" in ''|'#'*) continue ;; esac
    case "$line" in *=*) ;; *) continue ;; esac
    key="${line%%=*}"
    value="${line#*=}"
    key="$(printf '%s' "$key" | tr -d '[:space:]')"
    case "$key" in ''|*[!A-Za-z0-9_]*) continue ;; esac
    # Strip one layer of surrounding quotes.
    case "$value" in
      \"*\") value="${value#\"}"; value="${value%\"}" ;;
      \'*\') value="${value#\'}"; value="${value%\'}" ;;
    esac
    # An exported value wins.
    if [ -z "$(eval "printf '%s' \"\${$key:-}\"")" ]; then
      export "$key=$value"
    fi
  done < "$1"
}
load_env_file "$ENV_FILE"

LISTEN_PORT="${BSK_PROXY_PORT:-5280}"
LISTEN_BIND="${BSK_PROXY_BIND:-127.0.0.1}"

# ── preconditions ─────────────────────────────────────────────────────────────
if [ -z "${BSK_PROXY_TOKEN:-}" ] || [ "${#BSK_PROXY_TOKEN}" -lt 16 ]; then
  fail "BSK_PROXY_TOKEN is required: at least 16 characters of [A-Za-z0-9_-].
       Set it in $ENV_FILE, or export it.
       Generate one with: openssl rand -hex 32"
fi
if [ -z "${BSK_PROXY_BSK:-}" ]; then
  fail "BSK_PROXY_BSK is required: the absolute path to the bsk binary.
       Set it in $ENV_FILE, or export it.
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
install -d -m 0755 "$INSTALL_DIR/bsk_bridge"
install -m 0644 "$SRC_DIR/bsk_bridge/"*.py "$INSTALL_DIR/bsk_bridge/"
install -m 0644 "$SRC_DIR/config.json" "$INSTALL_DIR/config.json"

umask 077

# The installed .env is the source of truth for the service, so every setting the
# operator put in theirs is carried over, not just the four this script knows.
# Overwriting the file with a fixed list is what silently dropped
# BSK_PROXY_BROWSER and BSK_LOG_FILE on an upgrade.
INSTALLED_ENV="$INSTALL_DIR/.env"
EMIT_KEYS="BSK_PROXY_TOKEN BSK_PROXY_BSK BSK_PROXY_BIND BSK_PROXY_PORT BSK_PROXY_HOME BSK_LOG_FILE BSK_PROXY_BROWSER"

: > "$INSTALLED_ENV"
for key in $EMIT_KEYS; do
  value="$(eval "printf '%s' \"\${$key:-}\"")"
  [ -n "$value" ] && printf '%s=%s\n' "$key" "$value" >> "$INSTALLED_ENV"
done

# Anything else the operator had in the source .env is preserved verbatim.
if [ -f "$ENV_FILE" ] && [ "$ENV_FILE" != "$INSTALLED_ENV" ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%$'\r'}"
    case "$line" in ''|'#'*) continue ;; esac
    case "$line" in *=*) ;; *) continue ;; esac
    key="${line%%=*}"
    key="$(printf '%s' "$key" | tr -d '[:space:]')"
    case " $EMIT_KEYS " in *" $key "*) continue ;; esac
    printf '%s\n' "$line" >> "$INSTALLED_ENV"
  done < "$ENV_FILE"
fi

chmod 600 "$INSTALLED_ENV"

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
# A wildcard bind has to be probed through loopback, and so does any address this
# host cannot reach itself: measuring the bind address directly is what produced a
# ConnectionRefused traceback after a successful install on a host bound to a
# private overlay address. Try the configured address first, then loopback.
PROBE_OUT="$(mktemp)"
trap 'rm -f "$PROBE_OUT"' EXIT

for _ in $(seq 1 20); do
  if python3 - "$LISTEN_BIND" "$LISTEN_PORT" >"$PROBE_OUT" 2>&1 <<'PY'
import json, sys, urllib.error, urllib.request
bind, port = sys.argv[1], sys.argv[2]
candidates = [bind] if bind not in ("0.0.0.0", "::", "") else []
candidates += ["127.0.0.1", "[::1]"]
for host in candidates:
    try:
        with urllib.request.urlopen(f"http://{host}:{port}/health", timeout=2) as r:
            body = json.load(r)
    except (urllib.error.URLError, OSError):
        continue
    if body.get("status") == "ok":
        print("health:", body, "(probed", host + ")")
        sys.exit(0)
sys.exit(1)
PY
  then
    echo "install complete"
    cat "$PROBE_OUT"
    echo
    echo "Next, on the CALLING side, point your agent at this host:"
    echo "  BSK_BRIDGE_URL=http://<this-host>:$LISTEN_PORT"
    echo "  BSK_BRIDGE_TOKEN=<the token you just set>"
    exit 0
  fi
  sleep 1
done

fail "the service started but /health never answered on $LISTEN_BIND:$LISTEN_PORT
       Last probe output:
$(cat "$PROBE_OUT")
       Check: journalctl -u $UNIT_NAME -n 50"
