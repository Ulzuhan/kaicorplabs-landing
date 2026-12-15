// Codes stay in the fragment. Never send them in requests or language changes.
(function () {
  const root = document.documentElement;
  const kind = location.pathname.replace(/\/+$/, "").split("/").pop();
  const supported = ["en", "es", "fr", "de"];
  const language = (navigator.languages || [navigator.language])
    .map(locale => locale.split("-")[0].toLowerCase())
    .find(code => supported.includes(code)) || "en";
  root.lang = language;
  root.classList.add("handoff-ready");

  document.addEventListener("DOMContentLoaded", function () {
    const choices = document.querySelectorAll("[data-choice]");
    function selectLanguage(lang) {
      root.lang = lang;
      document.title = document.querySelector('[data-lang][lang="' + lang + '"] h1').textContent;
      choices.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.choice === lang)));
    }
    choices.forEach(button => button.addEventListener("click", () => selectLanguage(button.dataset.choice)));
    selectLanguage(language);

    const copy = document.querySelectorAll("[data-copy]");
    function refreshLink() {
      const code = location.hash.slice(1);
      const valid = ["join", "link", "contact"].includes(kind) && /^[A-Za-z0-9_-]{16,1100}$/.test(code);
      root.classList.toggle("valid-link", valid);
      document.querySelectorAll("[data-open]").forEach(a => {
        if (valid) a.href = "arveil://" + kind + "#" + code;
        else a.removeAttribute("href");
      });
      copy.forEach(button => { button.textContent = button.dataset.label; });
    }
    copy.forEach(button => {
      button.dataset.label = button.textContent;
      button.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(location.href);
          button.textContent = button.dataset.copied;
        } catch {
          button.textContent = button.dataset.failed;
        }
      });
    });
    refreshLink();
    window.addEventListener("hashchange", refreshLink);
  });
})();
