// Pre-render the React shell. Site generators own navigation URLs and any
// markup that depends on a session, consent, deployment or application state.
import {readFileSync, writeFileSync, existsSync, mkdirSync} from 'node:fs';
import {resolve, dirname} from 'node:path';
import {createElement} from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {Header} from './build/Header.js';

const read = path => readFileSync(path,'utf8');
const {services,public_links} = JSON.parse(read('../catalog.json'));
const catalog = [...services,...public_links];
const items = catalog.filter(s=>s.in_switcher);
const langs = {en:'English',es:'Español',fr:'Français',de:'Deutsch'};
const keys = ['apps','navigation','language','applications','close','myAccount','statusShort','appearance',
  'system','light','dark','loginLabel','logoutLabel','privacyLabel','toolsLabel','storageLabel',
  'continueDoc','cancelDoc',...items.map(s=>s.slug+'.desc')];
const labels = {};
for (const field of ['slug','account_id']) {
  const ids=catalog.map(entry=>entry[field]);
  if (ids.some(id=>!id) || new Set(ids).size!==ids.length) throw Error('Missing or duplicate '+field);
}
for (const lang of Object.keys(langs)) {
  const t = JSON.parse(read('../content/'+lang+'.json'));
  labels[lang] = Object.fromEntries(keys.map(k=>{
    if(!t[k]) throw Error('Missing '+lang+' '+k);
    return [k,t[k]];
  }));
}
const data = {langs,labels,services:catalog.map(({slug,name,url,app_path,project_path,account_id,in_switcher})=>({slug,name,url,app_path,project_path,account_id,in_switcher}))};
const check = process.argv.includes('--check');
function emit(path,content) {
  if (check) {
    if (!existsSync(path)|| !Buffer.from(content).equals(readFileSync(path))) throw Error('Out of sync: '+path);
  } else {
    mkdirSync(dirname(path),{recursive:true});
    writeFileSync(path,content);
  }
}
const json = JSON.stringify(data,null,2)+'\n';
const css = read('nav.css');
const brandedCSS = css + '\n' + read('ribbon.css');
const js = read('build/nav.js');
function template(current) {
  const acc = current==='account';
  const slot = k => '@@'+k+'@@';
  const options = {
    current,name:acc?'KaiCorp Account':'KaiCorp Labs',
    // Keep the decorative initial out of the link text at desktop widths.
    logo:acc ? undefined : createElement('span',{className:'kn-badge','data-product':'labs','aria-hidden':true}),
    brandHref:slot('brand'),sprite:acc?'/static/studio/icons-v1.svg':'/assets/studio/icons-v1.svg',
    language:'xx',text:k=>slot('label:'+k),
    links:{labs:slot('labs'),account:slot('account'),status:slot('status')},
    entries:items.map(s=>({slug:s.slug,name:s.name,href:slot('app:'+s.slug),description:slot('label:'+s.slug+'.desc')})),
    languages:Object.entries(langs).map(([code,name])=>({code,name,href:slot('loc:'+code)})),
    sections:slot('sections'),actions:slot('actions')
  };
  let html=renderToStaticMarkup(createElement(Header,options))
    .replace('lang="xx"','lang="'+slot('locale')+'"').replaceAll('XX',slot('lang')).replaceAll('hrefLang=', 'hreflang=')
    .replace(/href="@@loc:([a-z]+)@@"/g,(_,code)=>'href="'+slot('loc:'+code)+'"'+slot('selected:'+code))
    .replaceAll('<li>','\n        <li>').replace('</ul>','\n      </ul>')
    .replaceAll('<details','\n    <details').replaceAll('<div class="kn-', '\n    <div class="kn-');
  if (!acc) return html+'\n';
  return html.replace(/@@(.*?)@@/g,(_,token)=>{
    const [k,id]=token.split(':');
    switch(k) {
      case 'label':return '{{index .Nav.Labels "'+id+'"}}';
      case 'app':return '{{index .Nav.Links "'+id+'"}}';
      case 'brand':return '{{if .User}}/{{else}}{{.Web}}/account/{{end}}';
      case 'labs':return '{{.Web}}/';
      case 'account':return '{{if .User}}/{{else}}/entrar?lang={{.Lang}}{{end}}';
      case 'status':return '{{.Nav.Status}}';
      case 'loc':return '{{index .Nav.Locales "'+id+'"}}';
      case 'selected':return '{{if eq .Lang "'+id+'"}} aria-current="page"{{end}}';
      case 'locale':return '{{.Lang}}';
      case 'lang':return '{{.Nav.Code}}';
      case 'sections':case 'actions':return '{{template "kn-'+k+'" .}}';
      default:throw Error(token);
    }
  }).replace('<details class="kn-languages">','{{if .Idiomas}}<details class="kn-languages">')
    .replace('<details class="kn-theme">','{{end}}<details class="kn-theme">');
}
emit('../scripts/header.html',template('labs'));
emit('../landing/assets/nav.css',brandedCSS);
emit('../landing/assets/nav.js',js);
const checkRuntime=process.argv.includes("--runtime-only");
const doc=process.env.KC_DOCDROP;
const acc=process.env.KC_ACCOUNT;
if(doc){
  const out=resolve(doc,'src/navigation');
  emit(out+'/Header.tsx',read('Header.tsx'));
  if(!checkRuntime) emit(out+'/catalog.json',json);
  emit(out+'/nav.css',css);
  emit(out+'/nav.js',js);
  for(const asset of ['studio/icons-v1.svg','studio/LICENSE-lucide.txt','fonts/sofia-sans-latin.woff2','fonts/OFL-Sofia-Sans.txt']){
    emit(resolve(doc,'public/kc',asset),readFileSync('../landing/assets/'+asset));
  }
}
if(acc){
  const out=resolve(acc,'internal/web');
  emit(out+'/static/css/nav.css',brandedCSS);
  emit(out+'/static/studio/k-ribbon-v1.svg',readFileSync('../landing/assets/studio/k-ribbon-v1.svg'));
  emit(out+'/static/js/nav.js',js);

  if(!checkRuntime) emit(out+'/navigation.json',json);
  const p=out+'/templates/layout.html';
  const a='<!-- kc:header -->',b='<!-- /kc:header -->';
  const src=read(p);
  if(!src.includes(a)||!src.includes(b))throw Error('No header markers in '+p);
  const version=JSON.parse(read("package.json")).version;
  emit(p,checkRuntime ? src.replace(/data-kc-version="[^"]+"/,'data-kc-version="'+version+'"')
    : src.slice(0,src.indexOf(a)+a.length)+'\n'+template('account')+'\n'+src.slice(src.indexOf(b)));
}

import {tools} from "./tools.mjs";
tools({emit,read,data,css,js,Header});
