"""Paired first-step analysis, including same-response offline replay."""
import json
from collections import Counter
from pathlib import Path
from choices import CASES, NOTES

HERE = Path(__file__).parent
MODES = ["native", "auto", "guided"]
MODELS = ["MiniMax-M4", "DeepSeek-Flash"]


def indexed(filename):
    rows = [json.loads(line) for line in (HERE / filename).read_text().splitlines()]
    result = {(r["model"], r["case"], r["mode"]): r for r in rows}
    assert len(result) == len(rows) == 60
    assert set(result) == {(m, c, v) for m in MODELS for c in CASES for v in MODES}
    assert all(r["server"] == CASES[r["case"]][0] for r in rows)
    return result


def report():
    old = indexed("selection-20261215.jsonl")
    new = indexed("selection-040-20261215.jsonl")
    assert all(r["replay_030"] == r["outcome"] for r in new.values() if r["mode"] == "native")
    print("model, scope, mode, original direct, replay direct, current direct, n, gained vs original, lost vs original")
    for model in [None, *MODELS]:
        for server in ([None] if model else [None, *NOTES]):
            for mode in MODES:
                keys = [k for k,r in new.items() if r["mode"] == mode and
                        (not model or r["model"] == model) and (not server or r["server"] == server)]
                before = {k for k in keys if old[k]["outcome"] == "direct"}
                replay = {k for k in keys if new[k]["replay_030"] == "direct"}
                after = {k for k in keys if new[k]["outcome"] == "direct"}
                print(model or "both", server or "all", mode, len(before), len(replay),
                      len(after), len(keys), len(after-before), len(before-after))
    for mode in MODES:
        rows = [r for r in new.values() if r["mode"] == mode]
        print(mode, Counter(r["outcome"] for r in rows), "input", sum(r["inputs"] for r in rows),
              "output", sum(r["outputs"] for r in rows))
    print("With public reasoning:", sum(r["public_signals"]["available"] for r in new.values()))
    for key, r in new.items():
        if r["outcome"] != r["replay_030"]:
            print("Same response:", key, r["replay_030"], "->", r["outcome"], r.get("previous_issues"))


if __name__ == "__main__":
    report()
