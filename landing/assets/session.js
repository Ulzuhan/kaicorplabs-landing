/* La sesión, arriba a la derecha, y el paso directo (?sso=1) a las
   herramientas a las que ya tienes acceso. Es el único script de la web, y
   hace dos cosas: pone en «Sign in» y «Create account» la página actual como
   vuelta, y pregunta a account.kaicorplabs.com si quien mira tiene sesión allí;
   si la tiene, cambia los dos enlaces por su nombre con el mismo desplegable que
   tienen las herramientas (tus herramientas, seguridad, salir), y añade ?sso=1
   a los enlaces hacia herramientas ya concedidas (dejando en su portada las que
   aún no tienes o están pendientes). Sin sesión, o sin respuesta, la barra se
   queda como está: los enlaces funcionan igual sin este fichero. No lee ni
   guarda nada en el navegador. */
(function () {
  var slot = document.querySelector("[data-session]");
  if (!slot) return;
  var aqui = location.href.split("#")[0];
  var cuenta = "https://account.kaicorplabs.com";
  slot.querySelectorAll("a[href*='account.kaicorplabs.com']").forEach(function (a) {
    var u = new URL(a.href); u.searchParams.set("next", aqui); a.href = u.toString();
  });
  if (!window.fetch) return;
  var signal = (typeof AbortSignal !== "undefined" && typeof AbortSignal.timeout === "function")
    ? AbortSignal.timeout(4000)
    : undefined;
  fetch(cuenta + "/api/session", { credentials: "include", cache: "no-store", signal: signal })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (s) {
      if (!s || !s.signed_in) return;
      var name = String(s.name || "Your account").slice(0, 40);
      var who = document.createElement("details"); who.className = "who";
      var sum = document.createElement("summary"); sum.setAttribute("aria-label", "Account menu");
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
      var items = [["Your tools", cuenta + "/"], ["Security", cuenta + "/cuenta"]];
      if (s.admin) items.push(["Administration", cuenta + "/admin"]);
      items.push(["Sign out", cuenta + "/salir?next=" + encodeURIComponent(aqui)]);
      items.forEach(function (it) {
        var a = document.createElement("a"); a.href = it[1]; a.textContent = it[0]; a.setAttribute("role", "menuitem");
        if (it[0] === "Sign out") a.className = "out";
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
            if (host.endsWith(".kaicorplabs.com") && granted.has(host)) {
              u.searchParams.set("sso", "1");
              a.href = u.toString();
            }
          } catch (_) {}
        });
      }
      if (pending.size > 0) {
        document.querySelectorAll("#services article.card").forEach(function (card) {
          var link = card.querySelector("a.card-main");
          if (!link) return;
          try {
            var host = new URL(link.href).host.toLowerCase();
            if (!granted.has(host) && pending.has(host)) {
              var pill = card.querySelector(".pill");
              if (pill) {
                pill.className = "pill soon";
                pill.textContent = "pending";
              }
            }
          } catch (_) {}
        });
      }
    })
    .catch(function () {});
})();
