from datetime import date, datetime, timedelta
import json
from pathlib import Path
import re
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from pydantic import ValidationError

from app.config import Settings, get_settings
from app.schemas import (
    CategoryLiteral,
    ExtractedTaskItem,
    PriorityLiteral,
    RawExtractedTaskItem,
    RawExtractedTasksPayload,
)
from app.services.ollama_service import OllamaService


PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "extraction_prompt.txt"

NULL_STRINGS = {
    "",
    "null",
    "none",
    "n/a",
    "na",
    "nil",
    "unassigned",
    "unknown",
    "unspecified",
    "not specified",
    "not mentioned",
    "tbd",
}

NON_PERSON_ASSIGNEES = NULL_STRINGS | {
    "i",
    "me",
    "myself",
    "we",
    "us",
    "you",
    "someone",
    "somebody",
    "anyone",
    "anybody",
    "everyone",
    "everybody",
    "all",
    "team",
    "the team",
}

WEEKDAY_INDEX = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}

CATEGORY_ALIASES: dict[str, CategoryLiteral] = {
    "assignment": "Assignment",
    "homework": "Assignment",
    "lab": "Assignment",
    "exam": "Assignment",
    "quiz": "Assignment",
    "submission": "Assignment",
    "project": "Project",
    "meeting": "Meeting",
    "call": "Meeting",
    "sync": "Meeting",
    "standup": "Meeting",
    "work": "Work",
    "office": "Work",
    "personal": "Personal",
    "other": "Other",
}

PRIORITY_ALIASES: dict[str, PriorityLiteral] = {
    "high": "High",
    "urgent": "High",
    "critical": "High",
    "important": "High",
    "medium": "Medium",
    "normal": "Medium",
    "moderate": "Medium",
    "low": "Low",
    "minor": "Low",
    "optional": "Low",
}


class TaskExtractionValidationError(Exception):
    """Raised when LLM output cannot be parsed or validated into the task schema."""


def load_system_prompt() -> str:
    """Load the dedicated extraction system prompt from disk."""
    return PROMPT_PATH.read_text(encoding="utf-8").strip()


def get_local_datetime(settings: Optional[Settings] = None) -> tuple[datetime, str]:
    """Return current datetime in the configured or OS local timezone and its label."""
    cfg = settings or get_settings()
    tz_pref = (cfg.app_timezone or "local").strip()

    if tz_pref.lower() != "local":
        try:
            tz = ZoneInfo(tz_pref)
            now = datetime.now(tz)
            return now, tz_pref
        except ZoneInfoNotFoundError:
            pass

    now = datetime.now().astimezone()
    tz_name = now.tzname() or "Local"
    offset = now.strftime("%z")
    formatted_offset = f"{offset[:3]}:{offset[3:]}" if len(offset) == 5 else offset
    return now, f"{tz_name} (UTC{formatted_offset})"


def build_calendar_context(local_dt: datetime, tz_label: str) -> str:
    """Build an explicit 7-day calendar reference so the local model resolves relative dates accurately."""
    today = local_dt.date()
    lines = [
        f"Current local date: {today.isoformat()} ({today.strftime('%A')})",
        f"Current local time: {local_dt.strftime('%H:%M')} [{tz_label}]",
        "Exact Calendar Lookup (use these exact YYYY-MM-DD dates for relative days):",
        f"- Today ({today.strftime('%A')}): {today.isoformat()}",
        f"- Tomorrow ({(today + timedelta(days=1)).strftime('%A')}): {(today + timedelta(days=1)).isoformat()}",
    ]
    for offset in range(1, 7):
        day = today + timedelta(days=offset)
        tag = " (Tomorrow)" if offset == 1 else ""
        lines.append(f"- {day.strftime('%A')}: {day.isoformat()}{tag}")
    return "\n".join(lines)


def _strip_markdown_fences(raw_text: str) -> str:
    text = raw_text.strip()
    fence_match = re.match(
        r"^```(?:json)?\s*([\s\S]*?)\s*```$",
        text,
        flags=re.IGNORECASE,
    )
    if fence_match:
        return fence_match.group(1).strip()
    return text


def _extract_balanced_json_fragment(text: str) -> Optional[str]:
    """Find the first syntactically balanced JSON object or array substring."""
    for start_idx, ch in enumerate(text):
        if ch not in "{[":
            continue
        open_char = ch
        close_char = "}" if ch == "{" else "]"
        depth = 0
        in_string = False
        escaped = False

        for idx in range(start_idx, len(text)):
            curr = text[idx]
            if in_string:
                if escaped:
                    escaped = False
                elif curr == "\\":
                    escaped = True
                elif curr == '"':
                    in_string = False
                continue

            if curr == '"':
                in_string = True
            elif curr == open_char:
                depth += 1
            elif curr == close_char:
                depth -= 1
                if depth == 0:
                    return text[start_idx : idx + 1]
    return None


def extract_json_payload(raw_text: str) -> dict:
    """Extract and parse a JSON object (or wrap a top-level list) from raw LLM output."""
    cleaned = _strip_markdown_fences(raw_text)

    parsed = None
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        fragment = _extract_balanced_json_fragment(cleaned)
        if fragment is None:
            raise ValueError("No valid JSON object could be located in model output.")
        parsed = json.loads(fragment)

    if isinstance(parsed, list):
        return {"tasks": parsed}
    if not isinstance(parsed, dict):
        raise ValueError("Extracted JSON root must be an object containing a 'tasks' list.")
    if "tasks" not in parsed:
        raise ValueError("JSON object is missing required 'tasks' key.")
    return parsed


def resolve_deadline(
    raw_deadline: Optional[str],
    current_date: date,
) -> tuple[Optional[date], Optional[str]]:
    """
    Parse an unambiguous deadline or preserve ambiguous phrasing for manual review.

    Returns (resolved_date, ambiguous_note).
    """
    if raw_deadline is None:
        return None, None

    cleaned = str(raw_deadline).strip()
    if cleaned.lower() in NULL_STRINGS:
        return None, None

    # Exact ISO date (YYYY-MM-DD) or ISO datetime prefix
    iso_match = re.match(r"^(\d{4}-\d{2}-\d{2})(?:[T\s].*)?$", cleaned)
    if iso_match:
        try:
            return date.fromisoformat(iso_match.group(1)), None
        except ValueError:
            return None, cleaned

    lowered = re.sub(r"\s+", " ", cleaned.lower())
    lowered_core = re.sub(r"^(by|before|on|due)\s+", "", lowered).strip()

    if lowered_core in {"today", "tonight", "eod", "end of day"}:
        return current_date, None
    if lowered_core == "tomorrow":
        return current_date + timedelta(days=1), None
    if lowered_core == "day after tomorrow":
        return current_date + timedelta(days=2), None

    # Unambiguous single weekday reference ("friday", "this friday", "friday evening")
    weekday_match = re.match(
        r"^(?:this\s+)?(monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
        r"(?:\s+(?:morning|afternoon|evening|night))?$",
        lowered_core,
    )
    if weekday_match:
        target_weekday = WEEKDAY_INDEX[weekday_match.group(1)]
        delta = (target_weekday - current_date.weekday()) % 7
        return current_date + timedelta(days=delta), None

    # Unambiguous named month formats (e.g., "27 Nov 2026", "Nov 27, 2026", "November 27")
    for fmt in ("%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y", "%b %d %Y", "%B %d %Y"):
        try:
            return datetime.strptime(cleaned, fmt).date(), None
        except ValueError:
            continue

    for fmt in ("%b %d", "%B %d", "%d %b", "%d %B"):
        try:
            parsed_no_year = datetime.strptime(cleaned, fmt).date()
            candidate = parsed_no_year.replace(year=current_date.year)
            if candidate < current_date - timedelta(days=7):
                candidate = parsed_no_year.replace(year=current_date.year + 1)
            return candidate, None
        except ValueError:
            continue

    # Ambiguous or non-standard deadline text: never invent a date, preserve for review
    return None, cleaned


def _normalize_assignee(raw_assignee: Optional[str]) -> Optional[str]:
    if raw_assignee is None:
        return None
    cleaned = re.sub(r"\s+", " ", str(raw_assignee)).strip()
    if cleaned.lower() in NON_PERSON_ASSIGNEES:
        return None
    return cleaned[:120]


def _normalize_priority(raw_priority: Optional[str]) -> PriorityLiteral:
    if raw_priority is None:
        return "Medium"
    key = str(raw_priority).strip().lower()
    return PRIORITY_ALIASES.get(key, "Medium")


def _normalize_category(raw_category: Optional[str]) -> CategoryLiteral:
    if raw_category is None:
        return "Other"
    key = str(raw_category).strip().lower()
    return CATEGORY_ALIASES.get(key, "Other")


def verify_deadline_against_source(
    resolved_deadline: Optional[date],
    source_text: str,
    current_date: date,
) -> tuple[Optional[date], Optional[str]]:
    """
    Validate LLM-produced deadlines against unambiguous relative date cues in source_text.

    Prevents small local models from off-by-one/off-by-week weekday mistakes or guessing
    exact dates for explicitly vague phrases like 'next week' or 'soon'.
    """
    lowered = source_text.lower()

    # Check if source contains an explicit numeric/named calendar date (if so, trust parsed date)
    has_explicit_calendar_date = bool(
        re.search(
            r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b"
            r"|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}\b",
            lowered,
        )
    )
    if has_explicit_calendar_date:
        return resolved_deadline, None

    # Check unambiguous relative phrases
    if re.search(r"\bday after tomorrow\b", lowered):
        return current_date + timedelta(days=2), None
    if re.search(r"\btomorrow\b", lowered):
        return current_date + timedelta(days=1), None
    if re.search(r"\b(?:today|tonight|end of day|eod)\b", lowered):
        return current_date, None

    # Check unambiguous single weekday (excluding 'next <weekday>' or 'next week')
    has_next_week_or_next_day = bool(
        re.search(r"\bnext\s+(?:week|month|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", lowered)
    )
    weekday_hits = re.findall(
        r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
        lowered,
    )
    if len(weekday_hits) == 1 and not has_next_week_or_next_day:
        target_wd = WEEKDAY_INDEX[weekday_hits[0]]
        if resolved_deadline is None or resolved_deadline.weekday() != target_wd:
            delta = (target_wd - current_date.weekday()) % 7
            return current_date + timedelta(days=delta), None
        return resolved_deadline, None

    # If the source only uses explicitly vague timeframes without any concrete date, do not guess
    vague_match = re.search(
        r"\b(next week|next month|soon|sometime|eventually|asap|later this month|in a few days)\b",
        lowered,
    )
    if vague_match and not weekday_hits:
        return None, vague_match.group(1)

    return resolved_deadline, None


def normalize_task_item(
    raw: RawExtractedTaskItem,
    current_date: date,
) -> Optional[ExtractedTaskItem]:
    """Validate and normalize a raw LLM task item into a strict ExtractedTaskItem."""
    title = re.sub(r"\s+", " ", raw.title).strip()
    if not title:
        return None

    description = re.sub(r"\s+", " ", raw.description or "").strip() or title
    source_text = re.sub(r"\s+", " ", raw.source_text or "").strip() or description

    resolved_deadline, ambiguous_note = resolve_deadline(raw.deadline, current_date)
    resolved_deadline, source_ambiguous_note = verify_deadline_against_source(
        resolved_deadline,
        source_text,
        current_date,
    )
    note_to_show = ambiguous_note or source_ambiguous_note
    if note_to_show and note_to_show.lower() not in description.lower():
        description = f"{description} (Ambiguous deadline: '{note_to_show}' — review needed)"

    return ExtractedTaskItem(
        title=title[:255],
        description=description,
        assigned_to=_normalize_assignee(raw.assigned_to),
        deadline=resolved_deadline,
        priority=_normalize_priority(raw.priority),
        category=_normalize_category(raw.category),
        source_text=source_text,
    )


def deduplicate_tasks(tasks: list[ExtractedTaskItem]) -> list[ExtractedTaskItem]:
    """Remove duplicate tasks while preserving order."""
    seen: set[tuple[str, str, Optional[date]]] = set()
    unique: list[ExtractedTaskItem] = []
    for task in tasks:
        key = (
            task.title.lower(),
            (task.assigned_to or "").lower(),
            task.deadline,
        )
        if key not in seen:
            seen.add(key)
            unique.append(task)
    return unique


class TaskExtractorService:
    """Coordinates prompt construction, Ollama inference, JSON validation, and repair retry."""

    def __init__(
        self,
        ollama_service: Optional[OllamaService] = None,
        settings: Optional[Settings] = None,
    ):
        self.settings = settings or get_settings()
        self.ollama = ollama_service or OllamaService(self.settings)

    def _parse_and_validate(
        self,
        raw_output: str,
        current_date: date,
    ) -> list[ExtractedTaskItem]:
        payload_dict = extract_json_payload(raw_output)
        validated = RawExtractedTasksPayload.model_validate(payload_dict)

        normalized: list[ExtractedTaskItem] = []
        for raw_item in validated.tasks:
            item = normalize_task_item(raw_item, current_date)
            if item is not None:
                normalized.append(item)

        return deduplicate_tasks(normalized)

    def extract_tasks(self, message: str) -> list[ExtractedTaskItem]:
        """Extract, validate, repair if needed, and normalize tasks from unstructured text."""
        system_prompt = load_system_prompt()
        local_dt, tz_label = get_local_datetime(self.settings)
        current_date = local_dt.date()
        calendar_context = build_calendar_context(local_dt, tz_label)

        user_prompt = (
            f"{calendar_context}\n\n"
            f"Analyze the following message(s) and return JSON only:\n"
            f"\"\"\"\n{message}\n\"\"\""
        )

        raw_response = self.ollama.chat_json(system_prompt, user_prompt)

        try:
            return self._parse_and_validate(raw_response, current_date)
        except (ValueError, json.JSONDecodeError, ValidationError) as first_error:
            # Controlled single repair attempt before surfacing a validation error
            repair_prompt = (
                f"Your previous response was invalid against the required JSON schema.\n"
                f"Validation error: {first_error}\n\n"
                f"Invalid response:\n{raw_response[:2000]}\n\n"
                f"Original message:\n\"\"\"\n{message}\n\"\"\"\n\n"
                f"{calendar_context}\n\n"
                "Return ONLY valid JSON matching {\"tasks\": [...]} with valid fields."
            )
            repaired_response = self.ollama.chat_json(system_prompt, repair_prompt)
            try:
                return self._parse_and_validate(repaired_response, current_date)
            except (ValueError, json.JSONDecodeError, ValidationError) as second_error:
                raise TaskExtractionValidationError(
                    f"Model returned invalid structured task output after retry: {second_error}"
                ) from second_error
