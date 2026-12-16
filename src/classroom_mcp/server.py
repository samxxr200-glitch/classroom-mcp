"""The MCP server: read-only Google Classroom tools for AI assistants."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from .classroom import Classroom
from .formatting import due_datetime, humanize_delta, is_done, iso, submission_label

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


def run() -> None:
    mcp.run(transport="stdio")
