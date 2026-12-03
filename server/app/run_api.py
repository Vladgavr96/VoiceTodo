"""API entry point: `uv run python -m app.run_api`."""

import uvicorn

from app.runtime import configure_event_loop


def main() -> None:
    configure_event_loop()
    # loop="none" makes uvicorn honour the event loop policy set above; its own default
    # on Windows is the ProactorEventLoop, which async psycopg cannot use.
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, loop="none")


if __name__ == "__main__":
    main()
