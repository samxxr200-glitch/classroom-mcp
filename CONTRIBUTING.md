# Contributing

Thanks for helping. Bug reports, ideas and pull requests are all welcome.

## Getting started

```bash
git clone https://github.com/samxxr200-glitch/classroom-mcp
cd classroom-mcp
uv sync
uv run pytest
```

You don't need a Google account to work on most of the code. The tests replace Google Classroom with a fake (`tests/test_tools.py`), so add a case there for any new tool.

## Adding a tool

1. If it needs a new API call, add a method to `Classroom` in `classroom.py`. Keep it read-only.
2. Add the tool in `server.py` with `@mcp.tool()`. The docstring is what the AI reads to decide when to use the tool, so say plainly what it returns and when it's useful.
3. Add a test with the fake Classroom.
4. Add a row to the tools table in the README.

## Before opening a PR

```bash
uv run ruff format .
uv run ruff check .
uv run pytest
```

CI runs the same checks on Linux and Windows.

## Ground rules

- **Read-only.** This project doesn't add tools that submit, edit or delete Classroom data.
- **Never commit credentials.** `credentials.json` and `token.json` are git-ignored; keep it that way.
