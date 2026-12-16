# <img src="docs/mark.svg" width="36" alt=""> Aru Shell

[简体中文](README.zh-CN.md) · [Playground](playground/README.md) · [Python](#python) · [TypeScript](#typescript) · [Benchmarks](#what-we-measured) · [MIT](LICENSE)

**Aru Shell is a tool interface adapter for language models.** It reduces the context spent on tool definitions while keeping every authorized action visible and callable without a mandatory discovery round trip.

Pass in your existing function definitions, including OpenAI-style function calling tools or MCP tool definitions. Aru Shell:

- Converts the definitions into a compact command menu.
- Exposes one function, `aru`, to receive commands from the model.
- Lists every action your application has authorized for the current request.
- Lets the model call an action directly or look up its parameters with `--help`.
- Parses the command and returns the original function name and validated arguments.

Your application keeps its existing business logic, permission checks and execution path. The model needs no access to a system shell.

The design reuses command-line conventions many models already know. The menu shows common usage up front, so the model only needs to request the full schema when it lacks a detail.

[![Try a local tool catalog and see the menu and validated call side by side](docs/playground.png)](playground/README.md)

**[Try the offline Playground](playground/README.md)** · Paste trusted schemas, compare token estimates and edit the names your model sees. No API key required.

## How it works

For example, a notes app can expose its existing `findNotes` function as `note find`. The model can search immediately or ask for help at either level.

```text
aru note find --q white windmill      ← ready to call
aru note --help                       ← group signatures
aru note find --help                  ← original description and schema
```

Each line is an independent alternative. No setup call is required.

![A Git MCP tool definition becomes a short command. Parsing it returns git_show with the original repo_path and revision.](docs/preview.gif)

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

## Reuse what models know. Teach them what only your app knows.

We look at how different models reason and what they try, especially when the same habits show up across models. If several models reach for `--help` when they encounter an unfamiliar command, make sure it tells them how to use it.

When someone says “I just got off work and want to flop on the couch,” one model might look up how they usually unwind. Another might reply right away. The environment should make memory search easy to find and its results easy to understand. Each model decides whether to look anything up.

A model can guess what “write” does. It cannot know that your app includes one kind of memory in every conversation while a diary is read on demand.

```python
from aru_shell import ToolCLI

catalog = [{"name": name, "inputSchema": {"type": "object",
            "properties": {"text": {"type": "string"}}, "required": ["text"]}}
           for name in ["saveFact", "writeDiary"]]
cli = ToolCLI(catalog, aliases={"saveFact": "memory write", "writeDiary": "diary write"},
              guidance={"memory": "Included on every turn. Save stable facts here.",
                        "diary": "Read on demand. Use for today's experiences."})
print(cli.menu)
```

Guidance uses **visible paths after aliasing**. A group note appears once in the menu and in that group's help. An action note appears in its own and its parent group's help. Unknown paths are rejected. Pass only the configuration relevant to this turn. Prefer a brief note that changes the choice between actions.

### Choose what stays visible

| Option | Example | Effect |
| --- | --- | --- |
| aliases | `{"findNotes": "note find"}` | Group actions under names the model knows. |
| hints | `{"findNotes": "Find saved notes by title"}` | Replace the default 64-character summary. |
| guidance | `{"note": "Notes are private to this room."}` | Explain one group or action. |
| detail | `"key"` | `compact` (default) shows required flags, `full` adds all optional flags and `key` selects common switches. |
| visible | `{"findNotes":["limit"]}` | Override the optional flags for one original tool name. An empty list hides them all. |
| expanded | `["findNotes"]` | Show optional arguments up front. |
| server | `"notebook"` | Keep a caller-supplied routing label on parsed calls. |

Key mode selects booleans, enums and fields named query, filter, mode, scope, format, direction, range or target (case, hyphens and underscores ignored). Use `visible` or `expanded` per tool, never both for the same name. All options remain available in help and validation. Use guidance for product rules the model cannot infer.

The parser accepts a missing final quote on a plain multiword string in q, query, text, body, message, title or content. A second quote, escape, flag or separator prevents this repair. A unique nearby flag spelling produces a suggestion only.

Leave options out to keep the original names. Each instance represents one catalog. Use a separate instance per MCP server or build a collision-free host registry. Do not send two tools both named aru. Duplicate names and ambiguous aliases are rejected. Empty catalogs send no tools.

### Be flexible about syntax. Be precise about intent.

For a tool with a string ID, `aru files read --id 001` and `aru files read --id=001` both refer to `001`. The parser preserves the leading zeros. If a model asks to delete “Night Flight” and two files share that title, the host should show both paths and ask which file it means before proceeding.

### Input rules

- Send one action per call. The leading `aru` is optional. String flags preserve leading zeros. Use `--id=--help` for literal values beginning with two dashes.
- String flags accept phrases up to the next bare flag. For example, `--query useMemo dependency array --limit 3` preserves the whole search phrase. Quote literal flags, separators, or text that spans lines. Unclosed quotes are errors.
- Exact flag names win. Otherwise, case, hyphens and underscores can vary when exactly one declared field matches. If the schema has both `pageID` and `page_id`, use an exact spelling. Duplicate flags, including aliases, are rejected. Action paths and JSON keys stay exact.
- Use JSON numbers, booleans, arrays and objects. Both `--tags ["red", "blue"]` and `--tags '["red","blue"]'` work.
- For nested schemas, union types or awkward quoting, send a full object such as `aru note find {"q":"AA's notes"}`. Duplicate fields are rejected. Extra JSON properties follow the original schema.
- Use self-contained object schemas with local references. Both versions default to JSON Schema 2020-12. TypeScript also supports 2019-09 and draft-07. Avoid unsafe integers in JS. Use string IDs. Format annotations do not replace application checks.

## What we measured

We compared three ways to expose the same tools to MiniMax M4 and DeepSeek Flash using the Python adapter. Each model did three tasks per mode. The Git, Filesystem and Memory MCP catalogs were tested separately. Each of the six triples ran in a different order. The models were live, and the tools operated on simulated state.

| Six tasks per mode | Native | Load on demand | Aru Shell |
| --- | ---: | ---: | ---: |
| Tasks passed | 6/6 | 6/6 | 6/6 |
| First inputs, summed | 17,918 | 4,032 | 4,508 |
| Total input tokens | 76,473 | 40,319 | 25,318 |
| Output tokens | 1,840 | 2,021 | 2,601 |
| Requests | 23 | 27 | 24 |
| Cumulative time | 29.82 s | 37.05 s | 37.47 s |

**66.9% less input than native in this run.** Loading tools on demand won on initial size. Native finished fastest. The command menu used the most output tokens. Small sample, one run per combination, uncontrolled caching. Measure your workload before predicting costs. [Method and limits](benchmarks/README.md) · [18 trial records](benchmarks/three-20261215.jsonl)

**When to skip the wrapper.** For a single short function, our example went from 60 to 106 tokens. For mostly idle conversations with hundreds of tools, a deferred directory may be a better fit.

**Watch the receipts.** In an [earlier two-way trial](benchmarks/paired-20261215.jsonl), DeepSeek read the entire graph instead of opening one person. On a separate synthetic graph with 1,002 people, replaying these two actions returned 87,173 versus 101 UTF-8 bytes. Prefer scoped reads where possible. For a couple of tiny functions, the command wrapper itself can also cost more than native tools.

[Third-party MCP checks](benchmarks/README.md#third-party-server-check--2026-12-15) · Both SDKs parsed 134 actions across Playwright, Chrome DevTools, Excel, Notion and Context7. The first three also ran against isolated local fixtures.

**First decisions on external tools:** In a [separate 60-request test](benchmarks/README.md#external-catalogs--first-decisions-december-15-2026), native tools gave 14/20 direct hits, the automatic menu 11/20 and a menu with application notes 12/20. A direct hit excludes preliminary lookups. No actions ran. Check argument quality alongside size.

[Four menus, end to end](benchmarks/menus-050.md) · Compare first decisions, final answers and total request costs. Switch A–D in the Playground to try them locally.

[0.4.0 follow-up](benchmarks/selection-040.md) · The new sample scored 15/20 native, 11/20 automatic and 15/20 guided. Replaying the same command responses with both parsers isolated two extra direct hits from parsing alone.

## Reproduce

From the repository root, after installing the library:

```sh
python -m unittest discover -s tests
python examples/size.py
(cd typescript && npm ci && npm test)
```

[Benchmark instructions](benchmarks/README.md) cover offline replay, schema sources and the opt-in live run. No API key is needed for the unit tests or replay.

## Why we built it

Every time a smarter coding model arrived, I asked it to help shrink the tool catalog. One of them checked the Git history and discovered its predecessors had already tried both of its ideas. In the opposite order.

[Read the development story](docs/story.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md)

Born in Aru, a little world designed for humans and AI alike.
