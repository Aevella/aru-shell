"""List tool schemas over local stdio; never issue tools/call."""
import shutil
import json
import subprocess
from pathlib import Path

empty = Path("empty").resolve()
empty.mkdir(exist_ok=True)
for server in ("filesystem", "memory"):
    entry = f"node_modules/@modelcontextprotocol/server-{server}/dist/index.js"
    args = [str(empty)] if server == "filesystem" else []
    with subprocess.Popen([shutil.which("node"), entry, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, env={"HOME": str(empty), "MEMORY_FILE_PATH": str(empty / "data")}) as child:
        def request(method, params, seq=None):
            body = {"jsonrpc": "2.0", "method": method, "params": params}
            if seq is not None:
                body["id"] = seq
            print(json.dumps(body), file=child.stdin, flush=True)
            if seq is not None:
                for line in child.stdout:
                    msg = json.loads(line)
                    if msg.get("id") == seq:
                        if "error" in msg:
                            raise RuntimeError(msg["error"])
                        return msg["result"]
                raise RuntimeError("MCP connection closed")

        request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                               "clientInfo": {"name": "catalog-check", "version": "1"}}, 1)
        request("notifications/initialized", {})
        page = request("tools/list", {}, 2)
        assert not page.get("nextCursor")
        Path(server + ".json").write_text(json.dumps(page))
