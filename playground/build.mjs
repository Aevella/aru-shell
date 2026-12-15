import {build} from "esbuild";
import {readFileSync, writeFileSync, mkdirSync, readdirSync, existsSync} from "node:fs";
const read = p => readFileSync(p,"utf8");
const worker = (await build({entryPoints:["worker.ts"],bundle:true,write:false,minify:true,
  format:"iife",platform:"browser",target:"es2022",legalComments:"inline"})).outputFiles[0].text;
let notices = read("../LICENSE");
for (const dir of ["node_modules","../typescript/node_modules"]) {
  for(const name of readdirSync(dir)) {
    if(name.startsWith(".") || ["esbuild","typescript","@esbuild"].includes(name)) continue;
    const path = dir + "/" + name;
    if (!existsSync(path + "/package.json")) continue;
    for (const file of readdirSync(path).filter(x=>/^licen[sc]e/i.test(x))) {
      notices += "\n\n"+name+"\n"+read(path+"/"+file);
    }
  }
}
const embed = s => s.replaceAll("</script", "<\\/script");
const html = read("index.html").replace("<!--logo-->",()=>read("../docs/mark.svg")).replace("/*style*/",()=>read("style.css"))
 .replace("/*main*/",()=>embed(read("app.js")))
 .replace("<!--worker-->",()=>Buffer.from(worker).toString("base64"))
 .replace("<!--licenses-->",()=>notices.replaceAll("&","&amp;").replaceAll("<","&lt;"));
mkdirSync("dist",{recursive:true});
writeFileSync("dist/index.html",html);
console.log("Standalone playground", Buffer.byteLength(html),"bytes");
