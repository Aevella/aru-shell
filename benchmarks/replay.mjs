import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {ToolCLI, CommandError} from "./dist/index.js";
const bundle = JSON.parse(readFileSync("replay.json"));
for (const [server, {tools, menu, cases}] of Object.entries(bundle)) {
  const cli = new ToolCLI(tools, {server});
  assert.equal(cli.menu, menu);
  for (const [text, expected] of cases) {
    if (expected.error) {
      assert.throws(() => cli.parse(text), CommandError);
      continue;
    }
    const result = cli.parse(text);
    if (expected.schema) {
      assert.deepEqual(JSON.parse(result.text.split("\n").at(-1)), expected.schema);
    } else if (expected.help) {
      assert.equal(result.text, expected.help);
    } else {
      assert.equal(result.kind, "call");
      assert.equal(result.server, server);
      assert.equal(result.name, expected.name);
      assert.deepEqual(result.arguments, expected.args);
    }
  }
  console.log(server, cases.length, "cross-language checks passed");
}
