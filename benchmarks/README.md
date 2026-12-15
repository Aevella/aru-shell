# Benchmark notes

The original studies below used the 0.3.0 parser and prompt. Version 0.4.0 accepts unquoted phrases and unique flag aliases and updates the menu instructions. Re-running the scripts measures the current version. The [0.4.0 rerun](selection-040.md) keeps the original results intact. On the same 40 new command responses, the old parser produced 24 direct hits and the new parser 26. Both gains were MiniMax library lookups. The [offline summary](compare_summary.py) compares both experiments without making model calls.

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

### Third-party server check · 2026-12-15

Five separate stdio sessions, no accounts or model calls. The two columns count tokens in compact JSON function arrays (o200k_base), one server at a time. No hand-written aliases or hints. The native side uses the name, description and input schema. The last column is the largest single action help receipt, measured as a JSON object with role and content. It excludes the request, the call ID and later messages.

| Server | Actions | Native | Shell | Reduction | Descriptions shortened | Largest help |
|---|---:|---:|---:|---:|---:|---:|
| [Playwright 0.0.87](https://www.npmjs.com/package/@playwright/mcp/v/0.0.87) | 25 | 4,193 | 553 | 86.8% | 10 | 403 |
| [Chrome DevTools 1.16.0](https://www.npmjs.com/package/chrome-devtools-mcp/v/1.16.0) | 37 | 7,774 | 1,010 | 87.0% | 25 | 637 |
| [Excel 2.5.4](https://pypi.org/project/excel-mcp-server/2.5.4/) | 46 | 13,514 | 1,466 | 89.2% | 36 | 2,109 |
| [Notion 2.6.2](https://www.npmjs.com/package/@notionhq/notion-mcp-server/v/2.6.2) | 24 | 17,283 | 737 | 95.7% | 8 | 1,411 |
| [Context7 4.9.9](https://www.npmjs.com/package/@upstash/context7-mcp/v/4.9.9) | 2 | 1,221 | 147 | 88.0% | 2 | 639 |

Python and TypeScript agreed on all five menus. The 151 checks cover 134 action schemas recovered through help, 12 hand-written calls and five rejected inputs. Python also dispatched eight calls to three local servers. Both browser servers opened an isolated local page and returned the random marker in its accessibility snapshot. DevTools required a page ID from list_pages. Excel created a temporary workbook, wrote mixed text, numeric and boolean values, and read them back. An independent openpyxl read verified the values and types, including the string 001.

Notion and Context7 were initialized for catalog access only. Four local parses used their schemas. No calls were sent to their business APIs. No test here establishes model selection accuracy, billing or end-to-end savings. In particular, both Context7 descriptions were shortened on the first screen. Review which instructions a model needs before it selects an action.

To reproduce, use a fresh disposable directory, Chrome, Node.js 22+ with npm, uv and network access for package installation and token vocabulary. Set CHROME_PATH to the Chrome executable outside macOS. The runner starts real local MCP servers and two isolated headless browser sessions. Only run trusted package versions.

```sh
scratch=$(mktemp -d)
BUILD_SCRATCH_ROOT="$scratch" sh benchmarks/external.sh
```

Remove the temporary directory after inspection. The [session driver](external.py) writes local paths into the temporary replay file. Keep it out of source control.

### External catalogs · first decisions, December 15, 2026

[Questions, guidance and grading rules](choices.py) · [Driver](selection.py) · [60 records](selection-20261215.jsonl)

Each of two models received two independent prompts per service in each of three conditions. Each request used only one service's live tool definitions. Native sent the full schemas. Auto used the default command menu. Guided added short application notes to that same menu. The order rotated across prompts and reversed across models. No tool was executed, no account was connected to a business service and no follow-up was sent. These trials measure the first decision only.

A direct hit requires exactly one proposed call, the target action, a valid schema and the checked task parameters. Other actions, including sensible preparatory steps, do not count as direct hits. We do not check every optional flag. Invalid means at least one rejected call, including in a mixed batch. A help request mixed with another call counts as multiple. No original argument strings, provider responses or reasoning were retained.

| Direct hits out of four | Native | Auto | Guided |
|---|---:|---:|---:|
| Context7 | 4 | 2 | 2 |
| Notion | 4 | 4 | 4 |
| Excel | 0 | 1 | 0 |
| Playwright | 4 | 2 | 3 |
| Chrome DevTools | 2 | 2 | 3 |
| **Total out of 20** | **14** | **11** | **12** |
| Other single action | 6 | 2 | 4 |
| Multiple, all valid | 0 | 4 | 0 |
| At least one invalid | 0 | 3 | 4 |
| Input tokens | 222,742 | 23,038 | 23,889 |
| Output tokens | 1,821 | 2,305 | 2,127 |

MiniMax M4 had 7/4/4 direct hits, DeepSeek Flash 7/7/8. For Notion, both models distinguished Markdown from child blocks in all modes. Native took 89,103 input tokens across those four requests versus 4,418 for Auto. For Context7, all four MiniMax command attempts were rejected. The original run cannot distinguish field spelling from other parsing or validation failures. For Excel, all four native trials began by describing the workbook instead of directly tracing a formula. That may be reasonable in a real workflow. The one-hit difference between Auto and Guided is too small to establish a general improvement.

Recalculate the table with `python benchmarks/selection_summary.py`. Run `BUILD_SCRATCH_ROOT="$(mktemp -d)" sh benchmarks/selection.sh` to check the fixture shapes against the five catalogs without model calls. As with the external check, remove the disposable directory afterward. Adding --live spends MiniMax CN quota on up to 60 inferences. Each prompt/condition was sampled once. There are no completion or billing measurements here.

A separate --diagnose option on selection.sh repeats only previously rejected command trials from the recorded sample (seven requests, hard ceiling twelve). It consumes quota and reports tool and field names and error categories, omitting argument values. A fresh sample cannot recover the exact rejected calls from the original study.

#### Follow-up on the seven rejected inputs

[Fresh samples](followup-20261215.jsonl) used the same seven prompts and conditions. The diagnostic scans provider-visible reasoning for literal mentions of known tools and a fixed vocabulary, then compares them with the actual calls. It does not store reasoning text or argument values. A mention alone cannot establish intent. Do not pool these selected repeats with the original 60.

- Context7, MiniMax M4. Given a library ID, Auto issued a valid but redundant ID lookup. Guided mentioned and called query-docs with the correct flag names, but tokenization failed with an unclosed quote. With just a library name both modes called resolve-library-id. Both expected flags were present, yet the parser reported an unknown flag. The aggregate records do not identify which token failed.
- Excel. MiniMax mentioned trace_formula and precedents and passed the upstream task directly. For the downstream task it mentioned dependents and called describe_workbook first. DeepSeek proposed both describe_workbook and trace_formula in one response. All three Excel replies parsed in this repeat.
- An independent, deliberately unquoted query such as `--query useMemo dependency array` reproduces the unknown-flag error on the second word. Quoting the phrase or using the full JSON object works. This demonstrates a parser behavior, not the exact syntax used by the two rejected calls.

[Four menus, complete tasks and memory probes](menus-050.md) · 48 conversations across two models.
