"""Google OAuth for classroom-mcp.

The user creates an OAuth client ("Desktop app") in Google Cloud, downloads it
as credentials.json, and runs `classroom-mcp auth` once. The resulting token is
cached and refreshed automatically, so the MCP server itself never needs a
browser.
"""

from __future__ import annotations

import os
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from mcp.server.mcpserver.exceptions import ToolError

# Read-only scopes only. This server never changes anything in Classroom.
SCOPES = [
    "https://www.googleapis.com/auth/classroom.courses.readonly",
    "https://www.googleapis.com/auth/classroom.coursework.me.readonly",
    "https://www.googleapis.com/auth/classroom.announcements.readonly",
    "https://www.googleapis.com/auth/classroom.courseworkmaterials.readonly",
]


class AuthError(ToolError):
    """Raised when there is no usable Google login.

    Subclasses ToolError so MCP clients show the AI this message (with the fix),
    instead of a generic "Error executing tool".
    """


def config_dir() -> Path:
    """Where credentials and the cached token live (override with CLASSROOM_MCP_HOME)."""
    path = Path(os.environ.get("CLASSROOM_MCP_HOME", Path.home() / ".classroom-mcp"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def credentials_path() -> Path:
    env = os.environ.get("CLASSROOM_MCP_CREDENTIALS")
    return Path(env) if env else config_dir() / "credentials.json"


def token_path() -> Path:
    return config_dir() / "token.json"


def _save(creds: Credentials) -> None:
    path = token_path()
    path.write_text(creds.to_json(), encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass  # best effort on Windows


def load_credentials() -> Credentials:
    """Return valid credentials from the cache, refreshing them if needed.

    Never opens a browser: if there is no usable token, raise AuthError with
    instructions, because the MCP server runs without a terminal.
    """
    path = token_path()
    if not path.exists():
        raise AuthError("Not signed in. Run `classroom-mcp auth` in a terminal first.")

    creds = Credentials.from_authorized_user_file(str(path), SCOPES)
    if creds.valid:
        return creds
    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError as exc:
            raise AuthError(
                "Your Google login expired or was revoked. Run `classroom-mcp auth` again."
            ) from exc
        _save(creds)
        return creds
    raise AuthError("Saved login is invalid. Run `classroom-mcp auth` again.")


def run_login_flow() -> Credentials:
    """Open the browser for Google sign-in and cache the resulting token."""
    secrets = credentials_path()
    if not secrets.exists():
        raise AuthError(
            f"OAuth client file not found at {secrets}.\n"
            "Create a 'Desktop app' OAuth client in Google Cloud Console, download it, "
            "and save it there (or set CLASSROOM_MCP_CREDENTIALS). See the README."
        )
    flow = InstalledAppFlow.from_client_secrets_file(str(secrets), SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent")
    _save(creds)
    return creds


def logout() -> bool:
    """Delete the cached token. Returns True if one existed."""
    path = token_path()
    if path.exists():
        path.unlink()
        return True
    return False
