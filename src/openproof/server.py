import argparse

from mcp.server import MCPServer

from .github import GitHub
from .work import Hub


def make_server(repo: str) -> MCPServer:
    hub = Hub(GitHub(repo))
    server = MCPServer("OpenProof", instructions="Read the task context. Work within the operator's session budget and submit a result or leave a handoff.")
    for tool in (hub.list_questions, hub.next_work, hub.get_context, hub.propose, hub.triage, hub.claim,
                 hub.handoff, hub.submit_result, hub.review_pr):
        server.tool()(tool)
    return server


def main():
    parser = argparse.ArgumentParser(description="Run the local OpenProof stdio MCP server")
    parser.add_argument("--repo", required=True, metavar="OWNER/REPO")
    args = parser.parse_args()
    make_server(args.repo).run(transport="stdio")
