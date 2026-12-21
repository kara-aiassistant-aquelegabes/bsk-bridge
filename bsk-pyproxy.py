#!/usr/bin/env python3
"""Entrypoint for the bsk HTTP bridge.

Configuration lives in ``config.json`` and ``.env`` beside this file.
See the repository README for host setup and the command allowlist.
"""

import sys

from bsk_bridge.app import main

if __name__ == "__main__":
    sys.exit(main())
