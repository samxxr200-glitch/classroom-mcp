# classroom-mcp

[![CI](https://github.com/samxxr200-glitch/classroom-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/samxxr200-glitch/classroom-mcp/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
[![M8ven Score](https://m8ven.ai/badge/mcp/samxxr200-glitch-classroom-mcp-4qnq66?v=1f62ccda5cdc7c80e597aa1d39711a04)](https://m8ven.ai/mcp/samxxr200-glitch-classroom-mcp-4qnq66?s=readme)

Ask your AI assistant about your Google Classroom.

> **You:** what's due this week?
>
> **Claude:** You have 3 things due:
> - **A\* search lab** (Artificial Intelligence): due Thursday 11:59 PM, not turned in
> - **Heap homework** (Data Structures): due Friday 5:00 PM, not turned in
> - **Reading log** (Technical Writing): no due date
>
> You're also overdue on **Quiz 4** in Artificial Intelligence (due last Sunday).

`classroom-mcp` is an [MCP](https://modelcontextprotocol.io) server. It gives Claude (or any MCP client, such as Cursor or VS Code) **read-only** access to your courses, deadlines, assignment status, announcements, class materials and grades. It can't submit, edit or delete anything.

## What you can ask

- "What's due this week? What am I behind on?"
- "Summarize today's announcements from all my classes."
- "Where are the slides for lecture 7 in Data Structures?"
- "What does the AI project ask for? Make me a checklist from the instructions."
- "What's my current percentage in Software Engineering?"

## Tools

| Tool | What it returns |
|---|---|
| `whats_due` | Unfinished work across **all** courses: overdue, due in the next N days, and no due date |
| `list_courses` | Your active (optionally archived) courses and their ids |
| `list_assignments` | Every assignment in a course with due date, your status and grade |
| `get_assignment` | Full instructions, attached files and links, your submission and grade |
| `recent_announcements` | Latest teacher posts from one course or every course |
| `list_materials` | Slides, notes, readings and videos posted to a course |
| `my_grades` | Returned grades per course with points and percentage |

## Setup

It takes about 10 minutes, once. You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and a Google account that uses Classroom.

### 1. Create a Google OAuth client

Google requires every app that reads Classroom data to have its own OAuth client. You create one for yourself; nothing goes through a third-party server.

1. Open [Google Cloud Console](https://console.cloud.google.com/) and create a project (any name).
2. Go to **APIs & Services → Library**, search for **Google Classroom API** and click **Enable**.
3. Go to **Google Auth Platform → Branding** (the OAuth consent screen). Choose **External**, enter an app name and your email, and save.
4. Under **Audience**, add your own Google account as a **test user**.
5. Under **Clients**, click **Create client**, choose **Desktop app**, then **Download JSON**.
6. Save the file as `~/.classroom-mcp/credentials.json`. On Windows that's `C:\Users\<you>\.classroom-mcp\credentials.json`.

### 2. Sign in

```bash
uvx --from git+https://github.com/samxxr200-glitch/classroom-mcp classroom-mcp auth
```

A browser window opens. Sign in with your school account and allow the read-only permissions. Then check it worked:

```bash
uvx --from git+https://github.com/samxxr200-glitch/classroom-mcp classroom-mcp status
```

It should list your courses.

### 3. Connect it to your AI assistant

**Claude Code**

```bash
claude mcp add classroom -- uvx --from git+https://github.com/samxxr200-glitch/classroom-mcp classroom-mcp
```

**Claude Desktop**: open **Settings → Developer → Edit Config** and add:

```json
{
  "mcpServers": {
    "classroom": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/samxxr200-glitch/classroom-mcp", "classroom-mcp"]
    }
  }
}
```

Restart Claude Desktop, then ask "what's due this week?".

**Other MCP clients**: run `classroom-mcp` as a stdio server, using the same command as above.

## Privacy

- **Read-only scopes.** It requests only `classroom.courses.readonly`, `classroom.coursework.me.readonly`, `classroom.announcements.readonly` and `classroom.courseworkmaterials.readonly`. With these, it can see your own submissions but not your classmates'.
- **Runs on your computer.** Your login token is stored in `~/.classroom-mcp/token.json` and never leaves your machine, except to talk to Google. To remove it, run `classroom-mcp logout` or revoke access at [myaccount.google.com/permissions](https://myaccount.google.com/permissions).
- Your AI assistant sees whatever the tools return, the same as any other MCP server you connect.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Not signed in` | Run `classroom-mcp auth`. |
| Login stops working after 7 days | Google expires tokens for OAuth apps still in **Testing**. Run `classroom-mcp auth` again, or publish the app in Google Auth Platform → Audience. |
| `Google refused access (403)` | Check that the Classroom API is enabled in your Cloud project. If it is, your school's Google Workspace admin may block third-party apps. Try a personal Gmail account that's in a class to confirm. |
| `OAuth client file not found` | Save the downloaded JSON as `~/.classroom-mcp/credentials.json`, or point `CLASSROOM_MCP_CREDENTIALS` at it. |

Settings can also be changed with environment variables: `CLASSROOM_MCP_HOME` (where the login is stored) and `CLASSROOM_MCP_CREDENTIALS` (path to the OAuth client file).

## Why it can't turn in work

Google's Classroom API only lets an app attach files to, or turn in, assignments that the same app created. Assignments your teacher posts are off-limits to third-party apps. This server stays read-only on purpose: it helps you keep track of work, and you still submit it yourself.

## Development

```bash
git clone https://github.com/samxxr200-glitch/classroom-mcp
cd classroom-mcp
uv sync
uv run pytest          # tests use a fake Classroom; no Google account needed
uv run ruff check .
uv run classroom-mcp   # run the server locally
```

The code is organized as:
- `auth.py`: OAuth and token cache
- `classroom.py`: API client
- `formatting.py`: date and attachment helpers
- `server.py`: MCP tools
- `cli.py`: commands

## Roadmap

- [ ] Read the text of attached Google Docs and PDFs, so the assistant can answer questions about lecture slides
- [ ] Optional reminders: a daily digest of what's due on Telegram or WhatsApp
- [ ] Teacher mode: see who hasn't submitted
- [ ] Publish to PyPI (`uvx classroom-mcp`)

Issues and pull requests are welcome.

## License

MIT © Muhammad Sameer Mufti

*Not affiliated with or endorsed by Google. Google Classroom is a trademark of Google LLC.*
