"""Pure helpers for turning Classroom API objects into readable data.

Kept free of network calls so they are easy to test.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

# Classroom submission states, in words a student would use.
SUBMISSION_STATES = {
    "NEW": "not started",
    "CREATED": "not turned in",
    "RECLAIMED_BY_STUDENT": "unsubmitted",
    "TURNED_IN": "turned in",
    "RETURNED": "graded / returned",
}


def due_datetime(work: dict) -> datetime | None:
    """Combine Classroom's dueDate + dueTime (both UTC) into one aware datetime.

    Classroom omits dueTime for "due by end of day"; we use 23:59 UTC then.
    Returns None for work with no due date.
    """
    date = work.get("dueDate")
    if not date or not all(k in date for k in ("year", "month", "day")):
        return None
    time = work.get("dueTime") or {}
    if not time:
        hours, minutes = 23, 59
    else:
        hours, minutes = time.get("hours", 0), time.get("minutes", 0)
    return datetime(date["year"], date["month"], date["day"], hours, minutes, tzinfo=UTC)


def humanize_delta(due: datetime, now: datetime | None = None) -> str:
    """'in 3 days', 'in 5 hours', 'overdue by 2 days', ..."""
    now = now or datetime.now(UTC)
    delta = due - now
    overdue = delta < timedelta(0)
    seconds = abs(delta.total_seconds())

    if seconds < 3600:
        amount, unit = max(1, round(seconds / 60)), "minute"
    elif seconds < 86400:
        amount, unit = round(seconds / 3600), "hour"
    else:
        amount, unit = round(seconds / 86400), "day"
    text = f"{amount} {unit}{'' if amount == 1 else 's'}"
    return f"overdue by {text}" if overdue else f"in {text}"


def submission_label(state: str | None, late: bool = False) -> str:
    label = SUBMISSION_STATES.get(state or "", "unknown")
    return f"{label} (late)" if late else label


def is_done(state: str | None) -> bool:
    """True if the student has nothing left to do for this work."""
    return state in {"TURNED_IN", "RETURNED"}


def iso(dt: datetime | None) -> str | None:
    return dt.isoformat().replace("+00:00", "Z") if dt else None


def truncate(text: str | None, limit: int = 600) -> str:
    text = (text or "").strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def material_summary(material: dict) -> dict | None:
    """Flatten one Classroom attachment (Drive file, link, YouTube video or form)."""
    if "driveFile" in material:
        f = material["driveFile"].get("driveFile", {})
        return {
            "kind": "drive_file",
            "title": f.get("title"),
            "link": f.get("alternateLink"),
            "drive_file_id": f.get("id"),
        }
    if "link" in material:
        link = material["link"]
        return {
            "kind": "link",
            "title": link.get("title") or link.get("url"),
            "link": link.get("url"),
        }
    if "youtubeVideo" in material:
        v = material["youtubeVideo"]
        return {"kind": "youtube", "title": v.get("title"), "link": v.get("alternateLink")}
    if "form" in material:
        form = material["form"]
        return {"kind": "form", "title": form.get("title"), "link": form.get("formUrl")}
    return None


def materials_list(materials: list[dict] | None) -> list[dict]:
    return [m for m in (material_summary(x) for x in materials or []) if m]
