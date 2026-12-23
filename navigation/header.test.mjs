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
