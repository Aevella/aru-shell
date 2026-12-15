"""Live stdio catalogs, synthetic local actions. Run in a disposable directory."""
import asyncio
import json
import os
import shutil
import tempfile
from pathlib import Path
from contextlib import asynccontextmanager

import tiktoken
from mcp import types, ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from aru_shell import ToolCLI, Help
from external_actions import check


base = Path.cwd()
chrome = os.getenv("CHROME_PATH", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
services = {
    "playwright": ["node_modules/.bin/playwright-mcp", "--headless", "--isolated", "--executable-path", chrome],
    "devtools": ["node_modules/.bin/chrome-devtools-mcp", "--isolated", "--headless",
                 "--no-usage-statistics", "--no-performance-crux", "--executablePath", chrome],
    "excel": ["venv/bin/excel-mcp-server", "stdio", "--allow-dir", str(base / "books")],
    "notion": ["node_modules/.bin/notion-mcp-server"],
    "context7": ["node_modules/.bin/context7-mcp"],
}


@asynccontextmanager
async def connect(server):
    exe, *args = services[server]
    with tempfile.TemporaryDirectory(dir=base) as home:
        env = {"HOME": home, "TMPDIR": home, "XDG_CONFIG_HOME": home, "CI": "1",
               "PATH": str(Path(shutil.which("node")).parent) + ":/usr/bin:/bin",
               "CHROME_DEVTOOLS_MCP_NO_USAGE_STATISTICS": "1", "DO_NOT_TRACK": "1"}
        params = StdioServerParameters(command=str(base / exe), args=args, cwd=home, env=env)
        with open(base / (server + ".log"), "w") as errors:
            async with stdio_client(params, errlog=errors) as streams, ClientSession(*streams) as session:
                await session.initialize()
                yield session


async def catalog(session):
    rows, cursor = [], None
    while True:
        page = await session.list_tools(params=types.PaginatedRequestParams(cursor=cursor) if cursor else None)
        rows.extend(dict(name=t.name, description=t.description or "", inputSchema=t.model_dump(mode="json", by_alias=True, exclude_none=True)["inputSchema"]) for t in page.tools)
        cursor = page.next_cursor
        if not cursor:
            return rows


def measure(rows, name, enc):
    native = [{"type":"function","function":dict(name=t["name"],description=t["description"],
                                                  parameters=t["inputSchema"])} for t in rows]
    def size(data):
        return len(enc.encode_ordinary(json.dumps(data, ensure_ascii=False, separators=(",",":"))))
    cli = ToolCLI(rows, server=name)
    cases = []
    help_costs = []
    for t in rows:
        line = "aru " + t["name"] + " --help"
        result = cli.parse(line)
        assert isinstance(result, Help) and json.loads(result.text.splitlines()[-1]) == t["inputSchema"]
        help_costs.append(size({"role": "tool", "content": result.text}))
        cases.append([line, {"schema": t["inputSchema"]}])
    print(json.dumps(dict(service=name, actions=len(rows), native=size(native), shell=size(cli.tools),
                          shortened=sum(len(" ".join(t["description"].split())) > 64 for t in rows),
                          largest_help=max(help_costs))), flush=True)
    return {"tools":rows,"menu":cli.menu,"cases":cases}


async def main():
    (base / "books").mkdir(exist_ok=True)
    enc = tiktoken.get_encoding("o200k_base")
    bundle = {}
    for name in services:
        try:
            async with asyncio.timeout(50), connect(name) as session:
                rows = await catalog(session)
                assert rows
                record = measure(rows, name, enc)
                await check(session, record, name)
                bundle[name] = record
        except Exception as exc:
            while isinstance(exc, BaseExceptionGroup):
                exc = exc.exceptions[0]
            print(name, type(exc).__name__, str(exc)[:200], flush=True)
    Path("replay.json").write_text(json.dumps(bundle))
    assert len(bundle) == len(services)


if __name__ == "__main__":
    asyncio.run(main())
