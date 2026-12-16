"""Command line: `classroom-mcp` runs the server; subcommands manage the Google login."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .auth import AuthError, credentials_path, load_credentials, logout, run_login_flow, token_path


def _auth() -> int:
    try:
        run_login_flow()
    except AuthError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"Signed in. Token saved to {token_path()}")
    return 0


def _status() -> int:
    found = "found" if credentials_path().exists() else "missing"
    print(f"OAuth client file: {credentials_path()} ({found})")
    try:
        load_credentials()
    except AuthError as exc:
        print(f"Login: {exc}")
        return 1
    from .classroom import Classroom, ClassroomError

    try:
        courses = Classroom().courses()
    except ClassroomError as exc:
        print(f"Login OK, but Classroom failed: {exc}")
        return 1
    print(f"Login OK. {len(courses)} active course(s):")
    for c in courses:
        print(f"  - {c.get('name')}  [{c['id']}]")
    return 0


def _logout() -> int:
    print("Signed out." if logout() else "Already signed out.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="classroom-mcp",
        description="Read-only Google Classroom MCP server. Run with no command to start it.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("serve", help="run the MCP server over stdio (the default)")
    sub.add_parser("auth", help="sign in with Google in your browser (run once)")
    sub.add_parser("status", help="check the login and list your courses")
    sub.add_parser("logout", help="delete the saved login")
    args = parser.parse_args(argv)

    if args.command == "auth":
        return _auth()
    if args.command == "status":
        return _status()
    if args.command == "logout":
        return _logout()

    from .server import run

    run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
