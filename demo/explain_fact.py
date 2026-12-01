"""Read the bundled backup fact over MCP at a Git revision."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def explain(ref: str) -> dict:
    root = Path(__file__).resolve().parents[1]
    server = StdioServerParameters(
        command=sys.executable,
        args=["-m", "mempr.cli", "--repo", str(root), "mcp"],
    )
    async with stdio_client(server) as (reader, writer), ClientSession(reader, writer) as session:
        await session.initialize()
        result = await session.call_tool(
            "explain_fact",
            {"fact": "payments-api--backup-job--nightly-pg-dump", "ref": ref},
        )
        if result.isError:
            raise RuntimeError(result.content[0].text)
        return json.loads(result.content[0].text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD", help="Git revision to read (default: HEAD)")
    args = parser.parse_args()
    print(json.dumps(asyncio.run(explain(args.ref)), indent=2))
