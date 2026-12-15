# Aru Shell · TypeScript

A command menu for model tools, without a system shell. Node.js 22+, ESM.

```ts
import { ToolCLI, CommandError } from "aru-shell";

const cli = new ToolCLI([{
  name: "findNotes",
  description: "Search by title.",
  inputSchema: { type: "object", properties: { q: { type: "string" } }, required: ["q"] }
}], {aliases: {findNotes: "note find"}});
console.log(cli.tools);
const result = cli.parse("aru note find --q white windmill");
if (result.kind === "help") console.log(result.text);
else console.log(result.name, result.arguments);
```

Use cli.tools for Chat Completions or cli.responsesTools for Responses. Pass a complete function call, command string or {command} object to parse. Return help and sanitized CommandError messages locally. Match results using callId. Only the host can authorize and run the resolved action.

String flags accept spaces until the next bare flag. Quote literal flags. Names like --library-id match libraryId when unambiguous. Use exact spellings for colliding field names and raw JSON keys.

Use trusted JSON Schema object definitions with local references. Names must be unique. Use aliases for grouping, hints for short descriptions guidance for application rules keyed by visible command or group, and expanded for actions that should show optional arguments. Commands are plain data. Never execute them in a system shell.

MIT · Aru Shell contributors

Use `detail: "compact"` (default), `"full"` or `"key"` to choose which optional flags appear. Override individual tools with `visible: {findNotes: ["limit"]}` when their schema defines that optional flag. Use the original tool name and omit it from `expanded`. Help and validation keep the complete schema.
