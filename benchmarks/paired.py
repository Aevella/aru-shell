"""Explicit live study via MiniMax CN. No prompts, keys or response text saved."""
import time
from discovery import Discovery, order
import getpass
import json
import sys
import urllib.request
import urllib.error
from pathlib import Path
from jsonschema import validate, ValidationError
from aru_shell import ToolCLI, Help, CommandError
from scenarios import QUESTIONS, World

URL = "https://api.minimax.cn/v1/chat/completions"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("Provider redirect blocked")


def request(key, model, messages, tools):
    payload = dict(model=model, messages=messages, tools=tools, stream=False)
    req = urllib.request.Request(URL, json.dumps(payload, ensure_ascii=False).encode(),
                                 {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=120) as response:
            body = json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Provider HTTP {exc.code}") from None
    if not body.get("choices"):
        raise RuntimeError(f"Provider returned no choices ({body.get('base_resp', {}).get('status_code')})")
    return body["choices"][0]["message"], body["usage"]


def trial(server, mode, model, key):
    rows = json.loads(Path(server + ".json").read_text())["tools"]
    schemas = {t["name"]: t["inputSchema"] for t in rows}
    cli = ToolCLI(rows, server=server)
    native = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                "parameters": t["inputSchema"]}} for t in rows]
    discovery = Discovery(native)
    world = World(server)
    messages = [{"role": "system", "content": "使用提供的工具完成任务。按要求的顺序执行，操作后直接简短答复。时间用 HH:MM。"},
                {"role": "user", "content": QUESTIONS[server]}]
    result = dict(model=model, task=server, mode=mode, first=0, inputs=0, outputs=0,
                  calls=[], errors=0, passed=False, cached=0, receipt_bytes=0)
    start = time.monotonic()
    for turn in range(1, 7):
        catalog = discovery.tools() if mode == "deferred" else native if mode == "native" else cli.tools
        visible = {t["function"]["name"] for t in catalog}
        msg, usage = request(key, model, messages, catalog)
        result["requests"] = turn
        result["inputs"] += usage["prompt_tokens"]
        result["outputs"] += usage["completion_tokens"]
        hit = usage.get("prompt_tokens_details", {}).get("cached_tokens", usage.get("prompt_cache_hit_tokens"))
        result["cached"] = None if hit is None or result["cached"] is None else result["cached"] + hit
        if turn == 1:
            result["first"] = usage["prompt_tokens"]
        if not msg.get("tool_calls"):
            result["passed"] = world.passed((msg.get("content") or "").split("</think>")[-1])
            break
        messages.append({k: v for k, v in msg.items() if k in ("role","content","tool_calls","reasoning_content")})
        for raw in msg["tool_calls"]:
            label = "invalid"
            try:
                if mode != "shell":
                    fn = raw["function"]
                    args = json.loads(fn["arguments"])
                    if fn["name"] not in visible:
                        raise ValueError("Tool unavailable. Use the current catalog.")
                    label = fn["name"]
                    if label == "prepare_tools":
                        reply = discovery.load(args)
                    else:
                        validate(args, schemas[label])
                        reply = world.run(label, args)
                else:
                    parsed = cli.parse(raw)
                    if isinstance(parsed, Help):
                        label, reply = "help", parsed.text
                    else:
                        label = parsed.name
                        reply = world.run(label, parsed.arguments)
            except (ValidationError, CommandError, ValueError, KeyError, TypeError) as exc:
                reply = {"error": str(exc)[:500]}
            result["errors"] += int(isinstance(reply, dict) and "error" in reply)
            result["calls"].append(label)
            receipt = json.dumps(reply, ensure_ascii=False)
            result["receipt_bytes"] += len(receipt.encode())
            messages.append(dict(role="tool", tool_call_id=raw["id"], content=receipt))
    result["elapsed_ms"] = round((time.monotonic() - start) * 1000)
    return result


if __name__ == "__main__":
    if sys.argv[1:] not in (["--live"], ["--three"]):
        sys.exit("Use --live to authorize up to 72 requests or --three for up to 108.")
    key = getpass.getpass("MiniMax CN key: ") if sys.stdin.isatty() else sys.stdin.readline().strip()
    if not key:
        sys.exit("No API key supplied.")
    for i, model in enumerate(["MiniMax-M4", "DeepSeek-Flash"]):
        for j, server in enumerate(QUESTIONS):
            modes = ["native", "shell"]
            schedule = order(i, j) if sys.argv[1] == "--three" else (modes[::-1] if (i+j)%2 else modes)
            for mode in schedule:
                print(json.dumps(trial(server, mode, model, key)), flush=True)
