from datetime import UTC, datetime

from classroom_mcp.formatting import (
    due_datetime,
    humanize_delta,
    is_done,
    iso,
    submission_label,
    truncate,
)

NOW = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)


def test_due_datetime_with_time():
    work = {"dueDate": {"year": 2026, "month": 12, "day": 20}, "dueTime": {"hours": 18}}
    assert due_datetime(work) == datetime(2026, 12, 20, 18, 0, tzinfo=UTC)


def test_due_datetime_end_of_day_when_time_missing():
    work = {"dueDate": {"year": 2026, "month": 12, "day": 20}}
    assert due_datetime(work) == datetime(2026, 12, 20, 23, 59, tzinfo=UTC)


def test_due_datetime_none_without_date():
    assert due_datetime({}) is None
    assert due_datetime({"dueDate": {"year": 2026}}) is None


def test_humanize_future_and_overdue():
    assert humanize_delta(datetime(2026, 12, 19, 12, tzinfo=UTC), NOW) == "in 3 days"
    assert humanize_delta(datetime(2026, 12, 16, 17, tzinfo=UTC), NOW) == "in 5 hours"
    assert humanize_delta(datetime(2026, 12, 17, 12, tzinfo=UTC), NOW) == "in 1 day"
    assert humanize_delta(datetime(2026, 12, 14, 12, tzinfo=UTC), NOW) == "overdue by 2 days"
    assert humanize_delta(datetime(2026, 12, 16, 12, 10, tzinfo=UTC), NOW) == "in 10 minutes"


def test_submission_labels():
    assert submission_label("TURNED_IN") == "turned in"
    assert submission_label("CREATED", late=True) == "not turned in (late)"
    assert submission_label(None) == "unknown"
    assert is_done("RETURNED") and not is_done("CREATED")


def test_iso_and_truncate():
    assert iso(datetime(2026, 1, 2, 3, 4, tzinfo=UTC)) == "2026-01-02T03:04:00Z"
    assert iso(None) is None
    assert truncate("abc", 10) == "abc"
    assert truncate("x" * 20, 10) == "x" * 9 + "…"


def test_materials_list_flattens_every_kind():
    from classroom_mcp.formatting import materials_list

    raw = [
        {"driveFile": {"driveFile": {"id": "f1", "title": "Lab 3.pdf", "alternateLink": "d"}}},
        {"link": {"url": "https://example.org"}},
        {"youtubeVideo": {"title": "Lecture", "alternateLink": "y"}},
        {"form": {"title": "Quiz", "formUrl": "f"}},
        {"somethingNew": {}},
    ]
    out = materials_list(raw)
    assert [m["kind"] for m in out] == ["drive_file", "link", "youtube", "form"]
    assert out[0]["drive_file_id"] == "f1"
    assert out[1]["title"] == "https://example.org"
    assert materials_list(None) == []
