#!/usr/bin/env node
// Optional authoring tool. Playwright and Chromium are not required at runtime.
// Use only the checked-in assets and localised text. No page uses a live session.
'use strict';
const {chromium} = require('playwright');
const {readFileSync,writeFileSync} = require('node:fs');
const {join,resolve} = require('node:path');
const assert = require('node:assert/strict');
const root = resolve(__dirname,'..');
const read = file => readFileSync(join(root,file),'utf8');
const apps = Object.fromEntries(JSON.parse(read('catalog.json')).services.map(x=>[x.slug,x.name]));
const pairs = {
  agency:['pixelforge','docdrop'], events:['linkup','qr-forge'], business:['docdrop','secretdrop'],
  group:['trippanel','tabup'], tech:['statusdrop']
};
const colors = {
  trippanel:'#ffda5a', tabup:'#55edbc', docdrop:'#ffb46e', secretdrop:'#c9a3ff',
  linkup:'#69e7f8', 'qr-forge':'#ff9a7b', pixelforge:'#ef9aff', statusdrop:'#69edca', oneleft:'#ffb07f',
  privacy:'#c5afff', events:'#87ebfa', agency:'#e9aaff', business:'#d4b8ff', group:'#ffda77', tech:'#68efd2'
};
const keys = ['home','tools','teams','account','about','privacy','workflows',...Object.keys(apps),...Object.keys(pairs)];
const css = read('scripts/social.css');
const escape = s => s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const studio = '/assets/studio/';
const ribbon = '<img class="ribbon" alt="" src="'+studio+'k-ribbon-v1.svg">';
const icon = id => '<svg aria-hidden="true" viewBox="0 0 24 24"><use href="'+studio+'icons-v1.svg#'+id+'"/></svg>';
function graph(key) {
  if (key==='home') return '<div class="projection"><img src="/assets/portfolio/platform-v1.svg">'+ribbon+'</div>';
  if (key==='about') return '<div class="orbit">'+ribbon+'</div>';
  if (key==='privacy') return '<div class="orbit"><img src="'+studio+'secretdrop-v1.webp"></div>';
  if (key==='tools') {
    return '<div class="suite">'+['docdrop','secretdrop','linkup','qr-forge'].map(id=>
      '<div><img src="'+studio+id+'-v1.webp"></div>').join('')+'</div>';
  }
  const team=key==='teams';
  const nodes=team ? ['docdrop','linkup','statusdrop'] : ['trippanel','tabup','secretdrop','pixelforge'];
  const lines=nodes.map((id,i)=>{
    const y=210+(i-(nodes.length-1)/2)*112;
    const path=`M95 ${y} C260 ${y} 208 210 367 210`;
    return `<path d="${path}" stroke="${colors[id]}"/><circle cx="95" cy="${y}" r="6" fill="${colors[id]}"/>`;
  }).join('');
  return `<div class="network"><svg viewBox="0 0 490 420" fill="none">${lines}</svg>
    <div class="stack">${nodes.map(id=>`<div style="--app:${colors[id]}">${icon(id)}</div>`).join('')}</div>
    <div class="core">${icon(team?'server':'user')}</div></div>`;
}

function page(key,lang,t) {
  const product=Object.hasOwn(apps,key);
  const workflow=Object.hasOwn(pairs,key);
  let label, name, extra;
  if (product) {
    label = t['preview.sample'];
    name = apps[key];
    extra = t[key+'.first'] + ' ' + t[key+'.last'];
  } else if (workflow) {
    label = t['portfolio.'+key] + ' · ' + t['preview.sample'];
    name = t['portfolio.'+key+'H'];
    extra = pairs[key].map(id => apps[id]).join(' + ');
  } else {
    label = t['card.label.'+key] || t[key];
    name = t['card.'+key] || t[key+'.title'] || t[key+'.first'];
    extra = t[key+'.last'] || '';
  }
  assert.ok(label && name && !(label + name + extra).includes('undefined'), lang + ': ' + key);
  const shot=(id,fmt='mobile',theme='dark')=>`<img class="${fmt}" alt="" src="/assets/showcase/${id}-${lang}-${theme}${fmt==='mobile'?'-mobile':''}-v2.webp">`;
  const single = product || (workflow && pairs[key].length === 1);
  let art;
  if (single) {
    const id = product ? key : pairs[key][0];
    art = shot(id,'desktop') + shot(id,'mobile','light');
  } else if (workflow || key === 'workflows') {
    const phones = pairs[key] || ['trippanel','pixelforge','docdrop'];
    art = phones.map((id,i)=>shot(id,'mobile',i%2?'light':'dark')).join('');
  } else {
    art = graph(key);
  }
  return `<!doctype html><html lang="${lang}"><meta charset="utf-8">
    <style>${css}</style><body class="${key} ${product?'product':workflow?'workflow':''}" style="--tone:${colors[key]||'#83ccff'}">
      <div class="brand">${['home','about'].includes(key)?'':ribbon} KaiCorp Labs</div>
      <div class="intro">
        <div class="label">${escape(label)}</div>
        <h1>${escape(name)}</h1>${extra?'<p>'+escape(extra)+'</p>':''}
      </div>
      <div class="host">kaicorplabs.com</div>
      <div class="visual ${single?'product-pair':(workflow||key==='workflows')?'phones':''}">${art}</div>
    </body></html>`;
}

async function render(browser,key,lang,t) {
  const p=await browser.newPage({viewport:{width:1200,height:630},deviceScaleFactor:1});
  const output=(key==='tools'||apps[key]?'showcase':'portfolio')+'/social-'+key+'-'+lang+(key==='group'?'-v3.jpg':'-v2.jpg');
  const html=page(key,lang,t);
  const failures=[];
  try{
    await p.route('**/*',async route=>{
      const {origin,pathname}=new URL(route.request().url());
      if (origin==='https://preview.invalid') {
        if (pathname==='/')return route.fulfill({contentType:'text/html; charset=utf-8',body:html});
        if (/^\/assets\/(portfolio|showcase|studio|fonts)\/[a-z0-9.-]+\.(svg|webp|woff2)$/.test(pathname)) {
          return route.fulfill({path:join(root,'landing',pathname)});
        }
      }
      failures.push(pathname);
      return route.abort();
    });
    await p.goto('https://preview.invalid/');
    const checks=await p.evaluate(async()=>{
      await Promise.all([...document.images].map(img=>img.decode()));
      await Promise.all([...document.fonts].map(face=>face.load()));
      await document.fonts.ready;
      const intro=document.querySelector('.intro'),heading=intro.querySelector('h1');
      const scale=(e,limit,min)=>{
        while((e.scrollWidth>e.clientWidth+1 || e.offsetHeight>limit)&&parseFloat(getComputedStyle(e).fontSize)>min){
          e.style.fontSize=(parseFloat(getComputedStyle(e).fontSize)-1)+'px';
        }
      };
      scale(heading,document.body.classList.contains('product')?110:248,48);
      const text=intro.querySelector('p');
      if(text)scale(text,148,32);
      const network=document.querySelector('.network');
      const clear=!network || network.getBoundingClientRect().left-intro.getBoundingClientRect().right >= 32;
      return {fits:clear && [...intro.children].every(el=>el.scrollWidth<=el.clientWidth+1) &&
        intro.getBoundingClientRect().top>113 && intro.getBoundingClientRect().bottom<510,
        fonts:[...document.fonts].filter(f=>f.status==='loaded').length,
        marks:document.querySelectorAll('.ribbon').length,
        icons:[...document.querySelectorAll('use')].every(n=>n.getBBox().width>0),
        images:document.images.length};
    });
    assert.deepEqual(failures,[]);
    assert.ok(checks.fits && checks.icons && checks.fonts===3 && checks.marks===1,output+' '+JSON.stringify(checks));
    const bytes=await p.screenshot({type:'jpeg',quality:91});
    assert.ok(bytes.length<270000,output);
    writeFileSync(join(root,'landing/assets',output),bytes);
    console.log(lang,key,bytes.length);
  }finally{await p.close()}
}
(async()=>{
  const ids=process.argv.slice(2);
  const languages=['en','es','fr','de'];
  assert(ids.every(s=>keys.includes(s)||languages.includes(s)));
  const browser=await chromium.launch({proxy:{server:'http://127.0.0.1:1'}});
  try{
    for(const lang of languages.filter(x=>!ids.some(s=>languages.includes(s))||ids.includes(x))){
      const t=JSON.parse(read('content/'+lang+'.json'));
      for (const key of keys.filter(x=>!ids.some(s=>keys.includes(s))||ids.includes(x)))await render(browser,key,lang,t);
    }
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
