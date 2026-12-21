import asyncio
import sys

from app.runtime import configure_runtime


async def test_test_event_loop_is_selector_loop() -> None:
    # On Windows this holds only thanks to configure_runtime() in conftest.py;
    # elsewhere the default loop is already a selector loop.
    assert isinstance(asyncio.get_running_loop(), asyncio.SelectorEventLoop)


def test_repeated_configure_keeps_selector_policy() -> None:
    policy_before = asyncio.get_event_loop_policy()

    configure_runtime()
    configure_runtime()

    policy_after = asyncio.get_event_loop_policy()
    if sys.platform == "win32":
        assert isinstance(policy_after, asyncio.WindowsSelectorEventLoopPolicy)
    else:
        assert policy_after is policy_before
    loop = policy_after.new_event_loop()
    try:
        assert isinstance(loop, asyncio.SelectorEventLoop)
    finally:
        loop.close()
