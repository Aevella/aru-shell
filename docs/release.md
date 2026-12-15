# Aru Shell 0.5.0

Give a model one command menu, keep execution in your app.

- Compare compact, full and key menus. Use `visible` for per-tool overrides and `guidance` for product rules. Existing defaults are unchanged.
- Toggle individual flags in the Playground, inspect the token difference, try a typo and copy a runnable Python or TypeScript example.
- Recover a missing trailing quote on simple multiword text fields. A single likely misspelling gets a suggested flag for retry.
- Review the [four-menu study](../benchmarks/menus-050.md) with separate first-step and final-answer checks.
- Pass multi-word text directly, such as `--query useMemo dependency array`. Unique flag spellings resolve to the original schema key. Ambiguous names and repeated fields remain errors.
- Pass arrays and objects as JSON without adding a second layer of quotes. Keep quotation marks around text containing literal flags.
- Try the offline Playground in English or Chinese. Open the attached HTML in a modern browser, paste a trusted tool catalog, tune the menu and inspect parsed arguments. No API key needed.
- Add application knowledge with `guidance` in Python or TypeScript. A group note follows its actions into help. It does not grant access.
- Compare native tools, deferred schemas and commands in [six model/task triples](../benchmarks/README.md). All finished. The command condition used the fewest input tokens and the most output tokens in this run.

### Install from release files

```sh
python -m pip install ./aru_shell-0.5.0-py3-none-any.whl
npm install ./aru-shell-0.5.0.tgz
```

Choose the package for your language. Python requires 3.10+, TypeScript uses Node.js 22+ and ESM. Installation may download dependencies. The standalone HTML bundles its dependencies. This release does not run commands or manage permissions.
