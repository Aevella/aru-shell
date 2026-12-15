"""Only a loopback page and a disposable workbook are acted upon."""
import asyncio
from contextlib import suppress
import json
import secrets
import re
import tempfile
from pathlib import Path

from aru_shell import Call, CommandError, ToolCLI


async def check(session, bundle, name):
    cli = ToolCLI(bundle["tools"], server=name)

    def resolve(line, expected):
        result = cli.parse("aru " + line)
        assert isinstance(result, Call) and result.server == name
        assert result.name == line.split()[0] and result.arguments == expected
        bundle["cases"].append(["aru " + line, {"name":result.name, "args":expected}])
        return result

    async def run(line, expected):
        action = resolve(line, expected)
        response = await session.call_tool(action.name, action.arguments)
        if response.is_error:
            raise AssertionError(str(response.content)[:260])
        print("  executed", action.name, flush=True)
        return "\n".join(p.text for p in response.content if p.type == "text")

    if name == "notion":
        resolve("API-post-search --query 白色 风车 --pageSize 7", {"query":"白色 风车","page_size":7})
        resolve("API-get-user --user_id 00000000-0000-4000-8000-000000000001",
                {"user_id":"00000000-0000-4000-8000-000000000001"})
    elif name == "context7":
        resolve("resolve-library-id --library-name react --query use state",
                {"libraryName":"react","query":"use state"})
        resolve("query-docs --query useMemo dependency array --library_id /facebook/react",
                {"libraryId":"/facebook/react","query":"useMemo dependency array"})
    elif name == "excel":
        with tempfile.TemporaryDirectory(dir=Path.cwd() / "books") as directory:
            path = str(Path(directory) / "账本 01.xlsx")
            sheet = "夜航"
            common = dict(path=path, sheet=sheet)
            await run(f"""create_workbook --path '{path}' --sheets '["夜航"]'""",
                      {"path":path, "sheets":[sheet]})
            rows = [["编号", "票价", "已付"], ["001", 320, True], ["002", 280, False]]
            await run(f"""write_range --path '{path}' --sheet 夜航 --at A1 --rows {json.dumps(rows,ensure_ascii=False)}""",
                      dict(common, at="A1", rows=rows))
            receipt = await run("read_range " + json.dumps(dict(common, range="A1:C3")), dict(common, range="A1:C3"))
            assert "001" in receipt and "280" in receipt
            from openpyxl import load_workbook
            book = load_workbook(path, read_only=True)
            try:
                values = [list(row) for row in book[sheet].values]
                assert json.dumps(values) == json.dumps(rows), values
            finally:
                book.close()
    else:
        marker = "Nightflight-" + secrets.token_hex(6)

        async def serve(reader, writer):
            try:
                await reader.readuntil(b"\r\n\r\n")
                body = f"<html><title>Test</title><h1>{marker}</h1></html>".encode()
                writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nConnection: close\r\n\r\n" + body)
                await writer.drain()
            except (asyncio.IncompleteReadError, ConnectionError):
                # Chromium sometimes closes a speculative connection without sending headers.
                pass
            finally:
                writer.close()
                with suppress(ConnectionError):
                    await writer.wait_closed()

        async with await asyncio.start_server(serve, "127.0.0.1", 0) as http:
            url = f"http://127.0.0.1:{http.sockets[0].getsockname()[1]}/"
            if name == "playwright":
                await run(f"browser_navigate --url {url}", dict(url=url))
                snapshot = await run("browser_snapshot", {})
            else:
                pages = await run("list_pages", {})
                match = re.search(r"(?m)^(\d+): about:blank", pages)
                assert match, "No fresh tab in isolated browser"
                page = int(match[1])
                await run(f"navigate_page --page-id {page} --type url --url {url}",
                          dict(pageId=page, type="url", url=url))
                snapshot = await run(f"take_snapshot --pageId {page}", dict(pageId=page))
            assert marker in snapshot, "Snapshot did not include random page marker"
    bad = {"notion":"API-get-user", "context7":"query-docs", "excel":"write_range",
           "playwright":"browser_navigate", "devtools":"navigate_page --type url --url about:blank"}[name]
    try:
        cli.parse("aru " + bad)
    except CommandError:
        bundle["cases"].append(["aru " + bad, {"error":True}])
    else:
        raise AssertionError("Expected invalid command to fail")
