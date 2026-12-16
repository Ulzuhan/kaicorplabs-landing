(function () {
  var slot = document.querySelector("[data-session]");
  if (!slot) return;
  // Local previews never send credentials or a return URL to the live sign-in service.
  if (location.origin !== "https://kaicorplabs.com") return;
  var labels = document.currentScript.dataset;
  var aqui = location.href.split("#")[0];
  var cuenta = "https://account.kaicorplabs.com";
  if (!window.fetch) return;
  var signal = (typeof AbortSignal !== "undefined" && typeof AbortSignal.timeout === "function")
    ? AbortSignal.timeout(4000)
    : undefined;
  fetch(cuenta + "/api/session", { credentials: "include", cache: "no-store", signal: signal })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (s) {
      if (!s || !s.signed_in) return;
      var name = String(s.name || labels.account).slice(0, 40);
      var who = document.createElement("details"); who.className = "who";
      var sum = document.createElement("summary"); sum.setAttribute("aria-label", labels.account);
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
      if (s.admin) items.push([labels.admin, cuenta + "/admin"]);
      items.push([labels.logout, cuenta + "/salir" + locale + "&next=" + encodeURIComponent(aqui)]);
      items.forEach(function (it) {
        var a = document.createElement("a"); a.href = it[1]; a.textContent = it[0]; a.setAttribute("role", "menuitem");
        if (it[0] === labels.logout) a.className = "out";
        menu.appendChild(a);
      });
      who.appendChild(sum); who.appendChild(menu);
      slot.replaceChildren(who);
      document.addEventListener("click", function (e) { if (who.open && !who.contains(e.target)) who.open = false; });
      document.addEventListener("keydown", function (e) {
        if (e.key === "Escape" && who.open) {
          who.open = false;
          sum.focus();
        }
      });

      var granted = new Set(Array.isArray(s.granted) ? s.granted.map(function (h) { return String(h).toLowerCase(); }) : []);
      var pending = new Set(Array.isArray(s.pending) ? s.pending.map(function (h) { return String(h).toLowerCase(); }) : []);
      if (granted.size > 0) {
        document.querySelectorAll("a[href^='https://']").forEach(function (a) {
          try {
            var u = new URL(a.href);
            if (u.pathname !== "/" && u.pathname !== "") return;
            var host = u.host.toLowerCase();
            // StatusDrop has an explicit /app entry. Its root is always the public board.
            if (host === "status.kaicorplabs.com") return;
            if (host.endsWith(".kaicorplabs.com") && granted.has(host)) {
              u.searchParams.set("sso", "1");
              a.href = u.toString();
            }
          } catch (_) {}
        });
      }
      document.querySelectorAll("[data-service]").forEach(function (card) {
        var host = card.dataset.service;
        if (!granted.has(host) && pending.has(host)) {
          var pill = document.createElement("span");
          pill.className = "pill pending";
          pill.textContent = labels.pending;
          card.querySelector("a").appendChild(pill);
        }
      });
    })
    .catch(function () {});
})();
