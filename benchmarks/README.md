# Benchmark notes

Run from the repository root with curl, Node.js 22+, npm and uv installed. Use a new disposable directory for each run. Setup downloads dependencies, a pinned Git schema snapshot and the o200k_base vocabulary. Filesystem and Memory run locally against an empty directory for tools/list only.

```sh
BUILD_SCRATCH_ROOT="$(mktemp -d)" sh benchmarks/run.sh --cross
```

Remove the temporary directory after the run. Omit --cross for just the Python size and parsing checks. [Catalog counts](check.py) use compact UTF-8 JSON. [Offline replay](replay.py) checks synthetic state in Python. [TypeScript](replay.mjs) independently parses the same commands against the original schemas and compares the menus, help and resolved arguments. No provider is contacted during replay.

### Live model calls (optional, consumes quota)

```sh
BUILD_SCRATCH_ROOT="$(mktemp -d)" sh benchmarks/run.sh --live
```

Enter a MiniMax China subscription key at the hidden prompt. The runner calls api.minimax.cn with MiniMax-M4 and DeepSeek-Flash. Each model runs each of three tasks once per mode. Order alternates by task and model. Each trial stops after six requests, at most 72 total. It sends public tool definitions, synthetic tasks and simulated tool results. It prints aggregate counters and action names. Model responses are not saved.

[Recorded sample](paired-20261215.jsonl) · [Driver](paired.py) · [Fixtures and grades](scenarios.py)

The tasks specify the operation and order. They measure following explicit directions. They do not test spontaneous discovery. Only task-relevant calls are simulated. Unavailable actions produce errors. The live run uses the Python library. Running --cross does not repeat the model experiment.
