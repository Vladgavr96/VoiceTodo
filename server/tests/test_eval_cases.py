"""Structure checks of the eval set (eval/cases/*.json).

The eval set is data for the model runs (stage A1) and for the fake pipeline; these
tests only guard its format and internal consistency, not model quality.
"""

import re
from datetime import date, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Annotated
from zoneinfo import ZoneInfo

import pytest
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.prompts.v1.contract import DraftKind
from app.settings import SERVER_DIR

EVAL_DIR = SERVER_DIR.parent / "eval"
CASES_DIR = EVAL_DIR / "cases"
CASE_FILE = re.compile(r"^(\d{3})-[a-z0-9]+(-[a-z0-9]+)*\.json$")
DATE_TABLE_DAYS = 14

# §8: the default category template of a new user.
DEFAULT_CATEGORIES = ["Быт", "Работа", "Здоровье", "Финансы", "Семья и личное", "Идеи"]

LocalDateTime = Annotated[str, Field(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$")]


class Tag(StrEnum):
    MULTI_ACTION = "multi_action"
    SHOPPING = "shopping"
    IDEA = "idea"
    CORRECTION = "correction"
    RELATIVE_DATE = "relative_date"
    WEEKDAY = "weekday"
    REMINDER_WITH_TIME = "reminder_with_time"
    REMINDER_WITHOUT_TIME = "reminder_without_time"
    MIXED_LANGUAGE = "mixed_language"
    NOISE = "noise"
    EMPTY = "empty"
    DAY_CHANGE = "day_change"
    AMBIGUOUS_CATEGORY = "ambiguous_category"
    AMBIGUOUS_DATE = "ambiguous_date"
    AMBIGUOUS_TIME = "ambiguous_time"
    DUE_WITHOUT_REMINDER = "due_without_reminder"
    EDIT_REQUEST = "edit_request"
    INJECTION = "injection"
    TIMEZONE = "timezone"


# §16 / A0 step 8: every one of these must be covered by at least one case.
REQUIRED_TAGS = {
    Tag.MULTI_ACTION,
    Tag.SHOPPING,
    Tag.IDEA,
    Tag.CORRECTION,
    Tag.RELATIVE_DATE,
    Tag.REMINDER_WITH_TIME,
    Tag.REMINDER_WITHOUT_TIME,
    Tag.MIXED_LANGUAGE,
    Tag.NOISE,
    Tag.EMPTY,
    Tag.DAY_CHANGE,
}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ExpectedDraft(Strict):
    kind: DraftKind
    title_hint: str = Field(min_length=1)
    category: str | None
    due_date: date | None
    due_at: LocalDateTime | None
    reminder_at: LocalDateTime | None
    needs_review: bool


class Expected(Strict):
    drafts: list[ExpectedDraft]


class EvalCase(Strict):
    id: str
    description: str = Field(min_length=1)
    tags: list[Tag] = Field(min_length=1)
    text: str
    recorded_at: AwareDatetime
    sent_at: AwareDatetime | None
    timezone: str
    categories: list[str] = Field(min_length=1)
    expected: Expected


def _load_cases() -> list[tuple[Path, EvalCase]]:
    return [
        (path, EvalCase.model_validate_json(path.read_text(encoding="utf-8")))
        for path in sorted(CASES_DIR.glob("*.json"))
    ]


CASES = _load_cases()


def test_case_count() -> None:
    assert 25 <= len(CASES) <= 40


def test_required_situations_are_covered() -> None:
    covered = {tag for _, case in CASES for tag in case.tags}

    assert covered >= REQUIRED_TAGS, REQUIRED_TAGS - covered


def test_ids_are_unique_and_match_file_names() -> None:
    numbers = []
    for path, case in CASES:
        match = CASE_FILE.match(path.name)
        assert match, path.name
        assert case.id == path.stem
        numbers.append(match.group(1))

    assert len(numbers) == len(set(numbers))


@pytest.mark.parametrize(("path", "case"), CASES, ids=[p.stem for p, _ in CASES])
def test_case_is_consistent(path: Path, case: EvalCase) -> None:
    zone = ZoneInfo(case.timezone)
    local_recorded = case.recorded_at.astimezone(zone)
    assert case.recorded_at.utcoffset() == local_recorded.utcoffset(), "offset != timezone"
    first_day = local_recorded.date()
    last_day = first_day + timedelta(days=DATE_TABLE_DAYS - 1)

    if case.sent_at is not None:
        assert case.sent_at > case.recorded_at
    if Tag.DAY_CHANGE in case.tags:
        assert case.sent_at is not None
        assert case.sent_at.astimezone(zone).date() > first_day

    assert set(case.categories) <= set(DEFAULT_CATEGORIES)
    if Tag.EMPTY in case.tags:
        assert case.expected.drafts == []

    for draft in case.expected.drafts:
        assert draft.category is None or draft.category in case.categories
        assert not (draft.due_date and draft.due_at), "due_date and due_at are exclusive"
        for moment in (draft.due_at, draft.reminder_at):
            if moment is not None:
                local = datetime.fromisoformat(moment).replace(tzinfo=zone)
                assert local >= local_recorded, f"{moment} is before the recording"
                assert local.date() <= last_day, f"{moment} is outside the date table"
        if draft.due_date is not None:
            assert first_day <= draft.due_date <= last_day
        if draft.kind is DraftKind.NOTE:
            assert draft.reminder_at is None
