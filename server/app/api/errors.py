"""RFC 9457 Problem Details with an application-level `code`.

All error codes live in `ErrorCode`; clients branch on `code`, never on `title` or `detail`.
"""

from enum import StrEnum
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

PROBLEM_MEDIA_TYPE = "application/problem+json"


class ErrorCode(StrEnum):
    NOT_IMPLEMENTED = "not_implemented"
    VALIDATION_ERROR = "validation_error"
    UNAUTHORIZED = "unauthorized"
    INVALID_CREDENTIALS = "invalid_credentials"
    INVITE_INVALID = "invite_invalid"
    FORBIDDEN_ORIGIN = "forbidden_origin"
    NOT_FOUND = "not_found"
    METHOD_NOT_ALLOWED = "method_not_allowed"
    CLIENT_ID_CONFLICT = "client_id_conflict"
    INVALID_STATE = "invalid_state"
    AUDIO_TOO_LARGE = "audio_too_large"
    AUDIO_TOO_LONG = "audio_too_long"
    UNSUPPORTED_AUDIO_FORMAT = "unsupported_audio_format"
    TEXT_TOO_LONG = "text_too_long"
    INVALID_TIMEZONE = "invalid_timezone"
    RATE_LIMITED = "rate_limited"
    INTERNAL_ERROR = "internal_error"


class InvalidParam(BaseModel):
    name: str = Field(description="Dotted path of the invalid field, e.g. `body.timezone`.")
    reason: str


class Problem(BaseModel):
    """RFC 9457 Problem Details."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "type": "about:blank",
                    "title": "Content Too Large",
                    "status": 413,
                    "code": "audio_too_large",
                }
            ]
        }
    )

    type: str = Field(default="about:blank", description="URI reference of the problem type.")
    title: str
    status: int = Field(ge=400, le=599)
    code: ErrorCode
    detail: str | None = None
    instance: str | None = None
    invalid_params: list[InvalidParam] | None = Field(
        default=None, description="Present for `validation_error`."
    )


class ProblemError(Exception):
    def __init__(self, status: int, code: ErrorCode, detail: str | None = None) -> None:
        super().__init__(detail or code.value)
        self.status = status
        self.code = code
        self.detail = detail


def problem_response(
    status: int,
    code: ErrorCode,
    detail: str | None = None,
    invalid_params: list[InvalidParam] | None = None,
) -> JSONResponse:
    problem = Problem(
        title=HTTPStatus(status).phrase,
        status=status,
        code=code,
        detail=detail,
        invalid_params=invalid_params,
    )
    return JSONResponse(
        problem.model_dump(mode="json", exclude_none=True),
        status_code=status,
        media_type=PROBLEM_MEDIA_TYPE,
    )


def problem_responses(*statuses: int) -> dict[int | str, dict[str, Any]]:
    """OpenAPI `responses` entries documenting Problem Details for the given statuses."""
    return {
        status: {
            "model": Problem,
            "description": HTTPStatus(status).phrase,
            "content": {PROBLEM_MEDIA_TYPE: {"schema": {"$ref": "#/components/schemas/Problem"}}},
        }
        for status in statuses
    }


_STATUS_CODES: dict[int, ErrorCode] = {
    401: ErrorCode.UNAUTHORIZED,
    404: ErrorCode.NOT_FOUND,
    405: ErrorCode.METHOD_NOT_ALLOWED,
    501: ErrorCode.NOT_IMPLEMENTED,
}


async def _problem_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, ProblemError)
    return problem_response(exc.status, exc.code, exc.detail)


async def _http_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    code = _STATUS_CODES.get(exc.status_code, ErrorCode.INTERNAL_ERROR)
    return problem_response(exc.status_code, code)


async def _validation_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    params = [
        InvalidParam(name=".".join(str(part) for part in err["loc"]), reason=err["msg"])
        for err in exc.errors()
    ]
    return problem_response(422, ErrorCode.VALIDATION_ERROR, invalid_params=params)


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ProblemError, _problem_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_error_handler)
