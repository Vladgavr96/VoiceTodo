"""HTTP routes of §11.

Draft contract (stage A0): apart from health, every route is a stub answering `501`
with code `not_implemented`. Implementations replace the stubs in stages A2-A5.
"""

from typing import Annotated, Any, NoReturn
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from fastapi.security import APIKeyCookie

from app.api import schemas as s
from app.api.errors import ErrorCode, ProblemError, problem_responses
from app.settings import get_settings

# auto_error=False: the scheme documents the cookie in OpenAPI; the session check itself
# (401 on a missing or revoked session) is implemented in stage A2.
session_cookie = APIKeyCookie(
    name=get_settings().session_cookie_name,
    scheme_name="session",
    description="HttpOnly session cookie.",
    auto_error=False,
)
SessionToken = Annotated[str | None, Depends(session_cookie)]

AUDIO_MEDIA_TYPES = ("audio/webm", "audio/mp4")
PageLimit = Annotated[int, Query(ge=1, le=200)]
PageCursor = Annotated[
    str | None, Query(max_length=200, description="Opaque cursor from `next_cursor`.")
]

# Every route may fail with these.
_COMMON = (422, 501)
_SESSION = (401, 404, *_COMMON)  # 404 also hides objects of other users
_MUTATION = (401, 403, 404, *_COMMON)  # 403: wrong Origin


def _not_implemented() -> NoReturn:
    raise ProblemError(status.HTTP_501_NOT_IMPLEMENTED, ErrorCode.NOT_IMPLEMENTED)


Responses = dict[int | str, dict[str, Any]]


def _errors(*statuses: int, extra: Responses | None = None) -> Responses:
    return (extra or {}) | problem_responses(*sorted(set(statuses)))


# --- Health ------------------------------------------------------------------------------

health_router = APIRouter(tags=["health"])


@health_router.get("/health", operation_id="getHealth")
async def get_health() -> s.Health:
    return s.Health(status="ok")


@health_router.get(
    "/readiness",
    operation_id="getReadiness",
    responses=_errors(
        *_COMMON,
        extra={503: {"model": s.Readiness, "description": "A dependency is not ready"}},
    ),
)
async def get_readiness() -> s.Readiness:
    _not_implemented()


# --- Auth and user -----------------------------------------------------------------------

auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post(
    "/invites/accept",
    operation_id="acceptInvite",
    status_code=status.HTTP_201_CREATED,
    responses=_errors(400, 403, *_COMMON),
)
async def accept_invite(body: s.InviteAcceptRequest) -> s.Me:
    _not_implemented()


@auth_router.post("/login", operation_id="login", responses=_errors(401, 403, 429, *_COMMON))
async def login(body: s.LoginRequest) -> s.Me:
    _not_implemented()


@auth_router.post(
    "/logout",
    operation_id="logout",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_errors(401, 403, *_COMMON),
)
async def logout(session: SessionToken) -> Response:
    _not_implemented()


me_router = APIRouter(prefix="/me", tags=["me"])


@me_router.get("", operation_id="getMe", responses=_errors(*_SESSION))
async def get_me(session: SessionToken) -> s.Me:
    _not_implemented()


@me_router.patch("/settings", operation_id="updateSettings", responses=_errors(*_MUTATION))
async def update_settings(session: SessionToken, body: s.UserSettingsPatch) -> s.Me:
    _not_implemented()


# --- Sources -----------------------------------------------------------------------------

sources_router = APIRouter(prefix="/sources", tags=["sources"])

_ACCEPTED_RESPONSES: Responses = {
    200: {"model": s.SourceAccepted, "description": "Same client_id and content already accepted"},
    202: {"model": s.SourceAccepted, "description": "Accepted and queued"},
}


@sources_router.post(
    "/voice",
    operation_id="createVoiceSource",
    status_code=status.HTTP_202_ACCEPTED,
    responses=_errors(409, 413, 415, 429, *_MUTATION, extra=_ACCEPTED_RESPONSES),
)
async def create_voice_source(
    session: SessionToken,
    client_id: Annotated[s.ClientId, Form()],
    recorded_at: Annotated[s.Moment, Form()],
    timezone: Annotated[s.Timezone, Form()],
    file: Annotated[UploadFile, File(description="audio/webm (Opus) or audio/mp4 (AAC)")],
) -> s.SourceAccepted:
    _not_implemented()


@sources_router.post(
    "/text",
    operation_id="createTextSource",
    status_code=status.HTTP_202_ACCEPTED,
    responses=_errors(409, 429, *_MUTATION, extra=_ACCEPTED_RESPONSES),
)
async def create_text_source(session: SessionToken, body: s.TextSourceCreate) -> s.SourceAccepted:
    _not_implemented()


@sources_router.get("", operation_id="listSources", responses=_errors(*_SESSION))
async def list_sources(
    session: SessionToken,
    limit: PageLimit = 50,
    cursor: PageCursor = None,
) -> s.SourcePage:
    _not_implemented()


@sources_router.get("/{source_id}", operation_id="getSource", responses=_errors(*_SESSION))
async def get_source(session: SessionToken, source_id: UUID) -> s.SourceDetail:
    _not_implemented()


@sources_router.get(
    "/{source_id}/audio",
    operation_id="getSourceAudio",
    response_class=Response,
    responses=_errors(
        *_SESSION,
        extra={
            200: {
                "description": "Original audio",
                "content": {
                    media_type: {"schema": {"type": "string", "format": "binary"}}
                    for media_type in AUDIO_MEDIA_TYPES
                },
            }
        },
    ),
)
async def get_source_audio(session: SessionToken, source_id: UUID) -> Response:
    _not_implemented()


@sources_router.post(
    "/{source_id}/retry",
    operation_id="retrySource",
    status_code=status.HTTP_202_ACCEPTED,
    responses=_errors(409, *_MUTATION),
)
async def retry_source(session: SessionToken, source_id: UUID) -> s.SourceSummary:
    _not_implemented()


@sources_router.post(
    "/{source_id}/confirm",
    operation_id="confirmSource",
    responses=_errors(409, *_MUTATION),
)
async def confirm_source(
    session: SessionToken, source_id: UUID, body: s.ConfirmRequest
) -> s.ConfirmResult:
    _not_implemented()


# --- Items -------------------------------------------------------------------------------

items_router = APIRouter(prefix="/items", tags=["items"])


@items_router.get("", operation_id="listItems", responses=_errors(*_SESSION))
async def list_items(
    session: SessionToken,
    kind: s.ItemKind | None = None,
    category_id: UUID | None = None,
    uncategorized: Annotated[bool, Query(description="Only items without a category.")] = False,
    item_status: Annotated[s.TaskStatus | None, Query(alias="status")] = None,
    limit: PageLimit = 50,
    cursor: PageCursor = None,
) -> s.ItemPage:
    _not_implemented()


@items_router.post(
    "",
    operation_id="createItem",
    status_code=status.HTTP_201_CREATED,
    responses=_errors(*_MUTATION),
)
async def create_item(session: SessionToken, body: s.ItemCreate) -> s.Item:
    _not_implemented()


@items_router.patch("/{item_id}", operation_id="updateItem", responses=_errors(*_MUTATION))
async def update_item(session: SessionToken, item_id: UUID, body: s.ItemPatch) -> s.Item:
    _not_implemented()


@items_router.delete(
    "/{item_id}",
    operation_id="deleteItem",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_errors(*_MUTATION),
)
async def delete_item(session: SessionToken, item_id: UUID) -> Response:
    _not_implemented()


# --- Categories --------------------------------------------------------------------------

categories_router = APIRouter(prefix="/categories", tags=["categories"])


@categories_router.get("", operation_id="listCategories", responses=_errors(*_SESSION))
async def list_categories(session: SessionToken) -> s.CategoryList:
    _not_implemented()


@categories_router.post(
    "",
    operation_id="createCategory",
    status_code=status.HTTP_201_CREATED,
    responses=_errors(409, *_MUTATION),
)
async def create_category(session: SessionToken, body: s.CategoryCreate) -> s.Category:
    _not_implemented()


@categories_router.patch(
    "/{category_id}", operation_id="updateCategory", responses=_errors(409, *_MUTATION)
)
async def update_category(
    session: SessionToken, category_id: UUID, body: s.CategoryPatch
) -> s.Category:
    _not_implemented()


# --- Push --------------------------------------------------------------------------------

push_router = APIRouter(prefix="/push", tags=["push"])


@push_router.get(
    "/vapid-public-key", operation_id="getVapidPublicKey", responses=_errors(*_SESSION)
)
async def get_vapid_public_key(session: SessionToken) -> s.VapidPublicKey:
    _not_implemented()


@push_router.post(
    "/subscriptions",
    operation_id="createPushSubscription",
    status_code=status.HTTP_201_CREATED,
    responses=_errors(*_MUTATION),
)
async def create_push_subscription(
    session: SessionToken, body: s.PushSubscriptionCreate
) -> s.PushSubscription:
    _not_implemented()


@push_router.delete(
    "/subscriptions/{subscription_id}",
    operation_id="deletePushSubscription",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_errors(*_MUTATION),
)
async def delete_push_subscription(session: SessionToken, subscription_id: UUID) -> Response:
    _not_implemented()


# --- Export ------------------------------------------------------------------------------

export_router = APIRouter(tags=["export"])


@export_router.get("/export", operation_id="exportData", responses=_errors(*_SESSION))
async def export_data(session: SessionToken) -> s.Export:
    _not_implemented()


api_router = APIRouter(prefix="/api")
for _router in (
    health_router,
    auth_router,
    me_router,
    sources_router,
    items_router,
    categories_router,
    push_router,
    export_router,
):
    api_router.include_router(_router)
