"""Thin read-only wrapper around the Google Classroom API (v1)."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from mcp.server.mcpserver.exceptions import ToolError

from .auth import load_credentials

PAGE_SIZE = 100


class ClassroomError(ToolError):
    """A Classroom API call failed; the message is safe to show the user."""


def _explain(exc: HttpError) -> str:
    status = getattr(exc.resp, "status", None)
    if status == 403:
        return (
            "Google refused access (403). Your school's Google Workspace admin may block "
            "third-party apps, or the Classroom API is not enabled in your Cloud project."
        )
    if status == 404:
        return "Not found (404). Check the course or assignment ID."
    if status == 429:
        return "Rate limited by Google (429). Wait a minute and try again."
    return f"Classroom API error ({status}): {exc.reason if hasattr(exc, 'reason') else exc}"


def paginate(
    request_fn: Callable[..., Any], key: str, limit: int | None = None, **kwargs
) -> Iterator[dict]:
    """Yield items across pages from a list() call, stopping after `limit` items."""
    token = None
    count = 0
    while True:
        try:
            resp = request_fn(pageSize=PAGE_SIZE, pageToken=token, **kwargs).execute()
        except HttpError as exc:
            raise ClassroomError(_explain(exc)) from exc
        for item in resp.get(key, []):
            yield item
            count += 1
            if limit is not None and count >= limit:
                return
        token = resp.get("nextPageToken")
        if not token:
            return


class Classroom:
    """Read-only access to the signed-in student's Classroom data."""

    def __init__(self, service: Any | None = None):
        self._service = service

    @property
    def service(self) -> Any:
        if self._service is None:
            self._service = build(
                "classroom", "v1", credentials=load_credentials(), cache_discovery=False
            )
        return self._service

    def courses(self, include_archived: bool = False) -> list[dict]:
        states = ["ACTIVE", "ARCHIVED"] if include_archived else ["ACTIVE"]
        return list(
            paginate(self.service.courses().list, "courses", studentId="me", courseStates=states)
        )

    def course(self, course_id: str) -> dict:
        try:
            return self.service.courses().get(id=course_id).execute()
        except HttpError as exc:
            raise ClassroomError(_explain(exc)) from exc

    def coursework(self, course_id: str) -> list[dict]:
        return list(
            paginate(
                self.service.courses().courseWork().list,
                "courseWork",
                courseId=course_id,
                courseWorkStates=["PUBLISHED"],
            )
        )

    def coursework_item(self, course_id: str, work_id: str) -> dict:
        try:
            return self.service.courses().courseWork().get(courseId=course_id, id=work_id).execute()
        except HttpError as exc:
            raise ClassroomError(_explain(exc)) from exc

    def my_submissions(self, course_id: str) -> dict[str, dict]:
        """The student's own submissions in a course, keyed by courseWorkId."""
        subs = paginate(
            self.service.courses().courseWork().studentSubmissions().list,
            "studentSubmissions",
            courseId=course_id,
            courseWorkId="-",
            userId="me",
        )
        return {s["courseWorkId"]: s for s in subs}

    def announcements(self, course_id: str, limit: int = 10) -> list[dict]:
        return list(
            paginate(
                self.service.courses().announcements().list,
                "announcements",
                limit=limit,
                courseId=course_id,
                announcementStates=["PUBLISHED"],
                orderBy="updateTime desc",
            )
        )

    def materials(self, course_id: str, limit: int = 50) -> list[dict]:
        return list(
            paginate(
                self.service.courses().courseWorkMaterials().list,
                "courseWorkMaterial",
                limit=limit,
                courseId=course_id,
                courseWorkMaterialStates=["PUBLISHED"],
            )
        )
