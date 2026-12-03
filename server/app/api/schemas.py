"""Request and response models of the HTTP API (§11).

Formats: moments are RFC 3339 with offset (`format: date-time`), calendar dates are
`YYYY-MM-DD` (`format: date`), identifiers are UUIDs (`format: uuid`), time zones are
IANA names.
"""

from datetime import date
from enum import StrEnum
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, Field, HttpUrl


def _check_timezone(value: str) -> str:
    # Offsets like "+03:00" are not IANA names and are rejected by ZoneInfo.
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("must be an IANA time zone name, e.g. Europe/Moscow") from exc
    return value


def _check_uuid7(value: UUID) -> UUID:
    if value.version != 7:
        raise ValueError("must be a UUIDv7")
    return value


Timezone = Annotated[
    str,
    AfterValidator(_check_timezone),
    Field(
        min_length=1,
        max_length=64,
        description="IANA time zone name.",
        examples=["Europe/Moscow"],
    ),
]
ClientId = Annotated[
    UUID,
    AfterValidator(_check_uuid7),
    Field(description="UUIDv7 created by the client; idempotency key of the source."),
]
LocalTime = Annotated[
    str,
    Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$", description="Wall-clock time `HH:MM`."),
]
Moment = Annotated[AwareDatetime, Field(description="RFC 3339 with offset.")]


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- Enums -------------------------------------------------------------------------------


class ItemKind(StrEnum):
    TASK = "task"
    SHOPPING = "shopping"
    NOTE = "note"


class TaskStatus(StrEnum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    ARCHIVED = "archived"


class SourceInputType(StrEnum):
    VOICE = "voice"
    TEXT = "text"


class SourceStatus(StrEnum):
    QUEUED = "queued"
    TRANSCRIBING = "transcribing"
    EXTRACTING = "extracting"
    READY_FOR_REVIEW = "ready_for_review"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DraftState(StrEnum):
    PROPOSED = "proposed"
    CONFIRMED = "confirmed"
    DISCARDED = "discarded"


class ReminderState(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    MISSED = "missed"
    CANCELLED = "cancelled"


# --- Health ------------------------------------------------------------------------------


class Health(ApiModel):
    status: str = Field(examples=["ok"])


class ReadinessCheck(ApiModel):
    name: str = Field(examples=["database"])
    ok: bool


class Readiness(ApiModel):
    ready: bool
    checks: list[ReadinessCheck]


# --- Auth and user -----------------------------------------------------------------------


class InviteAcceptRequest(ApiModel):
    invite_code: str = Field(min_length=1, max_length=256)
    name: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=8, max_length=256)
    timezone: Timezone


class LoginRequest(ApiModel):
    name: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class UserSettings(ApiModel):
    timezone: Timezone
    default_reminder_time: LocalTime


class UserSettingsPatch(ApiModel):
    timezone: Timezone | None = None
    default_reminder_time: LocalTime | None = None


class Me(ApiModel):
    id: UUID
    name: str
    settings: UserSettings


# --- Sources and drafts ------------------------------------------------------------------


class SourceAccepted(ApiModel):
    id: UUID = Field(description="Server identifier of the source.")
    client_id: UUID
    status: SourceStatus


class TextSourceCreate(ApiModel):
    client_id: ClientId
    recorded_at: Moment
    timezone: Timezone
    text: str = Field(min_length=1, max_length=6000)


class Draft(ApiModel):
    id: UUID
    state: DraftState
    kind: ItemKind
    title: str
    description: str | None
    category_id: UUID | None
    due_date: date | None
    due_at: Moment | None
    reminder_at: Moment | None
    source_fragment: str
    needs_review: bool
    review_reason: str | None
    item_id: UUID | None = Field(description="Item created from this draft on confirmation.")


class SourceSummary(ApiModel):
    id: UUID
    client_id: UUID
    input_type: SourceInputType
    status: SourceStatus
    recorded_at: Moment
    timezone: Timezone
    created_at: Moment
    confirmed_at: Moment | None
    error_code: str | None = Field(description="Diagnostic code of the last failed stage.")


class SourceDetail(SourceSummary):
    transcript: str | None = Field(description="Recognized or typed text.")
    audio_mime_type: str | None
    audio_duration_seconds: float | None
    drafts: list[Draft]


class SourcePage(ApiModel):
    items: list[SourceSummary]
    next_cursor: str | None


class ConfirmDraft(ApiModel):
    draft_id: UUID | None = Field(
        description="Draft the item is based on; null for an item added by the user."
    )
    kind: ItemKind
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    category_id: UUID | None = None
    due_date: date | None = None
    due_at: Moment | None = None
    reminder_at: Moment | None = None


class ConfirmRequest(ApiModel):
    """Final list of items. Proposed drafts that are not referenced are discarded."""

    items: list[ConfirmDraft]


# --- Items -------------------------------------------------------------------------------


class Reminder(ApiModel):
    id: UUID
    remind_at: Moment
    state: ReminderState
    sent_at: Moment | None


class Item(ApiModel):
    id: UUID
    kind: ItemKind
    category_id: UUID | None
    title: str
    description: str | None
    status: TaskStatus | None = Field(description="Only for tasks.")
    purchased: bool | None = Field(description="Only for shopping items.")
    due_date: date | None
    due_at: Moment | None
    reminder: Reminder | None
    source_id: UUID | None
    created_at: Moment
    updated_at: Moment


class ItemPage(ApiModel):
    items: list[Item]
    next_cursor: str | None


class ConfirmResult(ApiModel):
    source_id: UUID
    items: list[Item]


class ItemCreate(ApiModel):
    kind: ItemKind
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    category_id: UUID | None = None
    status: TaskStatus | None = None
    due_date: date | None = None
    due_at: Moment | None = None
    reminder_at: Moment | None = None


class ItemPatch(ApiModel):
    """Only fields present in the request change; `null` clears a field."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    category_id: UUID | None = None
    status: TaskStatus | None = None
    purchased: bool | None = None
    due_date: date | None = None
    due_at: Moment | None = None
    reminder_at: Moment | None = None


# --- Categories --------------------------------------------------------------------------


class Category(ApiModel):
    id: UUID
    name: str
    description: str
    position: int


class CategoryList(ApiModel):
    items: list[Category]


class CategoryCreate(ApiModel):
    name: str = Field(min_length=1, max_length=64)
    description: str = Field(default="", max_length=300)
    position: int | None = None


class CategoryPatch(ApiModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=300)
    position: int | None = None


# --- Push --------------------------------------------------------------------------------


class VapidPublicKey(ApiModel):
    public_key: str = Field(description="Application server key, base64url.")


class PushSubscriptionKeys(ApiModel):
    p256dh: str = Field(min_length=1, max_length=256)
    auth: str = Field(min_length=1, max_length=256)


class PushSubscriptionCreate(ApiModel):
    endpoint: HttpUrl
    keys: PushSubscriptionKeys


class PushSubscription(ApiModel):
    id: UUID
    created_at: Moment


# --- Export ------------------------------------------------------------------------------


class ExportSource(SourceSummary):
    transcript: str | None


class Export(ApiModel):
    exported_at: Moment
    user: Me
    categories: list[Category]
    items: list[Item]
    sources: list[ExportSource]
