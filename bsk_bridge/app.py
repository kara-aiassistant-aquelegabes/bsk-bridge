"""Application entry point for the bsk bridge."""

from __future__ import annotations

import sys
from typing import cast

from .config import (
    TOKEN_RE,
    ConfigError,
    build_runtime_config,
    load_app_config,
)
from .runner import BskRunner
from .server import create_server


def main() -> int:
    """Load configuration, start the server and return an exit code."""
    try:
        app_config = load_app_config()
        runtime = build_runtime_config(app_config)
    except ConfigError as exc:
        sys.stderr.write(f"ERROR: {exc}\n")
        return 1
    if not TOKEN_RE.match(runtime.token):
        sys.stderr.write(
            "ERROR: BSK_PROXY_TOKEN is required: at least 16 characters of "
            "[A-Za-z0-9_-].\n"
            f"       Set it in {runtime.env_file} or in the environment.\n"
        )
        return 1
    runner = BskRunner(runtime)
    server = create_server((runtime.bind, runtime.port), runner, runtime.token)
    address = cast(tuple[str, int], server.server_address)
    host, port = address
    print(f"listening on {host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
