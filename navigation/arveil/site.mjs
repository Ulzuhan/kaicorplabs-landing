// Static Arveil pages. Only the three app links load the local handoff script.
import {announcement} from "./feed.mjs";
import {createHash} from "node:crypto";

const origin = "https://arveil.kaicorplabs.com";
const repo = "https://github.com/Ulzuhan/arveil";
const locales = {en:"en_GB", es:"es_ES", fr:"fr_FR", de:"de_DE"};
const codes = Object.keys(locales);
const escape = s => s.replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll('"',"&quot;");
const logo = '<img src="/assets/img/arveil-icon-v1.svg" width="32" height="32" alt="">';
const icons = {
  download:'<path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/>',
  lock:'<rect x="4" y="10" width="16" height="11" rx="3"/><path d="M7 10V7a5 5 0 0 1 10 0v3m-5 5v2"/>',
  arrow:'<path d="M4 12h16m-7-7 7 7-7 7"/>',
  external:'<path d="M5 19 19 5M6 5h13v13"/>',
  shield:'<path d="m12 2 8 3v6q0 7-8 11-8-4-8-11V5zM8 12l3 3 5-6"/>',
  android:'<path d="m5 4 3 4m11-4-3 4"/><path fill="currentColor" stroke="none" fill-rule="evenodd" d="M1 18a11 11 0 0 1 22 0zM6 14a1.1 1.1 0 1 0 2.2 0 1.1 1.1 0 1 0-2.2 0m10 0a1.1 1.1 0 1 0 2.2 0 1.1 1.1 0 1 0-2.2 0"/>',
  macos:'<path fill="currentColor" stroke="none" d="M16 1c.2 2.8-2.1 5-4.6 5.1C11.1 3.7 13.4 1.3 16 1Zm4.5 7.7c-4.2 2.4-3.1 7 .6 8.6-1.4 3.2-3.2 5.4-5.1 5.4-1.3 0-2.3-.9-3.8-.9-1.6 0-2.6 1-4 1-2.9 0-6.1-6.4-6.1-10.2C2.1 8.7 4.7 6 8 6c1.7 0 3.1 1 4.2 1 1.3 0 2.7-1 4.5-1 1.9 0 3.2 1.1 3.8 2.7Z"/>',
};
function icon(name) {
  return `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${icons[name]}</svg>`;
}

// Use the checked-in release metadata, never a request from the visitor's browser.
function downloads(read) {
  const {platforms,expires} = announcement(read("../arveil/updates/clients-beta.json"));
  const routes = read("../nginx/arveil/descargas.conf");
  const notes = platforms["android-arm64"].notes_url;
  const tag = notes.match(/\/clients-v([\d.]+)-beta\.(\d+)$/);
  if (!tag || !routes.includes("/download/notes { return 302 "+notes+";")) throw Error("Unexpected Arveil release");
  const result = {expires,version:`v${tag[1]} · Beta ${tag[2]}`};
  for (const name of ["android","macos"]) {
    const item = platforms[name+"-arm64"];
    if (!routes.includes(`/download/${name} { return 302 ${item.url};`) || item.notes_url !== notes ||
        item.version !== tag[1] || !/^[a-f0-9]{64}$/.test(item.sha256) || !(item.size>0))
      throw Error("Check Arveil download route, version and checksum for "+name);
    result[name] = item;
  }
  return result;
}

function home({code,t,ids,guide,privacy,docs,release}) {
  function card(platform,name,extension,notice) {
    const {sha256,size} = release[platform];
    const mb = (size/1e6).toLocaleString(code,{maximumFractionDigits:1,minimumFractionDigits:1});
    const unit = code==="fr" ? "Mo" : "MB";
    return `<article class="package">
        <div class="platform">
          <span class="platform-icon">${icon(platform)}</span>
          <div><h3>${name}</h3><p>${t[platform]}</p></div>
        </div>
        <div class="package-actions">
          <a class="btn primary" href="/download/${platform}">${icon("download")} ${t[extension]} <small>${mb} ${unit}</small></a>
          <a class="text-link" href="${guide}#${platform}">${t.guide} ${icon("arrow")}</a>
        </div>
        <p>${t[notice]}</p>
        <details>
          <summary>${icon("shield")} ${t.verify} · SHA-256</summary>
          <code dir="ltr">${sha256}</code>
        </details>
      </article>`;
  }
  function screen(name,mode,w,h) {
    return `<img src="/assets/img/${name}-${mode}-v1.webp" alt="" width="${w}" height="${h}" class="shot-${mode}">`;
  }
  return `<section class="hero">
  <div class="wrap hero-layout">
    <div class="intro">
      <p class="label">${icon("lock")} ${t.kicker}</p>
      <h1>${t.headline} <span>${t.accent}</span></h1>
      <p class="lede">${t.intro}</p>
      <div class="actions">
        <a class="btn primary" href="#${ids.download}">${icon("download")} ${t.get}</a>
        <a class="btn outline" href="${guide}">${t.invite} ${icon("arrow")}</a>
      </div>
      <p class="caution">${t.caution} <a href="${docs}THREAT_MODEL/">${t.limits}</a></p>
    </div>
    <div id="${ids.screens}" class="workspace" role="img" aria-label="${escape(t.screens)}">
      <div class="desktop">
        <div class="window"><i></i><i></i><i></i>Arveil</div>
        ${["light","dark"].map(mode=>screen("desktop-conversation",mode,1280,800)).join("\n        ")}
      </div>
      <div class="phone">
        <div class="camera"></div>
        ${["light","dark"].map(mode=>screen("phone-chats",mode,390,844)).join("\n        ")}
        <div class="bar"></div>
      </div>
    </div>
  </div>
</section>
<section class="block packages" id="${ids.download}">
  <div class="wrap">
    <div class="section-head">
      <h2>${t.download}</h2>
      <div class="release"><span>${release.version}</span><a class="text-link" href="/download/notes">${t.notes} ${icon("external")}</a></div>
    </div>
    <div class="pair">
      ${card("android","Android","apk","play")}
      ${card("macos","macOS","zip","apple")}
    </div>
    <p class="support">${t.betaWindow.replace("{date}",'<time datetime="'+release.expires+'">'+release.expires.slice(0,16).replace("T"," ")+' UTC</time>')}</p>
    <p class="support" id="${ids.not}">${t.languages}</p>
  </div>
</section>
<section class="block" id="${ids.how}">
  <div class="wrap">
    <p class="label">${t.how}</p>
    <h2>${t.steps}</h2>
    <div class="process">
      ${["host","send","join"].map((key,i)=>`<div><span aria-hidden="true">0${i+1}</span><h3>${t[key]}</h3><p>${t[key+"Text"]}</p></div>`).join("\n      ")}
    </div>
    <a href="${guide}" class="text-link">${t.guide} ${icon("arrow")}</a>
  </div>
</section>
<section class="block" id="${ids.privacy}">
  <div class="wrap privacy-grid">
    <div>
      <p class="label">${icon("shield")} ${t.privacy}</p>
      <h2>${t.boundary}</h2>
      <p>${t.hidden}</p>
      <p>${t.visible}</p>
      <h3 id="ideas">${t.identity}</h3>
      <p>${t.identityText}</p>
      <a class="text-link" href="${privacy}">${t.privacyTitle} ${icon("arrow")}</a>
    </div>
    <div class="sample" aria-hidden="true">
      ${["light","dark"].map(mode=>screen("phone-conversation",mode,390,844)).join("\n      ")}
    </div>
  </div>
</section>
<section class="block" id="relay">
  <div class="wrap pair">
    <div>
      <h2>${t.relay}</h2>
      <p>${t.relayText}</p>
      <div class="links">
        <a href="${docs}OPERATIONS/">${t.operations}</a>
        <a href="https://ulzuhan.github.io/arveil/PODMAN/">Podman</a>
        <a href="${docs}ARCHITECTURE/">${t.architecture}</a>
      </div>
    </div>
    <pre tabindex="0"><code>git clone https://github.com/Ulzuhan/arveil.git
cd arveil
docker compose -f relay/compose.yaml up -d --build
docker compose -f relay/compose.yaml exec \\
  arveil-relay /arveil-relay invite -data-dir /data</code></pre>
  </div>
</section>`;
}

function article({t,key,source,base}) {
  const titles = [...source.matchAll(/<section id="([\w-]+)">\s*<h2>([^<]+)<\/h2>/g)];
  if (titles.length !== (key==="install" ? 6 : 8)) throw Error("Check sections for "+key);
  const links = titles.map(([,id,text])=>`<a href="#${id}">${text}</a>`).join("\n      ");
  return `<div class="wrap reading">
  <aside>
    <a class="back" href="${base}">← Arveil</a>
    <nav aria-label="${t.contents}">
      <p class="label">${t.contents}</p>
      ${links}
    </nav>
    <details class="mobile-toc">
      <summary>${t.contents}</summary>
      ${links}
    </details>
  </aside>
  <article class="prose">
    <h1>${t[key+"Title"]}</h1>
    <p class="lede">${t[key+"Intro"]}</p>
${source.trim()}
  </article>
</div>`;
}

const common = `<meta name="theme-color" content="#f7fbfa" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b1119" media="(prefers-color-scheme: dark)">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon-v1.png">
<link rel="preload" href="/assets/fonts/instrumentsans-vf.woff2" as="font" type="font/woff2" crossorigin>`;

function pageHTML(ctx,header,version,path) {
  const {code,page,t,base,guide,privacy,docs,key,hash} = ctx;
  const url = origin+path(code,page);
  const title = escape(page ? t[key+"Title"] : t.title);
  const description = escape(page ? t[key+"Intro"] : t.description);
  const alternate = [...codes,"x-default"].map(c =>
    `<link rel="alternate" hreflang="${c}" href="${origin+path(c==="x-default"?"en":c,page)}">`);
  const app = {
    "@context":"https://schema.org","@type":"SoftwareApplication", name:"Arveil",
    url, description:t.description, inLanguage:["en","es"], applicationCategory:"CommunicationApplication",
    operatingSystem:["Android 7.0+ (ARM64)","macOS 12+ (Apple silicon)"],
    license:"https://www.apache.org/licenses/LICENSE-2.0", codeRepository:repo,
    offers:{"@type":"Offer",price:"0",priceCurrency:"EUR"}
  };
  return `<!doctype html>
<html lang="${code}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${title}</title>
<meta name="description" content="${description}">
<link rel="canonical" href="${url}">
${alternate.join("\n")}
${common}
<meta property="og:type" content="website">
<meta property="og:site_name" content="Arveil">
<meta property="og:title" content="${title}">
<meta property="og:description" content="${description}">
<meta property="og:url" content="${url}">
<meta property="og:image" content="${origin}/assets/img/og-${code}-v2.png">
<meta property="og:locale" content="${locales[code]}">
${codes.filter(c=>c!==code).map(c=>`<meta property="og:locale:alternate" content="${locales[c]}">`).join("\n")}
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/assets/arveil.css?v=${hash}">
<link rel="stylesheet" href="/assets/kc/nav.css?v=${version}">
${page ? "" : `<script type="application/ld+json">\n${JSON.stringify(app,null,2)}\n</script>\n`}</head>
<body>
<a class="skip" href="#main">${t.skip}</a>
${header}
<main id="main">
${page ? article(ctx) : home(ctx)}
</main>
<footer>
  <div class="wrap">
    <a class="brand" href="${base}">${logo}Arveil</a>
    <div class="links">
      <a href="${guide}">${t.guide}</a>
      <a href="${privacy}">${t.privacy}</a>
      <a href="${docs}">${t.docs}</a>
      <a href="${repo}/blob/main/SECURITY.md">${t.report}</a>
      <a href="${repo}">GitHub · Apache 2.0</a>
    </div>
    <a class="built" href="https://kaicorplabs.com${base}"><img src="/assets/img/kaicorp-mark-v3.png" alt="" width="18" height="18">${t.built} <b>KaiCorp Labs</b></a>
  </div>
</footer>
</body>
</html>
`;
}

function handoff(kind,copy,hash,path) {
  function panel(code) {
    const t = copy[code];
    const {title,description,steps} = t[kind+"Page"];
    return `<section lang="${code}" data-lang class="prose">
    <h1>${title}</h1>
    <p class="lede">${description}</p>
    <div class="actions" data-when="code">
      <a class="btn primary" data-open href="${path(code,1)}">${t.open}</a>
      <button class="btn outline" type="button" data-copy data-copied="${t.copied}" data-failed="${t.failed}" aria-live="polite">${t.copy}</button>
    </div>
    <p class="warn" data-when="nocode">${kind==="link"?t.incompleteDevice:t.incomplete}</p>
    <ol>${steps.map(s=>`<li>${s}</li>`).join("\n        ")}</ol>
    <a href="${path(code,1)}">${t.installTitle} →</a>
    <p class="foot-note">${t.fragment}</p>
  </section>`;
  }
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${copy.en[kind+"Page"].title}</title>
<meta name="robots" content="noindex">
<meta name="referrer" content="no-referrer">
<meta property="og:title" content="Arveil">
<meta property="og:image" content="${origin}/assets/img/og-en-v2.png">
${common}
<link rel="stylesheet" href="/assets/arveil.css?v=${hash}">
<script src="/assets/abrir.js"></script>
</head>
<body class="handoff">
<main id="main">
  <div class="handoff-head">
    <span class="brand">${logo}Arveil</span>
    <div class="choices">${codes.map(c=>`<button type="button" data-choice="${c}" lang="${c}" aria-label="${copy[c].langName}">${c.toUpperCase()}</button>`).join("")}</div>
  </div>
  ${codes.map(panel).join("\n  ")}
</main>
</body>
</html>
`;
}

export function arveilSite({read,emit},path,version,renderHeader) {
  const root="../arveil";
  const release = downloads(read);
  const hash = createHash("sha256").update(read(root+"/assets/arveil.css")).digest("hex").slice(0,8);
  const copy = {};
  const sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'];
  for (const code of codes) {
    const t = JSON.parse(read(`arveil/${code}.json`));
    copy[code] = t;
    if (Object.keys(copy.en).sort().join() !== Object.keys(t).sort().join())
      throw Error("Translation keys differ for Arveil "+code);
    const base = path(code,0), guide = path(code,1), privacy = path(code,2);
    const docs = "https://ulzuhan.github.io/arveil/"+(code==="es"?"es/":"");
    const ids = code==="es" ? {download:"descargar",privacy:"privacidad",how:"como",screens:"pantallas",not:"no-es"}
      : {download:"download",privacy:"privacy",how:"how",screens:"screens",not:"not"};
    for (const [page,key] of ["home","install","privacy"].entries()) {
      const source = page ? read(`arveil/${key}-${code}.html`) : "";
      const ctx = {code,page,t,base,guide,privacy,docs,ids,release,key,source,hash};
      const html = pageHTML(ctx,renderHeader(ctx),version,path);
      if (html.includes("undefined") || html.includes('noindex')) throw Error("Incomplete Arveil page "+path(code,page));
      emit(root+path(code,page)+"index.html",html);
      sitemap.push("  <url>",`    <loc>${origin+path(code,page)}</loc>`);
      for (const lang of [...codes,"x-default"]) {
        sitemap.push(`    <xhtml:link rel="alternate" hreflang="${lang}" href="${origin+path(lang==="x-default"?"en":lang,page)}"/>`);
      }
      sitemap.push("  </url>");
    }
  }
  emit(root+"/sitemap.xml",[...sitemap,"</urlset>",""].join("\n"));
  for (const kind of ["join","link","contact"]) emit(`${root}/${kind}/index.html`,handoff(kind,copy,hash,path));
}
