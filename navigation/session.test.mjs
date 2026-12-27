import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";

const source=readFileSync(new URL("../landing/assets/session.js",import.meta.url),"utf8");
const labs="https://kaicorplabs.com", account="https://account.kaicorplabs.com";
const root=host=>"https://"+host+".kaicorplabs.com/";
const tick=()=>new Promise(r=>setImmediate(r));
function browser(get){
  const events=new Map(),dom=new Map();
  function element(tag){
    return {tag,children:[],get childNodes(){return this.children},
      setAttribute(k,v){this[k]=v},appendChild(child){this.children.push(child)},
      remove(){this.removed=true},replaceChildren(...children){this.children=children}};
  }
  const slot=element("div"),login=element("a");
  login.href=account+"/entrar";slot.appendChild(login);
  const hrefs=[root("docdrop")+"?lang=fr&kc_theme=light",root("tabup"),root("status"),root("status")+"app",root("oneleft"),root("games"),
    root("docdrop")+"?share=opaque",root("docdrop")+"#fragment",root("docdrop")+"download/",root("docdrop")+"?lang=de&lang=fr",
    root("docdrop")+"?kc_theme=other",root("docdrop")+"?lang=unknown",root("private"),root("docdrop")+"?sso=0",
    "https://guest@docdrop.kaicorplabs.com/"];
  const anchors=hrefs.map(href=>({href}));
  const pending=element('a');
  const listener=(map)=>(type,fn)=>map.set(type,fn);
  const document={
    currentScript:{dataset:{sso:"docdrop.kaicorplabs.com tabup.kaicorplabs.com",account:"Account",admin:"Admin",logout:"Log out"}},
    documentElement:{lang:"fr"},createElement:element,createElementNS:(_,tag)=>element(tag),addEventListener:listener(dom),
    querySelector:selector=>selector==="[data-session]"?slot:null,
    querySelectorAll:selector=>selector==='[data-service]'?[{dataset:{service:"tabup.kaicorplabs.com"},querySelector:()=>pending}]:anchors,
  };
  const fetch=async(url,opts)=>{
    assert.equal(url,account+"/api/session");assert.equal(opts.credentials,"include");assert.equal(opts.cache,"no-store");
    return {ok:true,json:get};
  };
  const window={fetch,addEventListener:listener(events)};
  vm.runInNewContext(source,{window,fetch,location:new URL(labs+"/fr/#example"),document,URL,AbortSignal});
  return {anchors,hrefs,slot,login,pending,event:key=>events.get(key)?.({persisted:true})};
}
const signed={signed_in:true,name:"Ada",admin:false,
  granted:["docdrop","status","oneleft","games","private"].map(x=>x+".kaicorplabs.com"),pending:["tabup.kaicorplabs.com"]};

test("only a granted sign-in entry may gain SSO, never an app path, private link or public board",async()=>{
  const b=browser(()=>signed);await tick();
  assert.equal(b.anchors[0].href,b.hrefs[0]+"&sso=1");
  assert.deepEqual(b.anchors.slice(1).map(a=>a.href),b.hrefs.slice(1));
  assert.equal(b.pending.children.length,1);
});
test("a missing session or malformed sign-in flag keeps the visitor links",async()=>{
  for(const payload of [null,{signed_in:false},{...signed,signed_in:"false"}]){
    const b=browser(()=>payload);await tick();
    assert.equal(b.slot.children[0],b.login);
    assert.deepEqual(b.anchors.map(a=>a.href),b.hrefs);
  }
});
test("history restores the original login and checks permissions again",async()=>{
  let state=signed;
  const b=browser(()=>state);await tick();
  assert.equal(b.slot.children[0].tag,"details");
  b.event("pagehide");
  assert.equal(b.slot.children[0],b.login);
  assert.equal(b.pending.children[0].removed,true);
  state={signed_in:false};b.event("pageshow");await tick();
  assert.equal(b.slot.children[0],b.login);
  assert.deepEqual(b.anchors.map(a=>a.href),b.hrefs);
});
test("a late session response cannot put a previous visitor back into a restored tab",async()=>{
  let release;
  const blocked=new Promise(res=>{release=res});
  let calls=0;
  const b=browser(()=>++calls===1?blocked:{signed_in:false});await tick();
  b.event("pagehide");b.event("pageshow");await tick();
  release(signed);await tick();
  assert.equal(calls,2);assert.equal(b.slot.children[0],b.login);
  assert.deepEqual(b.anchors.map(a=>a.href),b.hrefs);
});
