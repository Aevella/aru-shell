# Aru Shell Playground

[Build the standalone HTML](#build) and open it in a browser. The Playground uses sample data and runs locally without an API key or a model connection.

A shows required flags, B shows every flag, C adds common switches to A and D starts with C plus your product guidance. Editing notes or toggling a flag activates D. Aliases and short descriptions are shared. The signed count compares the current payload with A. A flag edit within D also shows the change from the previous preview. Click Python or TypeScript to copy a runnable example including the catalog. Review it before sharing.

Select **Invalid flag** to insert a misspelled parameter name. Try `aru memory search --query 'white windmill` to see how a missing closing quote is handled.

1. Paste a function array, one function tool, an MCP tools/list result or a JSON-RPC envelope containing result.tools.
2. Choose **Tune menu** to edit aliases, descriptions, action guidance, group notes and optional flags. Copy the configuration as JSON. In Python, pass the decoded dictionary as keyword arguments. In TypeScript, use it as the second argument.
3. Select any command to open its help. In the sample, try `aru memory search --query white windmill --limit 3` in the input to see the original function name and arguments. The parser does not run the function.
4. Compare the generated menu with **Tool payload**. The estimate tokenizes both compact function arrays with o200k_base. Native tools are normalized to name, description and parameters. The numbers exclude messages, provider overhead, tool receipts and follow-up requests.

## Build

From the repository root with Node.js 22+:

```sh
(cd typescript && npm ci)
(cd playground && npm ci && npm run build)
```

The output is playground/dist/index.html. It bundles the same TypeScript parser as the package, a local tokenizer, dependency notices and a worker. No third-party scripts or fonts load at runtime. A content policy blocks network connections. The worker uses Ajv to compile local validation functions. Use trusted schemas. Do not paste credentials. Reloading discards edits.
