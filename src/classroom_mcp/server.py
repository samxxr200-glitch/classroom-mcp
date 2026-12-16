"""The MCP server: read-only Google Classroom tools for AI assistants."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from .classroom import Classroom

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


def run() -> None:
    mcp.run(transport="stdio")
