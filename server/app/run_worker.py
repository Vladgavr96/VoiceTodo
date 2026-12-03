"""Background worker entry point: `uv run python -m app.run_worker`.

The Procrastinate worker itself is added in stage A2; the entry point exists now so the
event loop setup has its final shape.
"""

import sys

from app.runtime import configure_event_loop


def main() -> None:
    configure_event_loop()
    sys.exit("The worker is implemented in stage A2.")


if __name__ == "__main__":
    main()
