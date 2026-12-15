"""Optional follow-up sampling. Print argument shapes, never values or thought text."""
import getpass
import json
import re
import sys
from pathlib import Path

from aru_shell import CommandError
from choices import CASES
from paired import request
from selection import catalog, evaluate


def identifier(value):
    return value if re.fullmatch(r"[A-Za-z][\w.-]{0,55}", value) else "?"


def shape(raw, cli, schemas):
    fn = raw.get("function", {})
    info = {"function": identifier(fn.get("name", ""))}
    try:
        obj = json.loads(fn.get("arguments", ""))
    except (ValueError, TypeError):
        return dict(info, issue="bad envelope JSON")
    if not isinstance(obj, dict):
        return dict(info, issue="non-object arguments")
    info["fields"] = [identifier(k) for k in obj]
    text = obj.get("command")
    if not isinstance(text, str):
        return info
    text = text.strip().removeprefix("aru ").lstrip()
    action = (text.split() or [""])[0]
    info["action"] = identifier(action)
    tail = text[len(action):].strip()
    info["flags"] = re.findall(r"(?:^|\s)--([a-zA-Z0-9_.-]+)", tail)
    if tail.startswith("{"):
        try:
            info["keys"] = [identifier(k) for k in json.loads(tail)]
        except ValueError:
            info["keys"] = ["malformed"]
    try:
        cli.parse(raw)
    except CommandError as e:
        msg = str(e)
        info["issue"] = next((reason for reason in (
            "Unknown flag", "Unknown action", "Missing", "Unclosed quote", "Repeated",
            "Expected valid JSON", "required property", "is not of type", "is not one of",
            "Additional properties", "Expected a call") if reason in msg), "other")
    if action in schemas:
        info["requires"] = schemas[action].get("required", [])
    return info


def main():
    if sys.argv[1:] != ["--live"]:
        sys.exit("Use --live for up to 12 follow-up requests.")
    records = Path(__file__).with_name("selection-20261215.jsonl").read_text().splitlines()
    rows = [json.loads(line) for line in records]
    tests = [r for r in rows if r["outcome"] == "invalid" and r["mode"] != "native"]
    if not tests:
        return
    key = getpass.getpass("MiniMax CN key: ") if sys.stdin.isatty() else sys.stdin.readline().strip()
    if not key:
        sys.exit("No key supplied.")
    for r in tests[:12]:
        model, mode, case = r["model"], r["mode"], r["case"]
        server, question, _, _ = CASES[case]
        cli, schemas, tools = catalog(server, mode)
        msg, usage = request(key, model, [
            {"role":"system","content":"你有一组可用工具。请按用户要求处理，使用需要的工具。"},
            {"role":"user","content":question}], tools)
        calls = msg.get("tool_calls") or []
        outcome = evaluate(case, calls, mode, cli, schemas)[0]
        print(json.dumps(dict(model=model, mode=mode, case=case, outcome=outcome,
                              shapes=[shape(call, cli, schemas) for call in calls],
                              inputs=usage["prompt_tokens"])), flush=True)


if __name__ == "__main__":
    main()
