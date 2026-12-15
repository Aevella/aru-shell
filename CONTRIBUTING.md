# Contributing

Start with a small example. Show the tool definition, the command, what you expected and what happened. Use invented data and redact keys, private paths, model transcripts and account identifiers. For sensitive issues see [SECURITY.md](SECURITY.md).

- Run the [Python and TypeScript checks](README.md#reproduce). Add common parser cases to tests/contract.json. Include both a successful call and the closest failure that must not execute.
- For parser changes, pair two equivalent spellings that should resolve to the same call with a nearby ambiguous case that must stay unresolved. Keep permissions and approvals in the host. An error should identify the field and show a usable correction.

- If you change model-visible wording, show the menu before and after. If you report cost savings, include the task, request count and final state. The [offline replay](benchmarks/README.md) is sufficient for ordinary fixes. Live calls cost money and are optional.
- Build the [Playground](playground/README.md) after parser or browser changes. Check copy, help, malformed input, and recovery. No network dependency at runtime.
- Keep your PR focused. Include verification and any known limitations. Contributions use the project's MIT terms.
