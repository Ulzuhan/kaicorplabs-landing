// Page-specific interactions. The shared header owns the colour scheme.
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", () => {
    const layers = document.querySelector(".layers");
    if (layers) {
      layers.disabled = false;
      layers.addEventListener("click", () => {
        layers.setAttribute("aria-pressed", String(layers.getAttribute("aria-pressed") !== "true"));
      });
    }

    const menus = "footer details";
    function closeMenus(target) {
      document.querySelectorAll(menus).forEach(menu => {
        if (menu.open && !menu.contains(target)) menu.open = false;
      });
    }
    document.addEventListener("click", e => closeMenus(e.target));
    document.addEventListener("focusin", e => closeMenus(e.target));
    document.addEventListener("keydown", e => {
      if (e.key === "Escape") {
        const active = document.querySelector("footer details[open]");
        if (active) {
          active.open = false;
          active.querySelector("summary").focus();
        }
      }
    });

    const filters = document.querySelector(".filters");
    function syncLocation() {
      if (filters) {
        const options = Array.from(filters.querySelectorAll("button"));
        const selected = options.find(b => b.dataset.filter.toLowerCase() === location.hash.slice(1)) || options[0];
        options.forEach(b => b.setAttribute("aria-pressed", String(b === selected)));
        document.querySelectorAll("[data-category]").forEach(card => {
          card.hidden = selected !== options[0] && card.dataset.category !== selected.dataset.filter;
        });
      }
      const target = document.getElementById(location.hash.slice(1));
      if (target?.matches(".policy")) target.open = true;
      document.querySelectorAll(".kn-languages a").forEach(a => { a.hash = location.hash; });
    }
    if (filters) {
      filters.hidden = false;
      filters.addEventListener("click", event => {
        const value = event.target.dataset.filter;
        if (value) {
          const hash = value === "All" ? "" : "#" + value.toLowerCase();
          history.replaceState(null, "", location.pathname + location.search + hash);
          syncLocation();
        }
      });
    }
    window.addEventListener("hashchange", syncLocation);
    syncLocation();
  });
})();
