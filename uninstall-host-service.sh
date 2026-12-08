#!/usr/bin/env bash
# Remove the bsk bridge service installed by install-host-service.sh.
#
# It removes only what the installer created:
#   - the systemd unit bsk-bridge.service
#   - the install directory, default /opt/bsk-bridge (override BSK_INSTALL_DIR)
#   - the system user, default bsk-bridge (override BSK_SERVICE_USER)
#
# It is deliberately paranoid about the directory: an uninstaller that trusts a
# variable is one mistyped path away from deleting a home directory. A directory
# that does not contain the proxy is refused, and so is any of the obvious system
# paths.
#
# Usage:
#   sudo ./uninstall-host-service.sh [--dry-run] [--keep-files]
#
#   --dry-run      print what would happen, change nothing
#   --keep-files   stop and disable the service, keep the directory and the user
#
# A copy that came through Windows carries CRLF and dies on its first line, so
# normalise from outside: sed -i 's/\r$//' uninstall-host-service.sh

set -euo pipefail

DRY_RUN=0
KEEP_FILES=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --keep-files) KEEP_FILES=1 ;;
    *) echo "unknown argument: $arg" >&2; exit 2 ;;
  esac
done

UNIT_NAME="bsk-bridge"
INSTALL_DIR="${BSK_INSTALL_DIR:-/opt/bsk-bridge}"
SERVICE_USER="${BSK_SERVICE_USER:-bsk-bridge}"

fail() { echo "ERROR: $*" >&2; exit 1; }
say() { echo "$*"; }

# ── guards ────────────────────────────────────────────────────────────────────
case "$INSTALL_DIR" in
  /|/usr|/usr/*|/bin|/bin/*|/etc|/etc/*|/root|/root/*|/home|/home|/var|/var/*|/opt)
    fail "refusing to touch $INSTALL_DIR: that is a system path, not an install directory" ;;
esac
if [ ! -d "$INSTALL_DIR" ]; then
  fail "install directory does not exist: $INSTALL_DIR"
fi
if [ ! -f "$INSTALL_DIR/bsk-pyproxy.py" ]; then
  fail "$INSTALL_DIR does not look like a bsk-bridge install (no bsk-pyproxy.py)"
fi

if [ "$(id -u)" -ne 0 ] && [ "$DRY_RUN" -eq 0 ]; then
  fail "run as root (sudo), or pass --dry-run"
fi

# ── plan ──────────────────────────────────────────────────────────────────────
if systemctl list-unit-files "$UNIT_NAME.service" >/dev/null 2>&1 &&
   systemctl list-unit-files "$UNIT_NAME.service" | grep -q "^$UNIT_NAME.service"; then
  say "would stop and disable: $UNIT_NAME.service"
else
  say "no unit installed named $UNIT_NAME.service"
fi

if [ "$KEEP_FILES" -eq 1 ]; then
  say "would keep: $INSTALL_DIR and the user $SERVICE_USER (--keep-files)"
else
  say "would remove: $INSTALL_DIR"
  if id -u "$SERVICE_USER" >/dev/null 2>&1; then
    say "would remove: the system user $SERVICE_USER"
  else
    say "no system user named $SERVICE_USER"
  fi
fi

if [ "$DRY_RUN" -eq 1 ]; then
  say "dry run: nothing changed"
  exit 0
fi

# ── act ───────────────────────────────────────────────────────────────────────
if systemctl list-unit-files "$UNIT_NAME.service" >/dev/null 2>&1 &&
   systemctl list-unit-files "$UNIT_NAME.service" | grep -q "^$UNIT_NAME.service"; then
  systemctl stop "$UNIT_NAME" || true
  systemctl disable "$UNIT_NAME" || true
  rm -f "/etc/systemd/system/$UNIT_NAME.service"
  systemctl daemon-reload
  systemctl reset-failed "$UNIT_NAME" 2>/dev/null || true
  say "removed $UNIT_NAME.service"
fi

if [ "$KEEP_FILES" -eq 0 ]; then
  rm -rf -- "$INSTALL_DIR"
  say "removed $INSTALL_DIR"
  if id -u "$SERVICE_USER" >/dev/null 2>&1; then
    userdel "$SERVICE_USER" 2>/dev/null || say "could not delete user $SERVICE_USER (it may own files elsewhere)"
    say "removed user $SERVICE_USER"
  fi
fi

say "uninstall complete"
