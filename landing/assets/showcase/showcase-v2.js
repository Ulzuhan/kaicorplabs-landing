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
  const scroller = dialog.querySelector(".image-scroll");
  const image = scroller.querySelector("img");
  const error = dialog.querySelector(".image-error");
  const original = dialog.querySelector(".zoom-bar a");
  const close = dialog.querySelector("[data-close]");
  const fit = dialog.querySelector("[data-fit]");
  const title = dialog.querySelector("#preview-title");
  const buttons = [...dialog.querySelectorAll("[data-format]")];
  let current;

  function show(format) {
    if (!current) return;
    const mobile = format === "mobile";
    const link = mobile ? current.phone : current.desktop;
    dialog.dataset.format = format;
    dialog.removeAttribute("data-fitted");
    for (const button of buttons) {
      button.setAttribute("aria-pressed", String(button.dataset.format === format));
    }
    original.href = link.href;
    error.hidden = true;
    scroller.hidden = false;
    scroller.setAttribute("aria-busy", "true");
    image.width = mobile ? 780 : 1440;
    image.height = mobile ? 1688 : 966;
    image.alt = current.desktop.querySelector("img").alt;
    image.src = link.href;
    scroller.scrollTo(0, 0);
  }

  fit.addEventListener("click", () => {
    dialog.toggleAttribute("data-fitted");
    scroller.scrollTo(0, 0);
  });

  image.addEventListener("load", () => scroller.removeAttribute("aria-busy"));
  image.addEventListener("error", () => {
    if (!dialog.open || !image.hasAttribute("src")) return;
    scroller.removeAttribute("aria-busy");
    scroller.hidden = true;
    error.hidden = false;
  });
  error.querySelector("button").addEventListener("click", () => {
    const choice = dialog.dataset.format;
    buttons.find(button => button.dataset.format === choice).focus();
    image.removeAttribute("src");
    show(choice);
  });
  for (const button of buttons) {
    button.addEventListener("click", () => {
      if (dialog.dataset.format !== button.dataset.format) show(button.dataset.format);
    });
  }
  for (const figure of document.querySelectorAll(".demo-shot")) {
    for (const mode of ["dark", "light"]) {
      const desktop = figure.querySelector(".capture-" + mode);
      const phone = figure.querySelector(".phone-" + mode);
      for (const trigger of [desktop, phone]) {
        trigger.setAttribute("aria-haspopup", "dialog");
        trigger.addEventListener("click", event => {
          if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
          event.preventDefault();
          // WebKit does not focus links on pointer activation. Make the native
          // dialog restore focus to the exact preview that opened it.
          trigger.focus({preventScroll: true});
          current = {desktop, phone};
          title.textContent = figure.dataset.app;
          show(trigger === phone ? "mobile" : "desktop");
          dialog.showModal();
        });
      }
    }
  }
  close.addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", event => {
    if (event.target !== dialog) return;
    const box = dialog.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right ||
        event.clientY < box.top || event.clientY > box.bottom) dialog.close();
  });
  dialog.addEventListener("close", () => {
    if (dialog.open) return;
    image.removeAttribute("src");
    current = null;
  });
})();
