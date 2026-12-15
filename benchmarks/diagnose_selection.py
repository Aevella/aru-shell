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


def signals(msg, schemas):
    """Record literal mentions in provider-visible reasoning, not the text itself."""
    items = []
    for k in ("reasoning_content", "reasoning", "thinking", "reasoning_details"):
        v = msg.get(k)
        if isinstance(v, str):
            items.append(v)
        if isinstance(v, list):
            items.extend(x.get("text", "") for x in v if isinstance(x, dict))
    items.extend(re.findall(r"<think>(.*?)</think>", msg.get("content") or "", re.S))
    text = " ".join(t for t in items if isinstance(t, str)).strip()
    cues = {
        "verify": r"确认|核实|核对|验证|ensure|verify|confirm|check",
        "structure": r"结构|工作表名|sheet names?|structure|metadata",
        "first": r"先|first|before",
        "parallel": r"同时|并行|parallel|simultaneous",
        "explicit_id": r"给出|已知|提供了|已提供|给了|explicit|provided|given",
        "syntax": r"语法|参数格式|syntax|quote|引号",
        "formula_input": r"precedents?|引用了|上游",
        "formula_output": r"dependents?|依赖于|下游",
        "full_page": r"fullPage|full.page|长图|整页|整个页面",
    }
    terms = list(schemas) + ["libraryId", "libraryName", "library-id", "library-name",
                            "precedents", "dependents", "all_levels", "all-levels",
                            "上游", "下游", "直接", "先确认", "先检查", "先看", "工作簿", "--help"]
    return {"available": bool(text), "cues": [k for k, pat in cues.items() if re.search(pat, text, re.I)],
            "mentions": [t for t in terms if re.search(
        r"(?<![a-zA-Z0-9_-])" + re.escape(t) + r"(?![a-zA-Z0-9_-])", text)]}


def spelling_probe(case, calls, mode, cli, schemas):
    """Probe a fixed set of flag spelling substitutions locally, without dispatch."""
    changes = {}
    def rename(match):
        value = match.group(1)
        alternate = {"library-id": "libraryId", "library-name": "libraryName",
                     "library_id": "libraryId", "library_name": "libraryName",
                     "all-levels": "all_levels"}.get(value)
        if not alternate:
            return match.group(0)
        changes[value] = alternate
        return "--" + alternate
    revised = []
    for raw in calls:
        try:
            obj = json.loads(raw["function"]["arguments"])
            obj["command"] = re.sub(r"(?<!\S)--([a-zA-Z0-9_-]+)(?=[=\s])", rename, obj["command"])
        except (KeyError, ValueError, TypeError):
            return None
        revised.append({"function":{"name": raw["function"]["name"], "arguments": json.dumps(obj)}})
    if changes:
        return {"changed": changes, "outcome": evaluate(case, revised, mode, cli, schemas)[0]}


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
                              public_signals=signals(msg, schemas),
                              spelling_probe=spelling_probe(case, calls, mode, cli, schemas),
                              inputs=usage["prompt_tokens"])), flush=True)


if __name__ == "__main__":
    main()
