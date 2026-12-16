"""The MCP server: read-only Google Classroom tools for AI assistants."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from mcp.server.mcpserver import MCPServer

from .classroom import Classroom
from .formatting import (
    due_datetime,
    humanize_delta,
    is_done,
    iso,
    materials_list,
    submission_label,
    truncate,
)

mcp = MCPServer(
    name="classroom-mcp",
    instructions=(
        "Read-only access to the user's Google Classroom as a student. Use these tools to "
        "answer questions about their courses, deadlines, assignment status, announcements "
        "and class materials. Times from the API are UTC; convert to the user's local time "
        "when you present them. Nothing here can submit, edit or delete anything."
    ),
)

_client: Classroom | None = None


def classroom() -> Classroom:
    """Shared API client, created on first use so the server starts without a login."""
    global _client
    if _client is None:
        _client = Classroom()
    return _client


def _course_summary(course: dict) -> dict:
    return {
        "id": course["id"],
        "name": course.get("name"),
        "section": course.get("section"),
        "room": course.get("room"),
        "state": course.get("courseState"),
        "link": course.get("alternateLink"),
    }


@mcp.tool()
def list_courses(include_archived: bool = False) -> list[dict]:
    """List the Google Classroom courses the user is enrolled in as a student.

    Returns each course's id (needed by the other tools), name, section, room and link.
    Set include_archived to also return archived (past) courses.
    """
    return [_course_summary(c) for c in classroom().courses(include_archived)]


def _assignment_summary(
    work: dict, submission: dict | None, course_name: str | None = None
) -> dict:
    due = due_datetime(work)
    state = (submission or {}).get("state")
    late = bool((submission or {}).get("late"))
    summary = {
        "course_id": work.get("courseId"),
        "assignment_id": work["id"],
        "title": work.get("title"),
        "type": work.get("workType"),
        "due_utc": iso(due),
        "due_in": humanize_delta(due) if due else "no due date",
        "status": submission_label(state, late) if submission else "unknown",
        "done": is_done(state),
        "max_points": work.get("maxPoints"),
        "link": work.get("alternateLink"),
    }
    if course_name:
        summary["course"] = course_name
    if submission and submission.get("assignedGrade") is not None:
        summary["grade"] = submission["assignedGrade"]
    return summary


@mcp.tool()
def list_assignments(course_id: str, include_done: bool = True) -> list[dict]:
    """List assignments, quizzes and questions in one course, with the user's own status.

    Each item has its due date (UTC), how long until it is due, whether the user has
    turned it in, points and grade if returned. Sorted with the soonest due first;
    items without a due date come last. Set include_done=False to hide finished work.
    """
    client = classroom()
    submissions = client.my_submissions(course_id)
    items = [_assignment_summary(w, submissions.get(w["id"])) for w in client.coursework(course_id)]
    if not include_done:
        items = [i for i in items if not i["done"]]
    return sorted(items, key=lambda i: (i["due_utc"] is None, i["due_utc"] or ""))


@mcp.tool()
def whats_due(days: int = 7, include_overdue: bool = True) -> dict:
    """Everything the user still has to do, across ALL their courses, soonest first.

    Use this for questions like "what's due this week?" or "what am I behind on?".
    Returns unfinished work due within the next `days` days, plus (if include_overdue)
    unfinished work whose due date has already passed. Work without a due date is
    listed separately so nothing gets lost.
    """
    now = datetime.now(UTC)
    horizon = now + timedelta(days=days)
    client = classroom()

    upcoming, overdue, undated = [], [], []
    for course in client.courses():
        submissions = client.my_submissions(course["id"])
        for work in client.coursework(course["id"]):
            sub = submissions.get(work["id"])
            if is_done((sub or {}).get("state")):
                continue
            item = _assignment_summary(work, sub, course.get("name"))
            due = due_datetime(work)
            if due is None:
                undated.append(item)
            elif due < now:
                if include_overdue:
                    overdue.append(item)
            elif due <= horizon:
                upcoming.append(item)

    def by_due(items: list[dict]) -> list[dict]:
        return sorted(items, key=lambda i: i["due_utc"])

    return {
        "as_of_utc": iso(now),
        "window_days": days,
        "overdue": by_due(overdue),
        "upcoming": by_due(upcoming),
        "no_due_date": undated,
    }


@mcp.tool()
def get_assignment(course_id: str, assignment_id: str) -> dict:
    """Full details of one assignment: instructions, attached files/links, due date,
    points, and the user's own submission status, grade and attached work.

    Use list_assignments or whats_due first to find the ids.
    """
    client = classroom()
    work = client.coursework_item(course_id, assignment_id)
    sub = client.my_submissions(course_id).get(assignment_id)
    details = _assignment_summary(work, sub)
    details["instructions"] = work.get("description") or ""
    details["materials"] = materials_list(work.get("materials"))
    details["created_utc"] = work.get("creationTime")
    if sub:
        attachments = (sub.get("assignmentSubmission") or {}).get("attachments")
        details["my_attachments"] = materials_list(attachments)
    return details


@mcp.tool()
def recent_announcements(course_id: str | None = None, limit: int = 5) -> list[dict]:
    """Latest teacher announcements, newest first.

    Pass a course_id for one course, or leave it empty to get the latest `limit`
    announcements from every active course (useful for a daily digest such as
    "did any class get moved or cancelled?").
    """
    client = classroom()
    courses = [client.course(course_id)] if course_id else client.courses()
    results = []
    for course in courses:
        for post in client.announcements(course["id"], limit=limit):
            results.append(
                {
                    "course": course.get("name"),
                    "course_id": course["id"],
                    "posted_utc": post.get("creationTime"),
                    "updated_utc": post.get("updateTime"),
                    "text": truncate(post.get("text"), 1500),
                    "materials": materials_list(post.get("materials")),
                    "link": post.get("alternateLink"),
                }
            )
    results.sort(key=lambda a: a["updated_utc"] or "", reverse=True)
    return results if course_id else results[: max(limit, 1) * 3]


@mcp.tool()
def list_materials(course_id: str, limit: int = 50) -> list[dict]:
    """Class materials the teacher posted in one course (slides, notes, readings,
    videos), newest first, with links to each attached file.

    Use this for "where are the lecture 5 slides?" or "what did we cover this week?".
    """
    items = [
        {
            "material_id": m["id"],
            "title": m.get("title"),
            "description": truncate(m.get("description"), 500),
            "topic_id": m.get("topicId"),
            "posted_utc": m.get("creationTime"),
            "files": materials_list(m.get("materials")),
            "link": m.get("alternateLink"),
        }
        for m in classroom().materials(course_id, limit=limit)
    ]
    return sorted(items, key=lambda m: m["posted_utc"] or "", reverse=True)


@mcp.tool()
def my_grades(course_id: str | None = None) -> dict:
    """Grades the teacher has returned, per course, with a points total.

    Pass a course_id for one course or leave it empty for every active course.
    Only returned work with a grade is counted; draft grades are not visible to students.
    """
    client = classroom()
    courses = [client.course(course_id)] if course_id else client.courses()
    report = []
    for course in courses:
        works = {w["id"]: w for w in client.coursework(course["id"])}
        graded = []
        for work_id, sub in client.my_submissions(course["id"]).items():
            grade = sub.get("assignedGrade")
            work = works.get(work_id)
            if grade is None or work is None:
                continue
            graded.append(
                {
                    "title": work.get("title"),
                    "grade": grade,
                    "max_points": work.get("maxPoints"),
                    "late": bool(sub.get("late")),
                    "link": work.get("alternateLink"),
                }
            )
        earned = sum(g["grade"] for g in graded if g["max_points"])
        possible = sum(g["max_points"] for g in graded if g["max_points"])
        report.append(
            {
                "course": course.get("name"),
                "course_id": course["id"],
                "graded": graded,
                "points_earned": earned,
                "points_possible": possible,
                "percent": round(100 * earned / possible, 1) if possible else None,
            }
        )
    return {"courses": report}


def run() -> None:
    mcp.run(transport="stdio")
