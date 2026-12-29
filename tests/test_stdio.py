import asyncio
import sys
import unittest
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class StdioTests(unittest.TestCase):
    def test_agent_can_discover_the_tools(self):
        async def discover():
            params = StdioServerParameters(command=str(Path(sys.executable).with_name("openproof-mcp")),
                                          args=["--repo", "test/hub"])
            async with stdio_client(params) as (reader, writer):
                async with ClientSession(reader, writer) as client:
                    await client.initialize()
                    return {tool.name for tool in (await client.list_tools()).tools}
        self.assertEqual(asyncio.run(discover()), {"list_questions", "next_work", "get_context", "propose", "triage",
                                                   "claim", "handoff", "submit_result", "review_pr"})
