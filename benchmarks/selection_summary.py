"""Validate and summarize complete first-decision trials."""
from collections import Counter
from pathlib import Path
import json
import sys

from choices import CASES, NOTES

modes = ("native", "auto", "guided")
models = ("MiniMax-M4", "DeepSeek-Flash")
path = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("selection-20261215.jsonl")
rows = [json.loads(line) for line in path.read_text().splitlines()]
expected = {(model, case, mode) for model in models for case in CASES for mode in modes}
assert len(rows) == len(expected)
assert {(r["model"], r["case"], r["mode"]) for r in rows} == expected
assert all(r["server"] == CASES[r["case"]][0] for r in rows)
for server in NOTES:
    print(server, *(sum(r["server"] == server and r["mode"] == mode and r["outcome"] == "direct"
                        for r in rows) for mode in modes))
for mode in modes:
    sample = [r for r in rows if r["mode"] == mode]
    print(mode, sum(r["inputs"] for r in sample), sum(r["outputs"] for r in sample),
          Counter(r["outcome"] for r in sample))
    for model in models:
        print(model, sum(r["model"] == model and r["outcome"] == "direct" for r in sample))
