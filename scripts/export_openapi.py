"""Write docs/openapi.yaml and prompt JSON schemas from the server code.

Usage (from server/): uv run python ../scripts/export_openapi.py [--check]
"""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))

if __name__ == "__main__":
    sys.exit(importlib.import_module("app.contract").main())
