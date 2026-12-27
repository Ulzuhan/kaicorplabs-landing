// Page-specific interactions. The shared header owns the colour scheme.
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", () => {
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
    const contents = document.querySelector(".privacy .contents details");
    const compact = matchMedia("(max-width: 860px)");
    if (contents) {
      const fitIndex = () => { contents.open = !compact.matches; };
      fitIndex();
      compact.addEventListener("change", fitIndex);
      // Re-selecting the current section does not fire hashchange.
      contents.addEventListener("click", event => {
        if (compact.matches && event.target.closest("a") && event.button === 0 &&
            !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) contents.open = false;
      });
      // Keep an expanded product addressable after a language change or refresh.
      document.querySelectorAll(".policy[id]").forEach(section => {
        section.addEventListener("toggle", () => {
          const anchor = "#" + section.id;
          if (!section.open && location.hash !== anchor) return;
          const hash = section.open ? anchor : "";
          if (location.hash === hash) return;
          history.replaceState(history.state, "", location.pathname + location.search + hash);
          syncLocation();
        });
      });
    }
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
      if (contents && compact.matches && target && target.closest(".privacy-body")) contents.open = false;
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
