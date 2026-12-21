"""Process runtime setup shared by every entry point (API, worker, admin commands, tests)."""

import asyncio
import sys


def configure_runtime() -> None:
    """Prepare the process before any event loop is created; safe to call more than once.

    On Windows the default ProactorEventLoop is incompatible with async psycopg
    (technical design §12 "Особенности Windows"), so the selector policy is set here,
    and only here. Other OSes keep their default policy.
    """
    if sys.platform == "win32":
        if not isinstance(asyncio.get_event_loop_policy(), asyncio.WindowsSelectorEventLoopPolicy):
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
