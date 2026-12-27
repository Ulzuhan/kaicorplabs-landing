import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";
import {linkupBootstrap} from "./tools.mjs";
import {test} from "node:test";
import assert from "node:assert/strict";

// Exercise the actual generated bootstrap without contacting a hosted domain.
const source = readFileSync(new URL("../landing/assets/nav.js", import.meta.url), "utf8");
function open(href, cookies, {language="en", host, dark=false, stored=null, script=source}={}) {
  const location = new URL(href);
  const root = {lang:language, dataset:{kcHost:host}, classList:{toggle(){}}, style:{}};
  const local = new Map([["color-scheme", stored]]);
  const writes = [];
  const media = {matches:dark, addEventListener(_,fn){this.change=fn}};
  const links=[];
  const listeners={};
  const document = {
    documentElement:root, getElementById:()=>null, querySelector:sel=>sel==="header.kn"?root:null,
    querySelectorAll:sel=>sel===".kn-switch a[href]"?links:[],
    addEventListener(name,fn){listeners[name]=fn}, dispatchEvent(){},
    get cookie(){return [...cookies].map(([k,v])=>k+"="+v).join("; ")},
    set cookie(line){
      writes.push(line);
      const [key,value]=line.split(";")[0].split("=");
      cookies.set(key,value);
    }
  };
  const history={replaceState(_,__,url){location.href=url}};
  location.replace=path=>{location.href=new URL(path,location).href};
  runInNewContext(script,{
    location,URL,document,history,window:{addEventListener(){}}, CustomEvent,
    matchMedia:()=>media,localStorage:{getItem:k=>local.get(k),setItem:(k,v)=>local.set(k,v)}
  });
  function prepare(href) {
    const link={href,closest:sel=>sel===".kn-switch"};
    links.push(link);
    listeners.DOMContentLoaded();
    return link.href;
  }
  return {writes,local,root,media,location,prepare};
}

test("all seven products share only validated choices with Account",()=>{
  for(const name of ["docdrop","secret","link","qr","pixel","tabup","trippanel"]){
    const jar=new Map();
    const tool=open("https://"+name+".kaicorplabs.com/?lang=fr&kc_theme=light",jar,{host:name});
    const account=open("https://account.kaicorplabs.com/entrar",jar,{stored:"dark",dark:true});
    assert.equal(account.root.dataset.theme,"light");
    assert.equal(jar.get("kc_ui_lang"),"fr");
    assert.equal(jar.get("kc_ui_theme"),"light");
    assert.equal(tool.location.search,"?lang=fr");
    for(const line of tool.writes.filter(x=>x.startsWith("kc_ui_"))){
      assert.match(line,/^kc_ui_(lang=fr|theme=light); Path=\/; SameSite=Lax; Domain=kaicorplabs\.com; Secure; Max-Age=15552000$/);
    }
    open("https://account.kaicorplabs.com/entrar?lang=de&kc_theme=system",jar);
    const back=open("https://"+name+".kaicorplabs.com/",jar,{host:name,stored:"dark"});
    assert.equal(back.local.get("kc-lang"),"de");
    assert.equal(back.root.dataset.theme,"light");
    back.media.matches=true;
    back.media.change();
    assert.equal(back.root.dataset.theme,"dark");
  }
});
test("English and localized home routes, first paint and invalid values",()=>{
  const jar=new Map();
  assert.equal(open("https://kaicorplabs.com/",jar).root.dataset.theme,"light");
  open("https://kaicorplabs.com/es/",jar,{language:"es"});
  assert.equal(open("https://kaicorplabs.com/",jar).location.pathname,"/es/");
  jar.set("kc_ui_lang","invalid");
  jar.set("kc_ui_theme","invalid");
  const page=open("https://account.kaicorplabs.com/entrar?lang=zz&kc_theme=bad",jar,{dark:true});
  assert.equal(page.root.dataset.theme,"dark");
  assert.deepEqual(page.writes,[]);
});
test("self-hosted sites, lookalike hosts and private links",()=>{
  const jar=new Map([["kc_ui_lang","fr"],["kc_ui_theme","dark"]]);
  for(const site of ["https://example.org/","https://secret.kaicorplabs.com.example.org/","http://secret.kaicorplabs.com/"]){
    const page=open(site,jar,{host:"secretdrop"});
    assert.equal(page.root.dataset.theme,"light");
    assert.equal(page.local.get("kc-lang"),undefined);
    assert.deepEqual(page.writes,[]);
  }
  const href="https://secret.kaicorplabs.com/view/example#fragment";
  const privatePage=open(href,jar,{host:"secretdrop"});
  assert.equal(privatePage.location.href,href);
  assert.deepEqual(privatePage.writes,[]);
});

test("LinkUp settings keep their explicit language without affecting private links",()=>{
  const linkup=linkupBootstrap(source);
  for (const lang of ["en","es","de","fr"]) {
    const jar=new Map();
    const settings="https://link.kaicorplabs.com/settings?lang="+lang;
    const page=open(settings,jar,{host:"linkup",script:linkup});
    assert.equal(jar.get("kc_ui_lang"),lang);
    assert.equal(page.location.href,settings);
    for (const path of ["/settings?lang=zh","/other?lang=es","/settings/other?lang=es","/settings?lang=es&next=/","/settings?lang=es#private"]) {
      const other=open("https://link.kaicorplabs.com"+path,jar,{host:"linkup",script:linkup});
      assert.deepEqual(other.writes,[]);
    }
    assert.deepEqual(open("https://docdrop.kaicorplabs.com/settings?lang=fr",jar,{host:"docdrop"}).writes,[]);
  }
  assert.throws(()=>linkupBootstrap(""),/language route/);
});

test("prepare menu URLs before use, including when copying a destination",()=>{
  const jar=new Map([["kc_ui_theme","system"]]);
  const app=open("https://secret.kaicorplabs.com/",jar,{host:"secretdrop",language:"de",dark:true});
  for (const [hostname,path] of [
    ["kaicorplabs.com","/de/"], ["status.kaicorplabs.com","/"], ["status.kaicorplabs.com","/app"],
    ["oneleft.kaicorplabs.com","/"],["games.kaicorplabs.com","/"],["account.kaicorplabs.com","/entrar"],
  ]) {
    const dest=new URL(app.prepare("https://"+hostname+(hostname==="kaicorplabs.com"?"/es/":path)));
    assert.equal(dest.pathname,path);
    assert.equal(dest.searchParams.get("lang"),hostname==="kaicorplabs.com"?null:"de");
    assert.equal(dest.searchParams.get("kc_theme"),"system");
    assert.equal(dest.searchParams.has("sso"),false);
  }
  const signed=app.prepare("https://docdrop.kaicorplabs.com/?sso=1");
  assert.equal(signed,"https://docdrop.kaicorplabs.com/?sso=1&lang=de&kc_theme=system");
  assert.equal(app.prepare(signed),signed);
});
test("leave protected, private, lookalike and malformed links byte-for-byte unchanged",()=>{
  const {prepare}=open("https://kaicorplabs.com/es/",new Map(),{language:"es"});
  for (const href of [
    "https://secret.kaicorplabs.com/view/example#fragment","https://docdrop.kaicorplabs.com/?key=test",
    "https://link.kaicorplabs.com/?lang=es&lang=de", "https://games.kaicorplabs.com/?sso=1",
    "https://oneleft.kaicorplabs.com/?show=example", "https://oneleft.kaicorplabs.com/?sso=1",
    "https://status.kaicorplabs.com/?visibility=internal", "https://status.kaicorplabs.com/app?token=test",
    "https://account.kaicorplabs.com/entrar?next=%2Fdemo", "https://account.kaicorplabs.com/entrar#fragment",
    "https://user@example.test/", "https://user@account.kaicorplabs.com/", "https://docdrop.kaicorplabs.com.test/",
    "https://docdrop.kaicorplabs.com:8180/", "http://docdrop.kaicorplabs.com/", "https://kaicorplabs.com/es/",
  ]) assert.equal(prepare(href),href);
});
test("opening a private page cannot replace the shared theme from the URL",()=>{
  for (const href of [
    "https://account.kaicorplabs.com/entrar?next=%2F&kc_theme=light",
    "https://account.kaicorplabs.com/entrar?kc_theme=light#private",
    "https://docdrop.kaicorplabs.com/?sso=other&kc_theme=light",
    "https://secret.kaicorplabs.com/view/example?kc_theme=light",
    "https://other.example.test/private?kc_theme=light",
  ]) {
    const jar=new Map([["kc_ui_theme","system"]]);
    const page=open(href,jar,{dark:true});
    assert.equal(page.location.href,href);
    assert.equal(page.root.dataset.theme,"dark");
    assert.deepEqual(page.writes,[]);
  }
});
