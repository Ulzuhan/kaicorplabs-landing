(() => {
  const selector = document.querySelector(".switch-products");
  if (selector) {
    const buttons = [...selector.querySelectorAll("button")];
    const url = new URL(location.href);
    function choose(selected) {
      buttons.forEach(button => {
        const active = button === selected;
        button.setAttribute("aria-pressed", String(active));
        document.getElementById(button.getAttribute("aria-controls")).hidden = !active;
      });
      const product = selected.getAttribute("aria-controls").slice("feature-".length);
      const current = new URL(location.href);
      if (product === "trippanel") current.searchParams.delete("product");
      else current.searchParams.set("product", product);
      if (current.href !== location.href) history.replaceState(history.state, "", current);
      for (const link of document.querySelectorAll(".kn-languages a[lang]")) {
        const next = new URL(link.href);
        next.search = current.searchParams.has("product") ? "?product=" + product : "";
        link.href = next.href;
      }
    }
    const requested = buttons.find(button => button.getAttribute("aria-controls") === "feature-" + url.searchParams.get("product"));
    if (requested) choose(requested);
    buttons.forEach((button, index) => {
      button.addEventListener("click", () => choose(button));
      button.addEventListener("keydown", event => {
        const delta = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
        if (!delta) return;
        event.preventDefault();
        const next = buttons[(index + delta + buttons.length) % buttons.length];
        next.focus();
        choose(next);
      });
    });
    selector.hidden = false;
  }
  const dialog = document.querySelector(".magnify");
  if (!dialog?.showModal) return;
  const image = dialog.querySelector("img");
  const original = dialog.querySelector("a");
  const title = dialog.querySelector("#preview-title");
  for (const trigger of document.querySelectorAll(".capture")) {
    trigger.setAttribute("aria-haspopup", "dialog");
    trigger.addEventListener("click", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      image.alt = trigger.querySelector("img").alt;
      image.src = original.href = trigger.href;
      title.textContent = trigger.querySelector(".chrome").textContent;
      // WebKit does not focus links on pointer activation. Set the return target.
      trigger.focus({ preventScroll: true });
      dialog.showModal();
      image.parentElement.scrollTo(0, 0);
    });
  }
  dialog.querySelector("button").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", event => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener("close", () => image.removeAttribute("src"));
})();
