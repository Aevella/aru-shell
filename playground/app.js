"use strict";
const $ = id => document.getElementById(id);
const en = {
  offline:"Local only",heading:"Command menu preview",intro:"Paste tool definitions to see the commands and estimated token count.",
  native:"Native",change:"Tool tokens",json:"Tool JSON",design:"Tune menu",format:"Format",reset:"Reset",
  select:"Choose a tool",alias:"Command alias",hint:"Short description",teach:"Command guidance",
  compact:"A Compact",full:"B Full",key:"C Key",custom:"D Custom",broken:"Invalid flag",config:"Copy config",menu:"Menu",wire:"Tool payload",copy:"Copy",try:"Command parser",
  example:"Example",safe:"Parse only",run:"Parse",foot:"Estimates use compact JSON, tools only. Data stays on this page."
};
const labels = [...document.querySelectorAll("[data-i]")].map(el => [el,el.textContent]);
let english = !navigator.language.startsWith("zh");
const tr = (zh,other) => english ? other : zh;
let config, selected, rows = [], wire = false, preview, edited = false;
let mode="custom", beforeFlag;
function effective(){
  const {aliases,hints,visible,guidance}=config;
  return mode==="custom"?{aliases,hints,detail:"key",visible,guidance}:{aliases,hints,detail:mode};
}
function choose(next){
  if(mode!==next) beforeFlag=undefined;
  mode=next;
  for(const btn of document.querySelectorAll("[data-mode]")) btn.setAttribute("aria-pressed",String(btn.dataset.mode===mode));
}
function flags(){
  const index=rows.findIndex(t=>t.name===selected), row=rows[index];
  const spec=row?.inputSchema??row?.parameters??{};
  const keys=Object.keys(spec.properties??{}).filter(k=>!spec.required?.includes(k));
  const panel=$("flags");
  panel.replaceChildren();
  if(!keys.length)return;
  panel.append(tr("显示参数","Show flags"));
  for(const k of keys){
    const label=document.createElement("label"), box=document.createElement("input");
    label.className="check";box.type="checkbox";box.value=k;
    box.checked=mode==="full" || (mode!=="compact" &&
      ((mode==="custom" && config.visible[selected])||preview?.keys[index]||[]).includes(k));
    box.onchange=()=>{
      if(beforeFlag===undefined && mode==="custom") beforeFlag=preview?.stats[1];
      config.visible[selected]=Array.from(panel.querySelectorAll(":checked"),el=>el.value);
      edited=true;choose("custom");update();
    };
    label.append(box,"--"+k);panel.append(label);
  }
}
function exportCode(py){
  const raw=JSON.parse($("json").value);
  const input=Array.isArray(raw)?raw:raw.tools??raw.result?.tools??[raw];
  const data=JSON.stringify(JSON.stringify([input,effective()]));
  return py?'import json\nfrom aru_shell import ToolCLI\ntools, options = json.loads('+data+')\ncli = ToolCLI(tools, **options)\nprint(cli.menu)':
    'import { ToolCLI } from "aru-shell";\nconst [tools, options] = JSON.parse('+data+');\nconst cli = new ToolCLI(tools, options);\nconsole.log(cli.menu);';
}
let sentKey, timer, id = 0, worker, watchdog, toastTimer, resultText = "";
const decoder = Uint8Array.from(atob($("worker").textContent.trim()), x=>x.charCodeAt(0));
const url = URL.createObjectURL(new Blob([decoder], {type:"text/javascript"}));
const pretty = x => JSON.stringify(x,null,2);
const text = (el,str) => {$(el).textContent=str;};
function flash(s) {
  text("toast",s);
  $("toast").hidden=false;
  clearTimeout(toastTimer);
  toastTimer=setTimeout(()=>$("toast").hidden=true,2100);
}
function useLang() {
  document.documentElement.lang=english?"en":"zh-CN";
  for(const [node,zh] of labels) node.textContent=english?en[node.dataset.i]:zh;
  text("language",english?"中文":"EN");
  $("theme").title=tr("切换外观","Switch theme");
  $("json").placeholder=tr("粘贴工具 JSON","Paste tool JSON");
}
const string={type:"string"};
const make = (name,description,fields,optional={}) => ({
  type:"function",function:{name,description,parameters:{type:"object",properties:{...fields,...optional},
    required:Object.keys(fields),additionalProperties:false}}
});
function sample() {
  const s=tr;
  const input=[
    make("writeMemory",s("保存每次对话都需要记住的事实。","Keep an important fact for every turn, such as a food allergy."),{text:string},{pin:{type:"boolean"},tags:{type:"array",items:string}}),
    make("searchMemory",s("按关键词查找已有记忆，更新之前可以先查重。","Find existing memories by keyword before adding a fact."),{query:string},{limit:{type:"integer",minimum:1}}),
    make("writeDiary",s("记录今天的经历和感受。","Record today's experiences and feelings for later reading."),{title:string,body:string},{date:string}),
    make("readDiary",s("读取某一天的日记。","Read diary entries for one day."),{date:string}),
    make("openArchive",s("按标题读取一份长期资料。","Open long-term reference material by title."),{title:string}),
    make("listArchive",s("浏览长期资料标题。","List long-term reference titles."),{}, {page:{type:"integer"}})
  ];
  config={aliases:{writeMemory:"memory write",searchMemory:"memory search",writeDiary:"diary write",
    readDiary:"diary read",openArchive:"archive open",listArchive:"archive list"},hints:{},
    guidance:{memory:s("条目记忆每轮都会带入，日记仅在查询时读取。","Memory entries appear in every turn. Diary entries are retrieved on demand.")}, visible:Object.create(null)};
  $("json").value=pretty(input);
  $("json").scrollTop=$("json").scrollLeft=0;
  $("command").value=s("aru memory write --text '我对花生过敏'","aru memory write --text 'I am allergic to peanuts'");
  selected="writeMemory";
  rows=input.map(t=>t.function);
  edited=false;
  options();gutter();update();
}
function gutter(){
  text("gutter",Array.from({length:$("json").value.split("\n").length},(_,i)=>i+1).join("\n"));
  const input=$("json").value;
  const fragment=document.createDocumentFragment();
  let last=0;
  for(const match of input.matchAll(/"(?:\\.|[^"\\])*"|\b(?:true|false|null|[0-9]+)\b/g)){
    const start=match.index, end=start+match[0].length;
    const span=document.createElement("span");
    span.className=match[0][0]!=='"'?"literal":/^\s*:/.test(input.slice(end,end+80))?"key":"value";
    span.textContent=match[0];
    fragment.append(input.slice(last,start),span);
    last=end;
  }
  fragment.append(input.slice(last)+"\n");
  $("paint").replaceChildren(fragment);
  syncScroll();
}
function options(){
  $("designTab").disabled=!rows.length;
  if(!rows.some(t=>t.name===selected)) selected=rows[0]?.name;
  $("tool").replaceChildren(...rows.map(t=>new Option(t.name,t.name)));
  if(selected) $("tool").value=selected;
  fields();
}
function path(){return Object.hasOwn(config.aliases,selected)?config.aliases[selected]:selected??"";}
function fields(){
  for(const k of ["alias","hint","guide","tool","example","help"]) $(k).disabled=!selected;
  $("alias").value=Object.hasOwn(config.aliases,selected)?config.aliases[selected]:"";
  $("alias").placeholder=selected??"";
  $("hint").value=Object.hasOwn(config.hints,selected)?config.hints[selected]:"";
  $("hint").placeholder=rows.find(t=>t.name===selected)?.description??"";
  flags();
  $("guide").value=Object.hasOwn(config.guidance,path())?config.guidance[path()]:"";
  $("guide").placeholder=tr("例如，生日只需记录一次","e.g. Record a birthday only once");
  showGroup();
}
function showGroup(){
  const group=path().split(" ")[0];
  $("groupLabel").hidden=!group || group===path();
  $("group").value=Object.hasOwn(config.guidance,group)?config.guidance[group]:"";
  text("groupName",tr("分组说明 · ","Group guidance · ")+group);
}
function set(map,k,v){
  if(v) Object.defineProperty(map,k,{value:v,writable:true,enumerable:true,configurable:true});
  else delete map[k];
}
function editConfig(event){
  edited=true;
  beforeFlag=undefined;const old=path();
  set(config.aliases,selected,$("alias").value.trim());
  set(config.hints,selected,$("hint").value.trim());
  if(old!==path()){
    delete config.guidance[old];
    const paths=rows.map(t=>Object.hasOwn(config.aliases,t.name)?config.aliases[t.name]:t.name);
    for(const k of Object.keys(config.guidance)){
      if(!paths.some(p=>p===k||p.startsWith(k+" "))) delete config.guidance[k];
    }
    showGroup();
  }
  set(config.guidance,path(),$("guide").value.trim());
  if(!$("groupLabel").hidden) set(config.guidance,path().split(" ")[0],$("group").value.trim());
  if(["guide","group"].includes(event.target.id)) choose("custom");
  if(old!==path() && ($("command").value.startsWith("aru "+old+" ")||$("command").value==="aru "+old)){
    $("command").value="aru "+path()+$("command").value.slice(4+old.length);
  }
  update(180);
}
function input(){
  beforeFlag=undefined;edited=true; gutter();
  try {
    const raw=JSON.parse($("json").value);
    const items=Array.isArray(raw)?raw:raw.tools??raw.result?.tools??[raw];
    const next=items.map(t=>t.function??t);
    if(next.some(t=>typeof t.name!=="string")) throw Error();
    const oldNames = new Set(rows.map(r=>r.name));
    const different=next.length!==rows.length||next.some(t=>!oldNames.has(t.name));
    rows=next;
    for(const row of rows){
      const schema=row.inputSchema??row.parameters??{};
      if(config.visible[row.name]) config.visible[row.name]=config.visible[row.name].filter(k=>
        Object.hasOwn(schema.properties??{},k)&&!schema.required?.includes(k));
    }
    if(different){
      const names = new Set(rows.map(t=>t.name));
      for (const mapping of [config.aliases, config.hints]) {
        for (const k of Object.keys(mapping)) if (!names.has(k)) delete mapping[k];
      }
      for(const k of Object.keys(config.visible)) if(!names.has(k)) delete config.visible[k];
      const paths=rows.map(t=>Object.hasOwn(config.aliases,t.name)?config.aliases[t.name]:t.name);
      for(const k of Object.keys(config.guidance)){
        if(!paths.some(p=>p===k||p.startsWith(k+" "))) delete config.guidance[k];
      }
      if(!names.has(selected)) selected=rows[0]?.name;
      $("command").value=selected?"aru "+path()+" --help":"aru --help";
    }
    options();
  } catch { $("designTab").disabled=true; }
  update(160);
}
function showMenu(){
  if(!preview)return;
  const panel=$("menu"), scroll=panel.scrollTop;
  panel.classList.remove("error");
  if(wire) panel.textContent=pretty(preview.tools);
  else {
    panel.replaceChildren();
    for(const line of preview.menu.split("\n")){
      const row=document.createElement("span");
      row.className="row";
      if(line.startsWith("@")){
        row.classList.add("note");row.textContent=line;
      } else {
        const [lhs,...desc]=line.split(" · ");
        const n=lhs.search(/ (?:--|\[|\{)/);
        const name=document.createElement("button");
        name.textContent=n<0?lhs:lhs.slice(0,n);
        name.className="action";
        name.title=tr("查看命令帮助","Show command help");
        name.onclick=()=>{
          const match=rows.find(t=>(Object.hasOwn(config.aliases,t.name)?config.aliases[t.name]:t.name)===name.textContent);
          if(!match)return;
          selected=match.name;
          $("tool").value=selected;
          fields();
          $("command").value="aru "+path()+" --help";
          update();
          $("command").focus({preventScroll:true});
          $("command").scrollIntoView({block:"center",behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth"});
        };
        row.append(name,n<0?"":lhs.slice(n));
        if(desc.length){
          const comment=document.createElement("u");
          comment.textContent=" · "+desc.join(" · ");
          row.append(comment);
        }
      }
      panel.append(row);
    }
  }
  panel.scrollTop=scroll;
}
function display(data){
  if(data.id!==id)return;
  if(data.preview) {
    preview=data.preview;
    const delta=preview.stats[1]-preview.baseCount;
    const marginal=preview.stats[1]-beforeFlag;
    const signed=n=>(n>0?"+":"")+n;
    text("cost",(Number.isFinite(marginal)?tr("本次调整 ","Edit ")+signed(marginal)+" · ":"")+
      signed(delta)+tr(" tokens · 相对 A"," tokens vs A"));
    beforeFlag=undefined;
    const focus=$("flags").contains(document.activeElement)?document.activeElement.value:null;
    flags();
    if(focus)Array.from($("flags").querySelectorAll("input")).find(x=>x.value===focus)?.focus();
    sentKey=JSON.stringify([$("json").value,effective()]);
    const [a,b]=preview.stats;
    text("before",a.toLocaleString("en-US"));text("after",b.toLocaleString("en-US"));
    const diff=(b/a-1)*100;
    text("delta",(diff>0?"+":"")+diff.toFixed(1)+"%");
    $("delta").style.color=diff>0?"var(--red)":"";
    $("barA").style.width=100*a/Math.max(a,b)+"%";
    $("barB").style.width=100*b/Math.max(a,b)+"%";
    text("count",rows.length+tr(" 个工具"," tools"));
    text("state",tr("工具定义预览 · 1 个入口","Preview: 1 tool definition"));
    $("py").disabled=$("ts").disabled=$("copy").disabled=$("config").disabled=false;
    $("designTab").disabled=false;
    showMenu();return;
  }
  clearTimeout(watchdog);
  if(data.error){
    text("cost","—");preview=null;sentKey=null;
    for(const k of ["before","after","delta","count"]) text(k,"—");
    for(const k of ["barA","barB"]) $(k).style.width="0";
    $("menu").classList.add("error");
    text("menu",data.error);
    text("state",tr("请检查工具定义或配置","Check the catalog or configuration"));
    $("py").disabled=$("ts").disabled=$("copy").disabled=$("config").disabled=true;
  }
  const err=data.error||data.parseError;
  const help=data.result?.kind==="help";
  text("tag",err?"ERROR":help?"HELP":"CALL");
  resultText=err|| (help?data.result.text:JSON.stringify({name:data.result.name,arguments:data.result.arguments}));
  text("result",resultText);
  $("result").parentElement.classList.toggle("error",!!err);
  $("copyResult").disabled=!!err;
}
function launch(){
  worker=new Worker(url);
  worker.onmessage=e=>display(e.data);
  worker.onerror=()=>{worker.terminate();worker=null;display({id,error:tr("本地解析器启动失败。请重新加载页面。","Could not start parser. Reload this page.")});};
}
function update(delay=0){
  const ticket=++id;
  $("copyResult").disabled=true;
  if (JSON.stringify([$("json").value,effective()])!==sentKey){
    $("py").disabled=$("ts").disabled=$("copy").disabled=$("config").disabled=true;
  }
  if (!preview) text("state",tr("正在生成菜单…","Building menu…"));
  clearTimeout(timer);clearTimeout(watchdog);
  timer=setTimeout(()=>{
    if(!worker)launch();
    const key = JSON.stringify([$("json").value,effective()]);
    const changed=sentKey!==key;
    if(changed){
      $("py").disabled=$("ts").disabled=$("copy").disabled=$("config").disabled=true;
      text("state",tr("正在生成菜单…","Building menu…"));
    }
    worker.postMessage({id:ticket,json:$("json").value,config:effective(),command:$("command").value,refresh:changed});
    watchdog=setTimeout(()=>{
      worker.terminate();worker=null;
      display({id:ticket,error:tr("解析超时。请检查循环引用或复杂正则，再重试。","Timeout. Check schema recursion or expensive patterns and retry.")});
    },20000);
  },delay);
}
function fillExample(help){
  const schema=rows.find(t=>t.name===selected);
  if(!schema)return;
  const spec=schema.parameters??schema.inputSchema??{};
  const obj=Object.fromEntries((Array.isArray(spec.required)?spec.required:[]).map(k=>{
    const f=spec.properties?.[k]??{};
    return [k,f.examples?.[0]??f.const??f.default??f.enum?.[0]??({string:"example",integer:1,number:1,array:[],boolean:true,object:{}}[f.type]??null)];
  }));
  $("command").value="aru "+path()+(help?" --help":Object.keys(obj).length?" "+JSON.stringify(obj):"");
  update();$("command").focus();
}
async function copy(value){
  try {await navigator.clipboard.writeText(value);}
  catch {
    const el=document.createElement("textarea");
    el.value=value;document.body.append(el);el.select();
    const ok=document.execCommand("copy");el.remove();
    if(!ok){flash(tr("请手动选择复制","Select the text to copy"));return;}
  }
  flash(tr("已复制","Copied"));
}
function tab(a,b,second){
  $(a).setAttribute("aria-pressed",!second);
  $(b).setAttribute("aria-pressed",second);
}
function design(on){
  tab("rawTab","designTab",on);
  $("rawPane").hidden=on;$("designPane").hidden=!on;$("format").hidden=on;
  if(!on)gutter();
}
$("rawTab").onclick=()=>design(false);
$("designTab").onclick=()=>design(true);
for(const k of ["alias","hint","guide","group"]) $(k).oninput=editConfig;
$("tool").onchange=()=>{selected=$("tool").value;fields();$("command").value="aru "+path()+" --help";update();};
$("json").oninput=input;
function syncScroll(){
  $("gutter").scrollTop=$("json").scrollTop;
  $("paint").scrollTop=$("json").scrollTop;
  $("paint").scrollLeft=$("json").scrollLeft;
}
$("json").onscroll=syncScroll;
$("format").onclick=()=>{try{$("json").value=pretty(JSON.parse($("json").value));input();}catch{flash(tr("JSON 格式有误","Invalid JSON"));}};
$("reset").onclick=()=>{if(edited&&!confirm(tr("恢复示例并清除当前编辑？","Discard edits and restore the sample?")))return;choose("custom");design(false);sample();};
$("language").onclick=()=>{english=!english;useLang();if(!edited)sample();else{fields();sentKey=null;update();}};
$("theme").onclick=()=>document.documentElement.classList.toggle("dark");
$("allHelp").onclick=()=>{$("command").value="aru --help";update();};
$("example").onclick=()=>fillExample(false);
$("help").onclick=()=>fillExample(true);
$("run").onclick=()=>{update();$("result").scrollIntoView({block:"nearest"});};
$("command").onkeydown=e=>{if(e.key==="Enter"&&!e.isComposing)$("run").click()};
$("command").oninput=()=>{edited=true;update(200)};
$("menuTab").onclick=()=>{wire=false;tab("menuTab","wireTab",wire);showMenu()};
$("wireTab").onclick=()=>{wire=true;tab("menuTab","wireTab",wire);showMenu()};
$("copy").onclick=()=>preview&&copy(wire?pretty(preview.tools):preview.menu);
$("config").onclick=()=>copy(pretty(effective()));
for(const btn of document.querySelectorAll("[data-mode]")) btn.onclick=()=>{choose(btn.dataset.mode);flags();update()};
choose(mode);
for(const key of ["py","ts"]){
  $(key).onclick=()=>copy(exportCode(key==="py"));
  $(key).title="Copy "+$(key).textContent;
}
$("broken").onclick=()=>{
  const row=rows.find(t=>t.name===selected);
  const k=Object.keys((row?.inputSchema??row?.parameters)?.properties??{})[0]??"unknown";
  $("command").value="aru "+path()+" --"+k+"x demo";update();
};
$("copyResult").onclick=()=>copy(resultText);
$("legal").onclick=()=>$("licenses").showModal();
$("close").onclick=()=>$("licenses").close();
document.documentElement.classList.toggle("dark",matchMedia("(prefers-color-scheme: dark)").matches);
useLang();sample();
