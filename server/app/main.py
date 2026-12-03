from fastapi import FastAPI

from app.api.errors import install_error_handlers
from app.api.routes import api_router

API_TITLE = "VoiceTodo API"
API_VERSION = "0.1.0"


def create_app() -> FastAPI:
    app = FastAPI(
        title=API_TITLE,
        version=API_VERSION,
        description="Voice organizer API. Errors follow RFC 9457 with an application `code`.",
    )
    install_error_handlers(app)
    app.include_router(api_router)
    return app


app = create_app()
