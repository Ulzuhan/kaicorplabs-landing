// Translate only the server-rendered header. Never navigate or replace the
// document while a PIN, short-link preview or edit is in progress.
(() => {
  const bar = document.querySelector(".kn");
  if (!bar) return;
  const labels = /* catalog */ {};
  let lang = location.pathname === "/" && new URLSearchParams(location.search).get("lang");
  try {
    if (!Object.hasOwn(labels,lang)) lang = localStorage.getItem("kc-lang");
  } catch { /* preferences are optional */ }
  const hint=document.createElement("small");
  bar.querySelector(".kn-languages .kn-pop").append(hint);
  function render(code) {
    if (!Object.hasOwn(labels,code)) code = "en";
    const t = labels[code];
    try { localStorage.setItem("kc-lang",code); } catch { /* memory only */ }
    bar.lang = code;
    hint.textContent = code==="en" ? "" : t.fallback;
    hint.hidden = code==="en";
    const set = (selector, value) => bar.querySelectorAll(selector).forEach(el=>el.setAttribute("aria-label",value));
    set(".kn-trigger, #kc-app-switcher",t.apps);
    set("[data-kn-close]",t.close);
    set(".kn-theme summary",t.appearance);
    set(".kn-languages summary",t.language+" · "+code.toUpperCase());
    set(".menu-trigger",t.myAccount);
    set(".kn-login",t.loginLabel);
    set(".top-action",t.links);
    bar.querySelector(".kn-languages summary").firstChild.nodeValue = code.toUpperCase();
    bar.querySelectorAll(".kn-languages a").forEach(a=>{
      if (a.lang === code) a.setAttribute("aria-current","page");
      else a.removeAttribute("aria-current");
    });
    bar.querySelectorAll("[data-kn-text]").forEach(el=>{ el.textContent=t[el.dataset.knText]; });
    bar.querySelectorAll("[data-kn-mode]").forEach(el=>{ el.textContent=t[el.dataset.knMode]; });
    bar.querySelectorAll(".kc-switcher-link").forEach(a=>{
      const slug = a.querySelector("[data-product]").dataset.product;
      a.querySelector(".kc-switcher-desc").textContent=t[slug+".desc"];
    });
    const links=bar.querySelectorAll(".kn-foot a");
    if(links.length) {
      links[0].href = "https://kaicorplabs.com/" + (code==="en"?"":code+"/");
      links[1].lastChild.nodeValue=t.myAccount;
      links[2].lastChild.nodeValue=t.statusShort;
    }
    bar.querySelectorAll(".kn-switch a[href^='https:'], .kn-switch a[href^='http://127.0.0.1:']").forEach(a=>{
      const u=new URL(a.href);
      if (u.hostname === "kaicorplabs.com" || u.port === "4173") return;
      u.searchParams.set("lang",code);
      a.href=u.href;
    });
  }
  render(lang);
  bar.querySelectorAll(".kn-languages a").forEach(a=>a.addEventListener("click",event=>{
    event.preventDefault();
    render(a.lang);
    if(location.pathname==="/" && !location.hash) {
      const url=new URL(location.href);
      url.searchParams.set("lang",a.lang);
      history.replaceState(history.state,"",url);
    }
    const menu=a.closest("details");
    menu.open=false;
    menu.querySelector("summary").focus({preventScroll:true});
  }));
})();
