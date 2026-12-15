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

### Three-way study · December 15, 2026

[18 trial records](three-20261215.jsonl) · [Deferred catalog](discovery.py) · [Offline scaling](scale.py)

Run the command above with **--three instead of --live** to spend up to 108 requests. This is a fresh experiment, separate from the first two-way trial. Each of the six model/task pairs used a different permutation of the three conditions. State resets for every trial. The deferred condition shows the names and short descriptions of every available tool. A single prepare_tools call can select multiple schemas, which are appended to the next request and stay available during that task. Aru Shell uses the automatic menu with no manual tuning.

| Six tasks per mode | Native | Deferred | Aru Shell |
|---|---:|---:|---:|
| Passed | 6 | 6 | 6 |
| First inputs, summed | 17,918 | 4,032 | 4,508 |
| All input tokens | 76,473 | 40,319 | 25,318 |
| Uncached input tokens | 10,273 | 11,923 | 2,898 |
| Output tokens | 1,840 | 2,021 | 2,601 |
| Requests | 23 | 27 | 24 |
| Tool errors | 1 | 0 | 2 |
| Cumulative wall time (s) | 29.82 | 37.05 | 37.47 |

All 74 requests count, including failed attempts. MiniMax issued an invalid command in the Git trial and recovered. The filesystem simulator did not implement get_file_info (native) or directory_tree (Shell). These count as errors, not as evidence of parser failures. The deferred approach had the smallest initial payload. Shell had the fewest total input tokens but the highest output and wall time. Service caches and timing vary. The sample cannot establish pricing, speed or success rates in general.

### When the menu costs more

[Scaling script](scale.py), compact function arrays measured with o200k_base. Synthetic two-parameter definitions, no messages and no execution. The fourth column counts the updated deferred catalog after selecting one tool. It excludes the earlier request and the preparation receipt.

| Functions | Native | Deferred initially | Deferred after loading one | Shell |
|---:|---:|---:|---:|---:|
| 1 | 60 | 87 | 145 | 106 |
| 5 | 292 | 135 | 193 | 170 |
| 20 | 1,162 | 315 | 373 | 410 |
| 50 | 2,902 | 675 | 733 | 890 |
| 100 | 5,802 | 1,275 | 1,333 | 1,690 |
| 200 | 11,602 | 2,475 | 2,533 | 3,290 |

With one tiny function, native wins. With a large catalog and mostly casual conversation, a deferred directory may fit better. Measure the whole interaction on your own workload.
