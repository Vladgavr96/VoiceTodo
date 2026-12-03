"""Process-wide runtime setup shared by every entry point (API, worker, tests)."""

import asyncio
import sys


def configure_event_loop() -> None:
    """Use the selector event loop on Windows.

    Async psycopg cannot work with the default ProactorEventLoop on Windows, so every
    entry point must call this before any event loop is created. This is the only
    place where the policy is set.
    """
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
