// Páginas de enlace de Arveil (/join, /link, /contact; ADR-012 §5).
//
// El código va detrás del «#»: el navegador nunca lo envía al servidor, así que
// sólo este script lo ve, en el propio navegador. Lo único que hace es copiarlo
// a un enlace arveil:// para el botón «Abrir en Arveil», copiar el enlace si se
// pide y mostrar el idioma del navegador. No carga nada ni envía nada.
//
// Se carga en <head> sin defer a propósito: marca <html> antes de pintar, y el
// CSS esconde el otro idioma y el aviso que no toca sin mover nada después.
(function () {
  var kind = location.pathname.replace(/\/+$/, "").split("/").pop();
  var code = location.hash.slice(1);
  var valid = ["join", "link", "contact"].indexOf(kind) >= 0 &&
    /^[A-Za-z0-9_-]{16,1100}$/.test(code);
  var spanish = (navigator.language || "").toLowerCase().indexOf("es") === 0;
  var html = document.documentElement;
  html.lang = spanish ? "es" : "en";
  html.classList.add(spanish ? "lang-es" : "lang-en", valid ? "con-codigo" : "sin-codigo");
  if (!valid) return;

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-open]").forEach(function (a) {
      a.href = "arveil://" + kind + "#" + code;
    });
    document.querySelectorAll("[data-copy]").forEach(function (button) {
      button.addEventListener("click", function () {
        if (!navigator.clipboard) return;
        navigator.clipboard.writeText(location.href).then(function () {
          button.textContent = button.getAttribute("data-copied");
        });
      });
    });
  });
})();
