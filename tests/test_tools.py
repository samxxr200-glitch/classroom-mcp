"""Tool behaviour against a fake Classroom, so tests need no Google account."""

from datetime import UTC, datetime, timedelta

import pytest

from classroom_mcp import server
from classroom_mcp.classroom import paginate


def _due(days: float) -> dict:
    d = datetime.now(UTC) + timedelta(days=days)
    return {
        "dueDate": {"year": d.year, "month": d.month, "day": d.day},
        "dueTime": {"hours": d.hour, "minutes": d.minute},
    }


class FakeClassroom:
    def __init__(self):
        self._courses = [
            {"id": "c1", "name": "Artificial Intelligence", "courseState": "ACTIVE"},
            {"id": "c2", "name": "Data Structures", "courseState": "ACTIVE"},
        ]
        self._work = {
            "c1": [
                {"id": "w1", "courseId": "c1", "title": "A* lab", "maxPoints": 10, **_due(2)},
                {"id": "w2", "courseId": "c1", "title": "Old quiz", "maxPoints": 5, **_due(-3)},
                {"id": "w3", "courseId": "c1", "title": "Far project", **_due(30)},
            ],
            "c2": [
                {"id": "w4", "courseId": "c2", "title": "Heap HW", "maxPoints": 20, **_due(1)},
                {"id": "w5", "courseId": "c2", "title": "Reading log"},
            ],
        }
        self._subs = {
            "c1": {
                "w1": {"courseWorkId": "w1", "state": "CREATED"},
                "w2": {"courseWorkId": "w2", "state": "CREATED", "late": True},
                "w3": {"courseWorkId": "w3", "state": "CREATED"},
            },
            "c2": {
                "w4": {"courseWorkId": "w4", "state": "RETURNED", "assignedGrade": 18},
                "w5": {"courseWorkId": "w5", "state": "NEW"},
            },
        }

    def courses(self, include_archived=False):
        return self._courses

    def course(self, course_id):
        return next(c for c in self._courses if c["id"] == course_id)

    def coursework(self, course_id):
        return self._work[course_id]

    def coursework_item(self, course_id, work_id):
        return next(w for w in self._work[course_id] if w["id"] == work_id)

    def my_submissions(self, course_id):
        return self._subs[course_id]

    def announcements(self, course_id, limit=10):
        return [{"text": f"Hello {course_id}", "updateTime": f"2026-12-1{course_id[-1]}T00:00:00Z"}]

    def materials(self, course_id, limit=50):
        return []


@pytest.fixture(autouse=True)
def fake(monkeypatch):
    monkeypatch.setattr(server, "_client", FakeClassroom())


def test_list_courses():
    names = [c["name"] for c in server.list_courses()]
    assert names == ["Artificial Intelligence", "Data Structures"]


def test_whats_due_buckets_and_skips_finished_work():
    result = server.whats_due(days=7)
    assert [i["title"] for i in result["upcoming"]] == ["A* lab"]  # Heap HW is returned
    assert [i["title"] for i in result["overdue"]] == ["Old quiz"]
    assert [i["title"] for i in result["no_due_date"]] == ["Reading log"]
    assert result["overdue"][0]["status"] == "not turned in (late)"
    assert result["upcoming"][0]["course"] == "Artificial Intelligence"


def test_whats_due_wider_window_and_no_overdue():
    result = server.whats_due(days=60, include_overdue=False)
    assert [i["title"] for i in result["upcoming"]] == ["A* lab", "Far project"]
    assert result["overdue"] == []


def test_list_assignments_sorted_and_filtered():
    titles = [a["title"] for a in server.list_assignments("c1")]
    assert titles == ["Old quiz", "A* lab", "Far project"]
    pending = server.list_assignments("c2", include_done=False)
    assert [a["title"] for a in pending] == ["Reading log"]


def test_my_grades_totals():
    report = server.my_grades("c2")["courses"][0]
    assert report["points_earned"] == 18 and report["points_possible"] == 20
    assert report["percent"] == 90.0


def test_recent_announcements_all_courses_newest_first():
    posts = server.recent_announcements()
    assert [p["course_id"] for p in posts] == ["c2", "c1"]


def test_paginate_follows_tokens_and_respects_limit():
    pages = {None: {"items": [1, 2], "nextPageToken": "p2"}, "p2": {"items": [3, 4]}}

    class Req:
        def __init__(self, token):
            self.token = token

        def execute(self):
            return pages[self.token]

    def request_fn(pageSize, pageToken, **kw):
        return Req(pageToken)

    assert list(paginate(request_fn, "items")) == [1, 2, 3, 4]
    assert list(paginate(request_fn, "items", limit=3)) == [1, 2, 3]
