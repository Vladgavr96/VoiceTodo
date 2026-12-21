"""API entry point: `python -m app` runs one Uvicorn process (no reload, no workers)."""

import copy
from typing import Any

import uvicorn
from uvicorn.config import LOGGING_CONFIG

from app.main import create_app
from app.runtime import configure_runtime
from app.settings import get_settings


def _log_config() -> dict[str, Any]:
    # Uvicorn's default config only wires its own loggers; route the "app" loggers
    # to the same stderr handler so application INFO lines are visible.
    config = copy.deepcopy(LOGGING_CONFIG)
    config["loggers"]["app"] = {"handlers": ["default"], "level": "INFO", "propagate": False}
    return config


def main() -> None:
    configure_runtime()
    settings = get_settings()
    config = uvicorn.Config(
        create_app(),
        host=settings.api_host,
        port=settings.api_port,
        # "none": asyncio.run() creates the loop through the policy set by
        # configure_runtime(). With "auto"/"asyncio" Uvicorn 0.58 picks
        # ProactorEventLoop on Windows itself and ignores the policy.
        loop="none",
        log_config=_log_config(),
    )
    uvicorn.Server(config).run()


if __name__ == "__main__":
    main()
