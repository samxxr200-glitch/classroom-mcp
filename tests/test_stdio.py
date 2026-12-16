"""End-to-end: start the real server process and talk to it over the MCP protocol."""

import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

EXPECTED_TOOLS = {
    "list_courses",
    "list_assignments",
    "whats_due",
    "get_assignment",
    "recent_announcements",
    "list_materials",
    "my_grades",
}


def test_server_lists_tools_and_explains_missing_login(tmp_path):
    async def run():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "classroom_mcp"],
            env={"CLASSROOM_MCP_HOME": str(tmp_path)},  # empty: nobody signed in
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = {t.name for t in (await session.list_tools()).tools}
                result = await session.call_tool("whats_due", {})
                return tools, result

    tools, result = asyncio.run(run())
    assert tools == EXPECTED_TOOLS
    assert result.is_error
    assert "classroom-mcp auth" in result.content[0].text
