import {test} from "node:test";
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {createElement as el} from "react";
import {renderToStaticMarkup} from "react-dom/server";
import {Header} from "./build/Header.js";

const defaults = {
  current:"docdrop",name:"DocDrop",brandHref:"/",sprite:"/icons.svg",
  text:key=>key,links:{labs:"/",account:"/account",status:"/status"},
  languages:[],language:"es",entries:[]
};
function render(extra) {
  return renderToStaticMarkup(el(Header,{...defaults,...extra}));
}
test("the generated header advertises the package version",()=>{
  const {version}=JSON.parse(readFileSync(new URL("./package.json",import.meta.url)));
  assert.ok(render({}).includes(`data-kc-version="${version}"`));
});

test("DocDrop keeps one search control, even with compact navigation and actions",()=>{
  const html=render({
    center:el("input",{type:"search","aria-label":"Buscar"}),
    sections:el("a",{href:"/files"},"Archivos"),
    actions:el("button",null,"Subir"),
  });
  assert.match(html,/<div class="kn-mid"><input [^>]*type="search"/);
  assert.equal(html.split('aria-label="Buscar"').length,2);
  assert.match(html,/class="kn-local"/);
  assert.match(html,/>Subir</);
  assert.doesNotMatch(render({}),/type="search"|class="kn-local"/);
});

test("theme-specific links remain available with a product control",()=>{
  const html=render({center:"Centro",entries:[
    {slug:"oneleft",name:"OneLeft",href:"/",description:"Games",
      themeLinks:["light","dark"].map(mode=>({mode,href:"/?theme="+mode}))},
  ]});
  for(const mode of ["light","dark"]) assert.ok(html.includes('data-kn-for-theme="'+mode+'"'));
});

test("update only the version and shortcut in existing Go templates",async()=>{
  const {updateHeader}=await import("./tools.mjs");
  const tpl='<header data-kc-version="old">{{.Action}}<summary class="kn-trigger" aria-label="{{.Caption}}"></summary></header>';
  const after=updateHeader(tpl,"new");
  assert.equal(after, tpl.replace('"old"','"new"').replace('aria-label=', 'aria-keyshortcuts="Control+K Meta+K" aria-label='));
  assert.equal(updateHeader(after,"new"),after);
  assert.throws(()=>updateHeader(tpl+tpl,"new"),/ambiguous/);
  assert.throws(()=>updateHeader(tpl.replace("kn-trigger","unrelated"),"new"),/Missing/);
});
test("script-free theme variants apply to all three footer links as well as products",()=>{
  const modes=["system","light","dark"];
  const html=render({links:{...defaults.links,modes},native:true,entries:[
    {slug:"oneleft",name:"OneLeft",href:"/",description:"Games",
     themeLinks:modes.map(mode=>({mode,href:"/?kc_theme="+mode}))},
  ]});
  assert.match(html,/popover="auto"/);
  for(const mode of modes) assert.equal(html.split('data-kn-for-theme="'+mode+'"').length-1,4);
  assert.doesNotMatch(html,/aria-keyshortcuts|<script/);
});
