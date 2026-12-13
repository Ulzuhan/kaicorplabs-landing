// Apply the saved theme before loading the stylesheet.
(function () {
  "use strict";
  const key = "color-scheme";
  const root = document.documentElement;
  function setTheme(value) {
    const light = value === "light";
    root.dataset.theme = light ? "light" : "dark";
    document.querySelector('meta[name="color-scheme"]').content = root.dataset.theme;
    document.querySelector('meta[name="theme-color"]').content = light ? "#f6f8fc" : "#080b11";
    document.getElementById("theme-toggle")?.setAttribute("aria-pressed", String(light));
  }

  try { setTheme(localStorage.getItem(key)); } catch (_) { setTheme("dark"); }
  window.addEventListener("storage", event => {
    if (event.key === key || event.key === null) setTheme(event.newValue);
  });

  document.addEventListener("DOMContentLoaded", () => {
    const theme = document.getElementById("theme-toggle");
    if (theme) {
      theme.hidden = false;
      setTheme(root.dataset.theme);
      theme.addEventListener("click", () => {
        setTheme(root.dataset.theme === "dark" ? "light" : "dark");
        try { localStorage.setItem(key, root.dataset.theme); } catch (_) {}
      });
    }

    const layers = document.querySelector(".layers");
    if (layers) {
      layers.disabled = false;
      layers.addEventListener("click", () => {
        layers.setAttribute("aria-pressed", String(layers.getAttribute("aria-pressed") !== "true"));
      });
    }

    const menus = "header details, footer details";
    function closeMenus(target) {
      document.querySelectorAll(menus).forEach(menu => {
        if (menu.open && !menu.contains(target)) menu.open = false;
      });
    }
    document.addEventListener("click", e => closeMenus(e.target));
    document.addEventListener("focusin", e => closeMenus(e.target));
    document.addEventListener("keydown", e => {
      if (e.key === "Escape") {
        const active = document.querySelector("header details[open], footer details[open]");
        if (active) {
          active.open = false;
          active.querySelector("summary").focus();
        }
      }
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        const menu = document.querySelector(".switcher");
        if (!menu) return;
        e.preventDefault();
        menu.open = !menu.open;
        menu.querySelector("summary").focus();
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
      document.querySelectorAll(".languages a").forEach(a => { a.hash = location.hash; });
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
