import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { ToolCLI, CommandError } from "./dist/index.js";

const fixture = JSON.parse(readFileSync(new URL("../tests/contract.json", import.meta.url)));
const cli = new ToolCLI(fixture.tools, fixture.options);
test("shared menu and calls", () => {
  assert.equal(cli.menu, fixture.menu);
  for (const [input, name, args, callId] of fixture.valid) {
    assert.deepEqual(cli.parse(input), {kind:"call", name, arguments:args, server:"demo", callId});
  }
});
test("bad calls stay local", () => {
  for (const input of fixture.invalid) assert.throws(() => cli.parse(input), CommandError);
});
test("help, snapshot and wire shapes", () => {
  assert.equal(cli.responsesTools[0].name, "aru");
  assert.equal(cli.tools[0].function.name, "aru");
  for (const path of ["aru", "aru note", "aru note save"]) {
    assert.equal(cli.parse(path + " --help").kind, "help");
  }
  assert.match(cli.parse("note --help").text, /--rank/);
  assert.deepEqual(JSON.parse(cli.parse("note save --help").text.split("\n").at(-1)), fixture.tools[0].inputSchema);
  assert.deepEqual(new ToolCLI([]).tools, []);
  assert.throws(() => new ToolCLI([...fixture.tools, fixture.tools[0]]));
  const raw = structuredClone(fixture.tools);
  const snapshot = new ToolCLI(raw);
  raw[0].inputSchema.required = [];
  assert.throws(() => snapshot.parse("saveNote"), CommandError);
});
test("references, large numbers, and object keys", () => {
  const inputSchema = {type:"object",properties:{key:{$ref:"#/$defs/k"}},$defs:{k:{type:"string"}}};
  const catalog = new ToolCLI([{name:"get",inputSchema}]);
  assert.equal(catalog.parse('get {"key":"0001"}').arguments.key,"0001");
  assert.throws(() => catalog.parse('get {"key":3}'),CommandError);
  assert.throws(() => catalog.parse('get {"id":9007199254740993}'),CommandError);
  assert.throws(() => catalog.parse("get --constructor 1"),CommandError);
  assert.throws(() => new ToolCLI([{name:"get",inputSchema:{$ref:"https://invalid.example/foo"}}]));
});
test("scope product guidance to visible command paths", () => {
  const guidance = {note: "Visible in this room.", "note save": "Use for durable facts."};
  const menu = new ToolCLI(fixture.tools, {...fixture.options, guidance});
  assert.equal(menu.menu.split("Visible in this room.").length, 2);
  assert.match(menu.parse("note --help").text, /durable/);
  assert.match(menu.parse("note find --help").text, /Visible/);
  assert.doesNotMatch(menu.parse("note find --help").text, /durable/);
  assert.doesNotMatch(menu.parse("ping --help").text, /Visible/);
  assert.deepEqual(menu.parse("note save --id 001").arguments, {id:"001"});
  assert.throws(() => new ToolCLI(fixture.tools, {...fixture.options, guidance:{saveNote:"hidden"}}));
});
test("resolve unique aliases, keep exact names and reject collisions", () => {
  const properties = Object.fromEntries(["libraryId","pageID","page_id","query"].map(k=>[k,{type:"string"}]));
  const menu = new ToolCLI([{name:"find",inputSchema:{type:"object",properties}}]);
  for (const key of ["libraryId","library-id","library_id","LIBRARYID"]) {
    assert.deepEqual(menu.parse("find --query useMemo dependency array --"+key+" 001").arguments,
      {query:"useMemo dependency array", libraryId:"001"});
  }
  assert.deepEqual(menu.parse("find --pageID 001 --page_id 002").arguments,{pageID:"001",page_id:"002"});
  assert.throws(()=>menu.parse("find --page-id 001"), /Ambiguous.*pageID.*page_id/);
  assert.throws(()=>menu.parse("find --library-id A --libraryId B"), /Repeated.*libraryId/);
  assert.throws(()=>menu.parse("find --query 'open --libraryId X"), /Unclosed quote in --query/);
});
test("key flags and explicit overrides affect only the menu", () => {
  const build = options => new ToolCLI(fixture.tools, {...fixture.options,...options});
  assert.match(build({detail:"key"}).menu, /--pin boolean --mode \["keep","replace"\] …/);
  assert.match(build({detail:"full"}).menu, /--rank integer/);
  const custom = build({visible:{saveNote:["rank"]}});
  assert.ok(custom.menu.includes("[--rank integer …]"));
  assert.equal(custom.parse("note save --id a --pin true").arguments.pin, true);
  assert.throws(()=>build({visible:{saveNote:["id"]}}));
  assert.throws(()=>custom.parse("note save --id a --rnak 1"), /Did you mean --rank/);
});
