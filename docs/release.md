# Aru Shell 0.4.0

Give a model one command menu, keep execution in your app.

- Pass multi-word text directly, such as `--query useMemo dependency array`. Unique flag spellings resolve to the original schema key. Ambiguous names and repeated fields remain errors.
- Pass arrays and objects as JSON without adding a second layer of quotes. Keep quotation marks around text containing literal flags.
- Try the offline Playground in English or Chinese. Open the attached HTML in a modern browser, paste a trusted tool catalog, tune the menu and inspect parsed arguments. No API key needed.
- Add application knowledge with `guidance` in Python or TypeScript. A group note follows its actions into help. It does not grant access.
- Compare native tools, deferred schemas and commands in [six model/task triples](../benchmarks/README.md). All finished. The command condition used the fewest input tokens and the most output tokens in this run.

### Install from release files

```sh
python -m pip install ./aru_shell-0.4.0-py3-none-any.whl
npm install ./aru-shell-0.4.0.tgz
```

Choose the package for your language. Python requires 3.10+, TypeScript uses Node.js 22+ and ESM. Installation may download dependencies. The standalone HTML bundles its dependencies. This release does not run commands or manage permissions.
