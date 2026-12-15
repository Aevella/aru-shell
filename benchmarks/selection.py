"""Single-decision comparison. Never executes a model-suggested action."""
import getpass
import json
import sys
from pathlib import Path
from time import monotonic

from jsonschema import validate, ValidationError

from aru_shell import ToolCLI, Help, CommandError
from paired import request
from choices import CASES, NOTES, grade

MODES = ("native", "auto", "guided")


def catalog(server, mode):
    rows = json.loads(Path(server + ".json").read_text())
    schemas = {row["name"]: row["inputSchema"] for row in rows}
    cli = ToolCLI(rows, server=server, guidance=NOTES[server] if mode == "guided" else {})
    native = [{"type": "function", "function": {
        "name": t["name"], "description": t["description"], "parameters": t["inputSchema"]
    }} for t in rows]
    return cli, schemas, native if mode == "native" else cli.tools


def evaluate(case, calls, mode, cli, schemas):
    if not calls:
        return "no_call", []
    names = []
    actions = []
    for raw in calls:
        try:
            if mode == "native":
                fn = raw["function"]
                name = fn["name"]
                args = json.loads(fn["arguments"])
                validate(args, schemas[name])
            else:
                parsed = cli.parse(raw)
                if isinstance(parsed, Help):
                    names.append("help")
                    continue
                name, args = parsed.name, parsed.arguments
            actions.append((name, args))
            names.append(name)
        except (ValidationError, CommandError, ValueError, KeyError, TypeError):
            names.append("invalid")
    if "invalid" in names:
        return "invalid", names
    if not actions:
        return "help", names
    if len(names) != 1:
        return "multiple", names
    return grade(case, *actions[0]), names


def main(observer=None):
    catalogs = {(s, mode): catalog(s, mode) for s in NOTES for mode in MODES}
    assert len(CASES) == 10
    for case, (s, question, name, args) in CASES.items():
        for mode in MODES:
            cli, schemas, _ = catalogs[s, mode]
            validate(args, schemas[name])
            assert grade(case, name, args) == "direct"
            assert cli.parse(f"aru {name} {json.dumps(args)}").arguments == args
            assert evaluate(case, [], mode, cli, schemas)[0] == "no_call"
    if sys.argv[1:] != ["--live"]:
        print("Checked all 10 fixtures against 5 live catalogs.")
        return
    key = getpass.getpass("MiniMax CN key: ") if sys.stdin.isatty() else sys.stdin.readline().strip()
    if not key:
        sys.exit("No key supplied.")
    for i, model in enumerate(["MiniMax-M4", "DeepSeek-Flash"]):
        for j, (case, (server, question, _, _)) in enumerate(CASES.items()):
            order = MODES if not i else MODES[::-1]
            k = j % 3
            for mode in order[k:] + order[:k]:
                cli, schemas, tools = catalogs[server, mode]
                messages = [{"role":"system","content":"你有一组可用工具。请按用户要求处理，使用需要的工具。"},
                            {"role":"user","content":question}]
                start = monotonic()
                msg, usage = request(key, model, messages, tools)
                elapsed = round(1000 * (monotonic() - start))
                outcome, names = evaluate(case, msg.get("tool_calls"), mode, cli, schemas)
                extra = observer(msg, case, mode, cli, schemas) if observer else {}
                print(json.dumps(dict(model=model, case=case, server=server, mode=mode,
                                      outcome=outcome, names=names, inputs=usage["prompt_tokens"],
                                      outputs=usage["completion_tokens"], ms=elapsed, **extra)), flush=True)


if __name__ == "__main__":
    main()
