(function () {
  var slot = document.querySelector("[data-session]");
  if (!slot) return;
  // Local previews never send credentials or a return URL to the live sign-in service.
  if (location.origin !== "https://kaicorplabs.com") return;
  var labels = document.currentScript.dataset;
  var aqui = location.href.split("#")[0];
  var cuenta = "https://account.kaicorplabs.com";
  if (!window.fetch) return;
  // The portal only enables direct sign-in on the public origins supplied by
  // this build. Membership alone does not opt a product into generic SSO.
  var eligible = new Set((labels.sso || "").split(" ").filter(Boolean));
  var original = Array.from(slot.childNodes);
  var who, sum, changed = [], pills = [], generation = 0;
  function reset() {
    generation++;
    if (who) slot.replaceChildren.apply(slot, original);
    who = sum = null;
    changed.forEach(function (a) {
      var u = new URL(a.href);
      u.searchParams.delete("sso");
      a.href = u.href;
    });
    pills.forEach(function (p) { p.remove(); });
    changed = [];
    pills = [];
  }
  document.addEventListener("click", function (e) {
    if (who && who.open && !who.contains(e.target)) who.open = false;
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && who && who.open) {
      who.open = false;
      sum.focus();
    }
  });
  // Avoid a flash of the previous account on a back/forward cache restore.
  window.addEventListener("pagehide", reset);
  window.addEventListener("pageshow", function (e) { if (e.persisted) refresh(); });
  function refresh() {
    reset();
    var request = generation;
    var signal = (typeof AbortSignal !== "undefined" && typeof AbortSignal.timeout === "function")
      ? AbortSignal.timeout(4000)
      : undefined;
    fetch(cuenta + "/api/session", { credentials: "include", cache: "no-store", signal: signal, redirect: "error" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (s) {
        if (request !== generation || !s || s.signed_in !== true) return;
        var name = String(s.name || labels.account).slice(0, 40);
        who = document.createElement("details"); who.className = "who";
        sum = document.createElement("summary"); sum.setAttribute("aria-label", labels.account);
        var span = document.createElement("span"); span.textContent = name; sum.appendChild(span);
        var svgNS = "http://www.w3.org/2000/svg";
        var chevron = document.createElementNS(svgNS, "svg");
        chevron.setAttribute("viewBox", "0 0 24 24");
        chevron.setAttribute("fill", "none");
        chevron.setAttribute("stroke", "currentColor");
        chevron.setAttribute("stroke-width", "2.2");
        chevron.setAttribute("stroke-linecap", "round");
        chevron.setAttribute("stroke-linejoin", "round");
        chevron.setAttribute("aria-hidden", "true");
        var path = document.createElementNS(svgNS, "path");
        path.setAttribute("d", "m6 9 6 6 6-6");
        chevron.appendChild(path);
        sum.appendChild(chevron);
        var menu = document.createElement("div"); menu.className = "menu"; menu.setAttribute("role", "menu");
        var locale = "?lang=" + encodeURIComponent(document.documentElement.lang);
        var items = [[labels.mytools, cuenta + "/" + locale], [labels.security, cuenta + "/cuenta" + locale]];
        if (s.admin === true) items.push([labels.admin, cuenta + "/admin" + locale]);
        items.push([labels.logout, cuenta + "/salir" + locale + "&next=" + encodeURIComponent(aqui)]);
        items.forEach(function (it) {
          var a = document.createElement("a"); a.href = it[1]; a.textContent = it[0]; a.setAttribute("role", "menuitem");
          if (it[0] === labels.logout) a.className = "out";
          menu.appendChild(a);
        });
        who.appendChild(sum); who.appendChild(menu);
        slot.replaceChildren(who);

        var granted = hosts(s.granted);
        var pending = hosts(s.pending);
        if (granted.size > 0) {
          document.querySelectorAll("a[href^='https://']").forEach(function (a) {
            var u;
            try { u = new URL(a.href); } catch (_) { return; }
            if (u.protocol !== "https:" || u.username || u.password || u.port || u.pathname !== "/" || u.hash) return;
            var host = u.hostname;
            if (!host.endsWith(".kaicorplabs.com") || !eligible.has(host) || !granted.has(host)) return;
            // Leave shares, signed parameters, explicit SSO flags and
            // duplicate or unknown keys exactly as the product supplied them.
            for (var key of u.searchParams.keys()) {
              var choices = key === "lang" ? ["en","es","fr","de"] :
                key === "kc_theme" ? ["light","dark","system"] : [];
              if (u.searchParams.getAll(key).length !== 1 || !choices.includes(u.searchParams.get(key))) return;
            }
            u.searchParams.set("sso", "1");
            a.href = u.href;
            changed.push(a);
          });
        }
        document.querySelectorAll("[data-service]").forEach(function (card) {
          var host = card.dataset.service, link = card.querySelector("a");
          if (link && !granted.has(host) && pending.has(host)) {
            var pill = document.createElement("span");
            pill.className = "pill pending";
            pill.textContent = labels.pending;
            link.appendChild(pill);
            pills.push(pill);
          }
        });
      })
      .catch(function () { if (request === generation) reset(); });
  }
  function hosts(values) {
    return new Set(Array.isArray(values) ? values.filter(function (x) {
      return typeof x === "string";
    }).map(function (x) { return x.toLowerCase(); }) : []);
  }
  refresh();
})();
