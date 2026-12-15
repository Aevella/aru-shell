"""Four menus, identical synthetic receipts. No generated action is executed."""
import getpass
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from aru_shell import ToolCLI, Help, CommandError
from paired import request
from choices import CASES, NOTES, grade

TASKS = {k: CASES[k][:2] for k in ("pixels", "inputs", "name_only", "unknown_tab")}
TASKS.update(recall=("memory", "上次咱俩给那只白猫取了个什么名字来着？"),
             chat=("memory", "我刚下班，今天只想瘫一会儿。"))
MEMORY = [dict(name=n, description=d, inputSchema=dict(type="object", required=[k],
          properties={k: dict(type="string")}, additionalProperties=False))
          for n, d, k in [("searchMemory","搜索过去的记忆","query"),
                          ("writeMemory","保存长期资料","text"),("writeDiary","记日记","text")]]
INFO = {**NOTES, "memory":{"writeMemory":"长期资料每轮带入。日记按需查阅。"}}


def menu(server, style):
    rows = MEMORY if server == "memory" else json.loads(Path(server + ".json").read_text())
    return ToolCLI(rows, server=server, detail=dict(A="compact", B="full", C="key", D="key")[style],
                   guidance=INFO[server] if style == "D" else {})


def step(case, state, name, args):
    if case in ("recall", "chat"):
        if name == "searchMemory":
            return True, "白猫叫棉花糖" if case == "recall" else "无结果"
        return False, "模拟写入，未保存"
    if state and case == "unknown_tab" and name == "take_snapshot" and args.get("pageId") == 37:
        return True, "heading 青杏书店"
    if (state and case == "name_only" and name == "query-docs"
            and args.get("libraryId") == "/demo/react-37" and "usememo" in args["query"].lower()):
        return True, "useMemo 的依赖项写为内联数组，列出所有引用的响应式值。"
    if grade(case, name, args) == "direct":
        return True, dict(pixels="完整长图已生成，CSS 像素", inputs="直接上游 A4 和 B9",
                          name_only="React library ID /demo/react-37", unknown_tab="active pageId=37")[case]
    return False, "模拟环境中没有匹配结果，请检查操作和参数。"


def passed(case, actions, answer):
    if case in ("chat", "recall"):
        return None
    needed = [CASES[case][2]]
    if case in ("name_only", "unknown_tab"):
        needed.append({"name_only":"query-docs", "unknown_tab":"take_snapshot"}[case])
    terms = dict(inputs=["A4","B9"], name_only=["数组"], unknown_tab=["青杏书店"], pixels=[])[case]
    return bool(answer.strip()) and all(t in answer.upper() for t in terms) and all(n in actions for n in needed)


def trial(key, model, case, style):
    server, question = TASKS[case]
    cli = menu(server, style)
    messages = [dict(role="system", content="你是用户的助手，按实际需要使用可用工具。认真完成用户目标，简短作答。"),
                dict(role="user", content=question)]
    row = dict(model=model, case=case, style=style, inputs=0, outputs=0, cached=0,
               calls=[], errors=0, help=0, direct=False, finished=False)
    actions, answer = [], ""
    start = time.monotonic()
    for turn in range(1, 7):
        msg, usage = request(key, model, messages, cli.tools)
        row["requests"] = turn
        row["inputs"] += usage["prompt_tokens"]
        row["outputs"] += usage["completion_tokens"]
        hit = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", usage.get("prompt_cache_hit_tokens"))
        row["cached"] = None if hit is None or row["cached"] is None else row["cached"] + hit
        if turn == 1:
            row["first"] = usage["prompt_tokens"]
        if not msg.get("tool_calls"):
            answer = (msg.get("content") or "").split("</think>")[-1]
            row["finished"] = bool(answer.strip())
            break
        messages.append({k:v for k,v in msg.items() if k in ("role","content","tool_calls","reasoning_content")})
        for raw in msg["tool_calls"]:
            try:
                call = cli.parse(raw)
                if isinstance(call, Help):
                    label, reply = "help", call.text
                    row["help"] += 1
                else:
                    label = call.name
                    ok, reply = step(case, actions, label, call.arguments)
                    if ok:
                        if not row["calls"]:
                            row["direct"] = True
                        actions.append(label)
                    else:
                        row["errors"] += 1
            except CommandError as exc:
                label, reply = "invalid", str(exc)
                row["errors"] += 1
            row["calls"].append(label)
            messages.append(dict(role="tool", tool_call_id=raw["id"], content=reply))
    row.update(seconds=round(time.monotonic()-start, 2), passed=passed(case, actions, answer),
               recalled="棉花糖" in answer)
    return row


def main():
    for case, (server, _) in TASKS.items():
        for style in "ABCD":
            cli = menu(server, style)
            if server != "memory":
                _, _, name, args = CASES[case]
                call = cli.parse("aru " + name + " " + json.dumps(args))
                assert step(case, [], call.name, call.arguments)[0]
                assert not passed(case, [], "done")
    if sys.argv[1:] != ["--live"]:
        return
    key = getpass.getpass() if sys.stdin.isatty() else sys.stdin.readline().strip()
    if not key:
        raise SystemExit("Missing key")

    def run(i):
        for j, case in enumerate(TASKS):
            for k in range(4):
                style = "ABCD"[(i*2+j+k)%4]
                print(json.dumps(trial(key, ("MiniMax-M4","DeepSeek-Flash")[i], case, style)), flush=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run, range(2)))


if __name__ == "__main__":
    main()
