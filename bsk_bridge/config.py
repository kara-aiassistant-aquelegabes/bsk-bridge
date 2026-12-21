"""Configuration loading for the bsk bridge.

Fixed limits come from config.json through one validated loader.
Deployment settings and secrets come from the process environment or
the .env file beside the launcher. The environment wins over the file,
and the file wins over the defaults.
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

TOKEN_RE: re.Pattern[str] = re.compile(r"^[A-Za-z0-9_-]{16,}$")
_KEY_RE: re.Pattern[str] = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
SETTING_KEYS: tuple[str, ...] = (
    "BSK_PROXY_TOKEN",
    "BSK_PROXY_BSK",
    "BSK_PROXY_BIND",
    "BSK_PROXY_PORT",
    "BSK_PROXY_HOME",
    "BSK_LOG_FILE",
)
_DEFAULT_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
_DEFAULT_CONFIG_FILE = Path(__file__).resolve().parent.parent / "config.json"


class ConfigError(Exception):
    """Invalid configuration for the bridge."""


@dataclass(frozen=True)
class Limits:
    """Fixed request, child-process and output limits."""

    max_body_bytes: int
    exec_timeout_seconds: int
    max_concurrent: int
    max_stdout_bytes: int
    max_stderr_bytes: int


@dataclass(frozen=True)
class AppConfig:
    """Immutable values loaded from config.json."""

    default_port: int
    default_bind: str
    limits: Limits


@dataclass(frozen=True)
class RuntimeConfig:
    """Validated deployment settings for one running bridge."""

    port: int
    bind: str
    token: str
    bsk_cmd: str
    bsk_home: str
    log_file: Path | None
    limits: Limits
    env_file: Path


def _require_int(
    raw: Mapping[str, object],
    name: str,
    low: int,
    high: int,
) -> int:
    """Read one integer from config.json and check its range."""
    value = raw.get(name)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"config.json: {name} must be an integer")
    if value < low or value > high:
        raise ConfigError(
            f"config.json: {name} must be between {low} and {high}"
        )
    return value


def load_app_config(path: Path | None = None) -> AppConfig:
    """Load and validate the fixed limits from config.json."""
    config_path = path or _DEFAULT_CONFIG_FILE
    try:
        text = config_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"cannot read {config_path}: {exc}") from exc
    try:
        loaded = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"{config_path}: invalid JSON: {exc}") from exc
    if not isinstance(loaded, dict):
        raise ConfigError(f"{config_path}: top-level value must be an object")

    raw = cast(Mapping[str, object], loaded)
    default_bind = raw.get("defaultBind")
    if not isinstance(default_bind, str) or not default_bind:
        raise ConfigError(
            "config.json: defaultBind must be a non-empty string"
        )

    limits = Limits(
        max_body_bytes=_require_int(raw, "maxBodyBytes", 1, 2**31 - 1),
        exec_timeout_seconds=_require_int(raw, "execTimeoutSeconds", 1, 3600),
        max_concurrent=_require_int(raw, "maxConcurrent", 1, 1000),
        max_stdout_bytes=_require_int(raw, "maxStdoutBytes", 1, 2**31 - 1),
        max_stderr_bytes=_require_int(raw, "maxStderrBytes", 1, 2**31 - 1),
    )
    return AppConfig(
        default_port=_require_int(raw, "defaultPort", 0, 65535),
        default_bind=default_bind,
        limits=limits,
    )


def load_env_file(path: Path) -> dict[str, str]:
    """Parse a KEY=VALUE file. Return an empty mapping when absent."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        sys.stderr.write(f"WARNING: cannot read {path}: {exc}\n")
        return values
    for lineno, line in enumerate(raw.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            sys.stderr.write(
                f"WARNING: {path}:{lineno}: ignoring line without '='\n"
            )
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if (
            len(value) >= 2
            and value[0] == value[-1]
            and value[0] in ("'", '"')
        ):
            value = value[1:-1]
        if not _KEY_RE.fullmatch(key):
            sys.stderr.write(
                f"WARNING: {path}:{lineno}: invalid key {key!r}\n"
            )
            continue
        values[key] = value
    return values


def _lookup(
    env: Mapping[str, str],
    file_values: Mapping[str, str],
    name: str,
    default: str,
) -> str:
    """Resolve one setting: non-empty environment wins over the file."""
    if name in env and env[name] != "":
        return env[name]
    return file_values.get(name, default)


def _parse_int(name: str, raw: str, low: int, high: int) -> int:
    """Parse one environment setting as an integer in range."""
    try:
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{name} must be an integer") from exc
    if value < low or value > high:
        raise ConfigError(f"{name} must be between {low} and {high}")
    return value


def build_runtime_config(
    app: AppConfig,
    env: Mapping[str, str] | None = None,
    env_file: Path | None = None,
) -> RuntimeConfig:
    """Merge defaults, .env and environment into validated settings."""
    source = os.environ if env is None else env
    if env_file is None:
        env_file = Path(source.get("BSK_ENV_FILE") or _DEFAULT_ENV_FILE)
    file_values = load_env_file(env_file)

    port = _parse_int(
        "BSK_PROXY_PORT",
        _lookup(source, file_values, "BSK_PROXY_PORT", str(app.default_port)),
        0,
        65535,
    )
    bind = _lookup(source, file_values, "BSK_PROXY_BIND", app.default_bind)
    token = _lookup(source, file_values, "BSK_PROXY_TOKEN", "").strip()
    bsk_cmd = _lookup(source, file_values, "BSK_PROXY_BSK", "").strip()
    bsk_home = _lookup(source, file_values, "BSK_PROXY_HOME", "").strip()
    log_raw = _lookup(source, file_values, "BSK_LOG_FILE", "")
    log_file = Path(log_raw).expanduser() if log_raw else None
    return RuntimeConfig(
        port=port,
        bind=bind,
        token=token,
        bsk_cmd=bsk_cmd,
        bsk_home=bsk_home,
        log_file=log_file,
        limits=app.limits,
        env_file=env_file,
    )
