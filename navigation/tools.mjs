import {arveilSite} from "./arveil/site.mjs";
import {readFileSync} from "node:fs";
import {resolve} from "node:path";
import {createElement as el} from "react";
import {renderToStaticMarkup} from "react-dom/server";
import {createHash} from "node:crypto";

const iconVersion = createHash("sha256").update(readFileSync("../landing/assets/studio/icons-v1.svg")).digest("hex").slice(0,8);
const messages = {
  en:["Settings","Signing out…","New QR","Administration","Administrator","Links","Content in English"],
  es:["Ajustes","Saliendo…","Nuevo QR","Administración","Administrador","Enlaces","Contenido en inglés"],
  fr:["Paramètres","Déconnexion…","Nouveau QR","Administration","Administrateur","Liens","Contenu en anglais"],
  de:["Einstellungen","Abmeldung…","Neuer QR-Code","Verwaltung","Administrator","Links","Inhalt auf Englisch"],
};
const fields = ["settings","leaving","newQR","admin","administrator","links","fallback"];
const fonts = `@font-face{font-family:"Sofia Sans";src:url("./sofia-sans-latin.woff2") format("woff2");font-weight:100 900;font-display:swap}
@font-face{font-family:"Space Grotesk";src:url("./spacegrotesk-700.woff2") format("woff2");font-weight:700;font-display:swap}
`;
// LinkUp accepts an explicit language in Settings as well as on the
// dashboard. Keep that route out of other products and the theme logic.
// Fail the build if the source changes instead of dropping the adapter.
export function linkupBootstrap(js) {
  const slot = '(publicRoot ||';
  if (js.split(slot).length !== 2) throw Error("Missing or ambiguous language route in nav.js");
  return js.replace(slot, slot + ' host === "linkup" && url.pathname === "/settings" && displayOnly ||');
}

// Do not regenerate the surrounding server templates or per-product sprite URLs.
export function updateHeader(src,version) {
  const trigger=/<summary class="kn-trigger"(?: aria-keyshortcuts="[^"]*")?/g;
  if (src.match(trigger)?.length!==1 || src.match(/data-kc-version="/g)?.length!==1)
    throw Error("Missing or ambiguous server-rendered switcher");
  return src.replace(/data-kc-version="[^"]+"/,'data-kc-version="'+version+'"')
    .replace(trigger,'<summary class="kn-trigger" aria-keyshortcuts="Control+K Meta+K"');
}

export function tools({emit, read, data, css, js, Header}) {
  const targets = JSON.parse(process.env.KC_TOOLS || "{}");
  const labels = {};
  for(const lang of Object.keys(data.langs)) {
    labels[lang] = {...data.labels[lang],...Object.fromEntries(fields.map((key,i)=>[key,messages[lang][i]]))};
  }
  const catalog = {...data,labels};
  const assets = (out, extra="")=>{
    for(const name of ["studio/icons-v1.svg","studio/LICENSE-lucide.txt","fonts/sofia-sans-latin.woff2","fonts/OFL-Sofia-Sans.txt","fonts/spacegrotesk-700.woff2","fonts/OFL-Space-Grotesk.txt"]) {
      emit(resolve(out,name.split("/")[1]),readFileSync("../landing/assets/"+name));
    }
    emit(out+"/nav.css",fonts+css+extra);
  };
  const version=JSON.parse(read("package.json")).version;
  const ctx={emit,read,js,Header,catalog,assets,version};
  arveil(ctx);
  for(const [slug,root] of Object.entries(targets)) {
    if (slug==="oneleft" || slug==="games") {
      const games=slug==="games";
      const out=resolve(root,games?"suite":"src/suite");
      const sprite=games ? "/icons-"+iconVersion+".svg" : "/kc/icons-v1.svg?v="+iconVersion;
      emit(out+"/Embedded.tsx",read("Embedded.tsx")
        .replace("@@product@@",slug).replace("@@version@@",version)
        .replace("@@sprite@@",sprite).replace("../catalog.json",games?"../suite.json":"../catalog.json"));
      emit(out+"/Header.tsx",read("Header.tsx"));
      emit(out+"/nav.js",js);
      emit(resolve(root,games?"suite.json":"src/catalog.json"),JSON.stringify(games?data:catalog,null,2)+"\n");
      if (games) {
        emit(resolve(root,"web/icons-"+iconVersion+".svg"),readFileSync("../landing/assets/studio/icons-v1.svg"));
        emit(resolve(root,"web/nav.css"),fonts+css+read("embedded.css"));
      } else {
        // OneLeft bundles styles in app.css. Keep its static-file allowlist unchanged.
        emit(out+"/nav.css",fonts.replace("./sofia-sans-latin.woff2","/fonts/sofia-sans-latin.woff2")
          .replace("./spacegrotesk-700.woff2","/fonts/spacegrotesk.woff2")+css+read("embedded.css"));
        emit(resolve(root,"public/kc/icons-v1.svg"),readFileSync("../landing/assets/studio/icons-v1.svg"));
        emit(resolve(root,"public/fonts/sofia-sans-latin.woff2"),readFileSync("../landing/assets/fonts/sofia-sans-latin.woff2"));
      }
      continue;
    }
    // Products can own localized adapters, templates and catalog extensions.
    // A runtime patch must not replace those with the original scaffold.
    if(process.argv.includes("--runtime-only") && slug==="linkup") {
      emit(resolve(root,"internal/web/static/js/theme.js"),linkupBootstrap(js));
      const p=resolve(root,"internal/web/templates/navigation.html");
      emit(resolve(root,"internal/web/static/kc/nav.css"),fonts+css+read("tools.css"));
      emit(p,updateHeader(read(p),version));
      continue;
    }
    if(["secretdrop","qr-forge","tabup","pixelforge","trippanel"].includes(slug)){
      const out=resolve(root,slug==="qr-forge"?"web/src/suite":"src/suite");
      const trip=slug==="trippanel";
      if(process.argv.includes("--runtime-only")){
        emit((trip?resolve(root,"web/kc"):out)+"/nav.css",fonts+css+read("tools.css"));
        emit(out+"/Header.tsx",read("Header.tsx"));
        emit(out+(trip?"/nav.ts":"/nav.js"),trip?read("nav.ts"):js);
        continue;
      }
      let adapter=read("ToolHeader.tsx");
      // Vite library mode inlines assets. Serve them through TripPanel's Go
      // allowlist instead so the CSP needs no data: exemption.
      if(trip) adapter=adapter.replace('import "./nav.js";','import "./nav";').replace('import "./nav.css";\n','')
        .replace('new URL("./icons-v1.svg", import.meta.url).href','"/kc/icons-v1.svg"');
      emit(out+"/Header.tsx",read("Header.tsx"));
      emit(out+"/ToolHeader.tsx",adapter);
      emit(out+"/catalog.json",JSON.stringify(catalog,null,2)+"\n");
      if(trip) emit(out+"/nav.ts",read("nav.ts"));
      else emit(out+"/nav.js",js);
      assets(trip?resolve(root,"web/kc"):out,read("tools.css"));
    } else if(slug==="statusdrop") {
      // These fragments have no per-instance data. Go fills the slots.
      statusdrop(ctx,root);
    }
    else if(slug==="linkup") linkup(ctx,root);
    else throw Error("Unsupported navigation target "+slug);
  }
}
const modes = ["system","light","dark"];
const locales = ["en","es","fr","de"];
const prefix = lang => lang==="en" ? "/" : "/"+lang+"/";

function render({catalog,Header}, current, language, options) {
  const t = catalog.labels[language];
  const native = current!=="linkup";
  const status = catalog.services.find(s=>s.slug==="statusdrop");
  const props = {
    current, name:catalog.services.find(s=>s.slug===current)?.name || "Arveil",
    language,native,brandHref:"/",text:key=>t[key],
    sprite:current==="arveil" ? "/assets/kc/icons-v1.svg?v="+iconVersion :
      "/static/kc/icons-v1.svg"+(current==="statusdrop" ? "?v="+iconVersion : ""),
    entries:catalog.services.filter(s=>s.in_switcher).map(s=>{
      const href=s.app_path ? (current===s.slug ? "@@dashboard@@" : s.url+s.app_path+"?lang="+language)
        : current===s.slug ? "/" : s.url+options.suffix;
      const entry={...s,description:t[s.slug+".desc"],href};
      // OneLeft and Games accept presentation hints without the generic SSO suffix.
      if(["oneleft","games"].includes(s.slug) && current==="statusdrop")entry.href+="&kc_theme=@@oneleft-theme@@";
      if(current==="arveil"){
        entry.themeLinks=modes.map(mode=>({mode,href:href+"&kc_theme="+mode}));
      }
      return entry;
    }),
    languages:locales.map(code=>({code,name:catalog.langs[code],href:options.route(code)})),
    links:{
      ...(current==="arveil" ? {modes} : {}),
      labs:"https://kaicorplabs.com"+prefix(language)+(current==="statusdrop" ? "@@labs-hint@@" : ""),
      account:"https://account.kaicorplabs.com/"+(current==="statusdrop" ? "@@account-hint@@" :
        language==="en" && current==="linkup" ? "" : "?lang="+language),
      status:current==="statusdrop"?"@@public-status@@":status.url+"/?lang="+language,
    },
    ...options,
  };
  return renderToStaticMarkup(el(Header,props)).replaceAll("hrefLang=","hreflang=")
    .replaceAll("<li>","\n<li>").replaceAll("<details ",native?'\n<details name="kn" ':'\n<details ');
}

function linkup(ctx,root) {
  const {assets,emit,read,js,catalog}=ctx;
  const out=resolve(root,"internal/web");
  assets(out+"/static/kc",read("tools.css"));
  emit(out+"/static/js/theme.js",linkupBootstrap(js));
  emit(out+"/static/kc/locale.js",read("linkup.js").replace("/* catalog */ {}",JSON.stringify(catalog.labels)));
  const html=render(ctx,"linkup","en",{
    suffix:"@@sso@@",route:()=>"#",actions:"@@actions@@",
  }).replaceAll("@@sso@@","{{if .User.Username}}/?sso=1{{end}}")
    .replace('<details class="kn-switch">','{{if .FooterLinks}}<details class="kn-switch">')
    .replace('<a href="/" class="kn-brand"', '{{end}}<a href="/" class="kn-brand"')
    .replace('<span>'+catalog.labels.en.applications+'</span>', '<span data-kn-text="applications">'+catalog.labels.en.applications+'</span>')
    .replace('@@actions@@','{{template "suite-actions" .}}');
  emit(out+"/templates/navigation.html", '{{define "suite-navigation"}}\n'+html+'\n{{end}}\n');
}

function statusdrop(ctx,root) {
  const {assets,emit,read,catalog}=ctx;
  const out=resolve(root,"internal/handlers");
  assets(out+"/assets/kc",read("native.css"));
  const captions={};
  for(const lang of locales) {
    const t=catalog.labels[lang];
    captions[lang]={admin:t.admin,account:t.myAccount,tools:t.toolsLabel,logout:t.logoutLabel};
    const html=render(ctx,"statusdrop",lang,{
      suffix:"@@destination@@",route:code=>"@@locale-"+code+"@@",actions:"@@actions@@",
      themeOptions:modes.map(mode=>el("a",{key:mode,href:"@@mode-"+mode+"@@"},t[mode])),
    }).replace(/href="@@mode-(\w+)@@"/g,'href="@@mode-$1@@"@@current-$1@@')
      .replace('<div class="kn-switch">','@@begin@@<div class="kn-switch">')
      .replace('<a href="/" class="kn-brand"','@@end@@<a href="/" class="kn-brand"');
    emit(out+"/assets/header-"+lang+".html",html+"\n");
  }
  emit(out+"/assets/labels.json",JSON.stringify(captions,null,2)+"\n");
}



function arveil(ctx) {
  const {catalog,assets,emit,read}=ctx;
  const root="../arveil";
  const sections={
    en:["How it works","Download","Install guide","Docs"],
    es:["Cómo funciona","Descargar","Guía de instalación","Documentación"],
    fr:["Fonctionnement","Télécharger","Installation","Documentation"],
    de:["Funktionsweise","Download","Installation","Dokumentation"],
  };
  const path=(code,page)=>prefix(code)+(code==="es"?["","instalar/","privacidad/"]:["","install/","privacy/"])[page];
  const native=read("native.css")+read("arveil.css");
  assets(root+"/assets/kc",native);
  const version=createHash("sha256").update(read("nav.css")+native).digest("hex").slice(0,8);
  arveilSite(ctx,path,version,({code,page,base,docs:docURL,ids})=>{
    const t=catalog.labels[code];
    const [how,download,install,docs]=sections[code];
    const links=[
      [base+"#"+ids.download,download],
      [base+"#"+ids.how,how],
      [path(code,1),install],
      [docURL,docs],
      ["https://github.com/Ulzuhan/arveil","GitHub"],
    ];
    return render(ctx,"arveil",code,{
      brandHref:base, route:c=>path(c,page), suffix:"/?lang="+code,
      logo:el("img",{src:"/assets/img/arveil-icon-v1.svg",className:"kn-badge",alt:"",width:31,height:31}),
      sections:el("nav",{"aria-label":t.navigation},links.map(([href,title])=>el("a",{href,key:href,
        "aria-current":href===path(code,page)?"page":undefined}, title))),
      themeOptions:modes.map(mode=>el("label",{key:mode},el("input",{type:"radio",name:"kn-mode",value:mode,defaultChecked:mode==="system"}),t[mode])),
    });
  });
}
