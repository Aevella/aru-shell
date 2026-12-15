import {ToolCLI,keyOption} from "../typescript/src/index";
import {encode} from "gpt-tokenizer/encoding/o200k_base";

let cli: ToolCLI | undefined;
let last = "";
let preview:unknown;
let baseline="", baseCount=0;
const count = (obj:unknown) => encode(JSON.stringify(obj), {disallowedSpecial: new Set()}).length;
self.onmessage = ({data}) => {
  const {id, json, config, command} = data;
  try {
    const key = JSON.stringify([json,config]);
    if (key !== last || !cli) {
      const raw = JSON.parse(json);
      const input = Array.isArray(raw) ? raw : raw.tools ?? raw.result?.tools ?? [raw];
      if (!Array.isArray(input) || !input.length) throw new Error("Empty tool catalog");
      const native = input.map((t:any) => {
        const spec = t.function ?? t;
        const parameters = spec.inputSchema ?? spec.parameters ?? {type:"object", properties:{},additionalProperties:false};
        return {type:"function",function:{name:spec.name,description:spec.description ?? "",parameters}};
      });
      const next = new ToolCLI(input, config);
      const tools = next.tools;
      const stats = [count(native),count(tools)];
      const base = JSON.stringify([json, config.aliases, config.hints]);
      if(base!==baseline){
        baseCount=count(new ToolCLI(input,{aliases:config.aliases,hints:config.hints}).tools);
        baseline=base;
      }
      const keys=native.map(({function:f}:any)=>Object.keys(f.parameters.properties??{})
        .filter(k=>keyOption(k,f.parameters.properties[k])));
      preview={stats,menu:next.menu,tools,baseCount,keys};
      last = key;
      cli = next;
      self.postMessage({id,preview});
    } else if (data.refresh) self.postMessage({id,preview});
    try {
      self.postMessage({id,result:cli.parse(command)});
    } catch (e) {
      self.postMessage({id,parseError:String(e)});
    }
  } catch(e) {
    cli=undefined;
    self.postMessage({id,error:String(e)});
  }
};
