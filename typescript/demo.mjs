import { ToolCLI } from "aru-shell";
const cli = new ToolCLI([{
  name: "findNotes", description: "Search notes by title.",
  inputSchema: {type: "object", properties: {q: {type: "string"}}, required: ["q"]},
}], {aliases: {findNotes: "note find"}});
console.log(cli.menu);
console.log(cli.parse("aru note find --q '白色风车'"));
