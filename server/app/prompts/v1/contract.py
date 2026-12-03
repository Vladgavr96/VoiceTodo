"""Model answer contract v1 (§8).

Dates are not computed by the model: `due_date` and the date part of `due_at` /
`reminder_at` must be copied from the date table in the prompt. Times are local wall
time in the recording's time zone without an offset; the server attaches the zone,
validates the result and stores `timestamptz`. Application rules (date in table, not in
the past, time present in `source_fragment`, category from the user's list) are checked
by the server, not by this schema.
"""

from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

LocalDate = Annotated[
    str,
    Field(pattern=r"^\d{4}-\d{2}-\d{2}$", description="YYYY-MM-DD from the date table."),
]
LocalDateTime = Annotated[
    str,
    Field(
        pattern=r"^\d{4}-\d{2}-\d{2}T([01]\d|2[0-3]):[0-5]\d$",
        description="YYYY-MM-DDTHH:MM, local time of the recording; date from the table.",
    ),
]


class DraftKind(StrEnum):
    TASK = "task"
    SHOPPING = "shopping"
    NOTE = "note"


class ModelDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: DraftKind
    title: str = Field(min_length=1, max_length=200, description="Short clear title.")
    description: str | None = Field(
        max_length=1000, description="Extra details from the message only; null if none."
    )
    category_id: str | None = Field(
        description="Id of one of the given categories, or null when unclear."
    )
    due_date: LocalDate | None = Field(description="Due calendar date without time.")
    due_at: LocalDateTime | None = Field(description="Due moment, only if a time was said.")
    reminder_at: LocalDateTime | None = Field(description="Reminder moment.")
    source_fragment: str = Field(
        min_length=1, max_length=1000, description="Exact fragment of the transcript."
    )
    needs_review: bool
    review_reason: str | None = Field(max_length=300, description="Why review is needed.")


class ModelResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    drafts: list[ModelDraft] = Field(max_length=20)
