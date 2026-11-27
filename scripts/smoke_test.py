"""End-to-end smoke test: starts the server over stdio, like Claude does, and calls its tools.

Usage (with the demo Odoo running and ODOO_* variables set):
    python scripts/smoke_test.py
"""

import asyncio
import json
import os
import sys

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


def show(title, result):
    text = result.content[0].text if result.content else ""
    status = "ERROR" if result.is_error else "ok"
    print(f"\n## {title} [{status}]\n{text[:600]}")


async def main() -> None:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "odoo_mcp_server.server"],
        env={**os.environ},
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Tools:", [t.name for t in tools.tools])

            show("list_models('sale')", await session.call_tool("list_models", {"search": "sale.order"}))
            show("count confirmed sales", await session.call_tool(
                "count_records", {"model": "sale.order", "domain": [["state", "=", "sale"]]}))
            show("top 3 sales by amount", await session.call_tool("search_records", {
                "model": "sale.order",
                "fields": ["name", "partner_id", "amount_total", "state"],
                "order": "amount_total desc",
                "limit": 3,
            }))
            show("blocked model (res.users)", await session.call_tool(
                "search_records", {"model": "res.users"}))
            show("write in read-only mode", await session.call_tool(
                "create_record", {"model": "res.partner", "values": {"name": "Test"}}))


if __name__ == "__main__":
    asyncio.run(main())
