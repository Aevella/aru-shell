# Aru Shell

**Give a model a command line without giving it a system shell.**

[简体中文](README.zh-CN.md) · [Python](#python) · [TypeScript](#typescript) · [Benchmarks](#what-we-measured) · [MIT](LICENSE)

Aru Shell turns a catalog of functions into one tool called `aru`. The model sees every admitted action, calls familiar ones directly and asks for details with `--help`. Your application gets the original function name and validated arguments.

![A Git MCP tool definition becomes a short command. Parsing it returns git_show with the original repo_path and revision.](docs/preview.gif)

## Why this exists

In Aru, a chat app, even a casual greeting could carry instructions for dozens of tools. Hiding them saved space, but sometimes the model needed an extra round trip just to learn how to act.

We borrowed an interaction models already know. Keep a short menu in sight. Let them look up the long version when they need it.

```text
aru note find --q 'white windmill'    ← ready to call
aru note --help                       ← group signatures
aru note find --help                  ← original description and schema
```

Each line is an independent alternative. No setup call is required.

## Python

From the repository root, run `python -m pip install .` with Python 3.10+ in a virtual environment.

```python
from aru_shell import ToolCLI

tools = [{
    "name": "findNotes",
    "description": "Search notes by title.",
    "inputSchema": {
        "type": "object",
        "properties": {"q": {"type": "string"}},
        "required": ["q"],
    },
}]
cli = ToolCLI(tools, aliases={"findNotes": "note find"})
print(cli.menu)  # note find --q string · Search notes by title.
call = cli.parse("aru note find --q 'white windmill'")
assert call.name == "findNotes" and call.arguments == {"q": "white windmill"}
```

Try [a complete function-call round trip](examples/demo.py) with `python examples/demo.py`.

## TypeScript

Node.js 22+, ESM. Run `cd typescript && npm ci && npm run build && node demo.mjs` from the repository root. For a separate application, run `npm pack` in that directory, then install the resulting local tarball in your application.

```ts
import { ToolCLI } from "aru-shell";

const cli = new ToolCLI([{
  name: "findNotes",
  description: "Search notes by title.",
  inputSchema: {
    type: "object", properties: { q: { type: "string" } }, required: ["q"]
  }
}], { aliases: { findNotes: "note find" } });

const result = cli.parse("aru note find --q 'white windmill'");
if (result.kind === "call") console.log(result.name, result.arguments);
```

## Connect your tool loop

Start with the functions your application has already admitted. Pass a plain array of Chat Completions functions, Responses functions or MCP tool definitions. Convert SDK objects to plain data first. Keep provider-specific built-ins separate.

| Step | Python | TypeScript |
| --- | --- | --- |
| Send Chat Completions tools | `cli.tools` | `cli.tools` |
| Send Responses tools | `cli.responses_tools` | `cli.responsesTools` |
| Parse one complete call | `cli.parse(raw)` | `cli.parse(raw)` |
| Return help locally | `isinstance(result, Help)` | `result.kind === "help"` |
| Match tool output to request | `result.call_id` | `result.callId` |

1. Keep the original catalog snapshot for the whole turn. Assemble streamed arguments before parsing. Accept a raw command, a single-field command object, or the provider's function-call envelope.
2. Return help or a sanitized `CommandError` to the model with the original call ID. Never dispatch help.
3. For a call, check the current server, target, permissions and approval policy. Invoke your existing handler with `result.name` and `result.arguments`. Return its receipt under the original call ID.

**Keep commands out of system shells.** This library never starts a process, executes a function or connects to an MCP server. Trust and review the definitions you expose. Help includes their full descriptions and schemas. Never put secrets in them.

### Choose what stays visible

| Option | Example | Effect |
| --- | --- | --- |
| aliases | `{"findNotes": "note find"}` | Group actions under names the model knows. |
| hints | `{"findNotes": "Find saved notes by title"}` | Replace the default 64-character summary. |
| expanded | `["findNotes"]` | Show optional arguments up front. |
| server | `"notebook"` | Keep a caller-supplied routing label on parsed calls. |

Leave options out to keep the original names. Each instance represents one catalog. Use a separate instance per MCP server or build a collision-free host registry. Do not send two tools both named aru. Duplicate names and ambiguous aliases are rejected. Empty catalogs send no tools.

### Input rules

- Send one action per call. The leading `aru` is optional. String flags preserve leading zeros. Use `--id=--help` for literal values beginning with two dashes.
- Quote spaces. For arrays or objects use single-quoted JSON such as `--tags '["red","blue"]'`. Use JSON booleans and numbers.
- For nested schemas, union types or awkward quoting, send a full object such as `aru note find {"q":"AA's notes"}`. Duplicate fields are rejected. Extra JSON properties follow the original schema.
- Use self-contained object schemas with local references. Both versions default to JSON Schema 2020-12. TypeScript also supports 2019-09 and draft-07. Avoid unsafe integers in JS. Use string IDs. Format annotations do not replace application checks.

## What we measured

We ran six pairs of tasks using MiniMax M4 and DeepSeek Flash with the Python adapter. Each task used one of three separate MCP catalogs. The 39 definitions came from [Git](https://github.com/modelcontextprotocol/servers/blob/172e0d52ae4add9ce7bbade3bfa842fce34157ce/src/git/tests/snapshots/list_tools.json), [Filesystem](https://www.npmjs.com/package/@modelcontextprotocol/server-filesystem/v/2.4.3) and [Memory](https://www.npmjs.com/package/@modelcontextprotocol/server-memory/v/2.2.3). Calls went to isolated simulators. We checked the final state, the order of operations and answer keywords.

| Across six tasks per mode | Native | Aru Shell |
| --- | ---: | ---: |
| Tasks passed | 6/6 | 6/6 |
| Input tokens, including follow-ups | 63,521 | 19,701 |
| Output tokens | 1,371 | 1,643 |
| Model requests | 20 | 21 |

**69% less input in this sample.** One run per combination, no cache controls, one incomplete cache report. Output and request counts increased. This is a small feasibility check, not a billing or accuracy guarantee. [Raw counts and action traces](benchmarks/paired-20261215.jsonl) · [Scoring](benchmarks/scenarios.py)

**Watch the receipts.** In one trial, DeepSeek read the entire graph instead of opening one person. On a separate synthetic graph with 1,002 people, replaying these two actions returned 87,173 versus 101 UTF-8 bytes. Prefer scoped reads where possible. For a couple of tiny functions, the command wrapper itself can also cost more than native tools.

## Reproduce

From the repository root, after installing the library:

```sh
python -m unittest discover -s tests
python examples/size.py
(cd typescript && npm ci && npm test)
```

[Benchmark instructions](benchmarks/README.md) cover offline replay, schema sources and the opt-in live run. No API key is needed for the unit tests or replay.

Born in Aru, a little world designed for humans and AI alike.
