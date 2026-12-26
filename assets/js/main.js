/* Lanka Wind — one small vanilla script. No dependencies. */
(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  // UI strings: Chinese on pages served with <html lang="zh-...">, English otherwise
  const ZH = (document.documentElement.lang || "").toLowerCase().startsWith("zh");
  const T = ZH ? {
    open: "打开菜单", close: "关闭菜单",
    people: (n) => `${n} 人`, tours: (n) => `${n} 条线路`,
    invalid: "请检查标红的信息。", thanks: "谢谢！信息已发送，我们会尽快与您联系。",
    sending: "正在发送…", failed: "发送失败，请直接发邮件至 ",
  } : {
    open: "Open menu", close: "Close menu",
    people: (n) => `${n} ${n === 1 ? "person" : "people"}`, tours: (n) => `${n} ${n === 1 ? "tour" : "tours"}`,
    invalid: "Please check the highlighted fields.", thanks: "Thank you — your message has been sent. We'll be in touch soon.",
    sending: "Sending…", failed: "Sorry, that didn't send. Please email us at ",
  };

  /* Toast ---------------------------------------------------------------- */
  const toastEl = $(".toast");
  let toastTimer;
  function toast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toastEl.hidden = true; }, 3600);
  }

  /* Header: transparent over a photo, solid once scrolled ---------------- */
  const header = $(".header");
  if (header && header.dataset.header === "photo") {
    const onScroll = () => header.classList.toggle("is-scrolled", window.scrollY > 40);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  /* Mobile menu — click/keyboard only, never hover ----------------------- */
  const burger = $(".burger");
  const nav = $("#site-nav");
  if (burger && nav) {
    const setOpen = (open) => {
      burger.setAttribute("aria-expanded", String(open));
      burger.setAttribute("aria-label", open ? T.close : T.open);
      document.body.classList.toggle("menu-open", open);
    };
    burger.addEventListener("click", () => setOpen(burger.getAttribute("aria-expanded") !== "true"));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && document.body.classList.contains("menu-open")) {
        setOpen(false);
        burger.focus();
      }
    });
    $$("a", nav).forEach((a) => a.addEventListener("click", () => setOpen(false)));
    window.matchMedia("(min-width: 961px)").addEventListener("change", (e) => { if (e.matches) setOpen(false); });
  }

  /* Booking panel: tabs + dates + guests --------------------------------- */
  $$("[data-booking]").forEach((panel) => {
    const tabs = $$('[role="tab"]', panel);
    const select = (tab, focus) => {
      tabs.forEach((t) => {
        const on = t === tab;
        t.setAttribute("aria-selected", String(on));
        t.tabIndex = on ? 0 : -1;
        $("#" + t.getAttribute("aria-controls")).hidden = !on;
      });
      if (focus) tab.focus();
    };
    tabs.forEach((tab, i) => {
      tab.addEventListener("click", () => select(tab, false));
      tab.addEventListener("keydown", (e) => {
        const step = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (!step) return;
        e.preventDefault();
        select(tabs[(i + step + tabs.length) % tabs.length], true);
      });
    });

    // Default the dates to a week-long trip starting a fortnight from today.
    const iso = (d) => d.toISOString().slice(0, 10);
    const today = new Date();
    const start = new Date(today.getTime() + 14 * 864e5);
    const end = new Date(start.getTime() + 7 * 864e5);
    $$('input[type="date"]', panel).forEach((input) => {
      input.min = iso(today);
      if (!input.value) input.value = iso(input.dataset.date === "end" ? end : start);
    });
    $$("[data-date-pair]", panel).forEach((pair) => {
      const [a, b] = $$('input[type="date"]', pair);
      if (!a || !b) return;
      a.addEventListener("change", () => {
        b.min = a.value;
        if (b.value < a.value) b.value = a.value;
      });
    });

    $$("[data-stepper]", panel).forEach((stepper) => {
      const out = $("output", stepper);
      const min = Number(stepper.dataset.min || 1);
      const max = Number(stepper.dataset.max || 12);
      // The count lives in data-count: an <output>'s .value is its text ("4 people"), not a number.
      $$("button", stepper).forEach((btn) => btn.addEventListener("click", () => {
        const current = Number(out.dataset.count) || min;
        const next = Math.min(max, Math.max(min, current + Number(btn.dataset.step)));
        out.dataset.count = String(next);
        out.textContent = T.people(next);
      }));
    });

    panel.addEventListener("submit", (e) => {
      e.preventDefault();
      const active = tabs.find((t) => t.getAttribute("aria-selected") === "true");
      const lines = active ? [active.textContent.trim()] : [];
      $$(".field", $(".booking__panel:not([hidden])", panel)).forEach((field) => {
        const label = $(".field__label", field);
        const control = $("input, select, output", field);
        if (label && control && control.value) lines.push(`${label.textContent.trim()}: ${control.value}`);
      });
      // Carry the choices to the contact form, where the visitor adds a name and email.
      try { sessionStorage.setItem("trip-request", lines.join("\n")); } catch { /* storage blocked: form just starts empty */ }
      window.location.href = panel.dataset.booking || "contact.html";
    });
  });

  /* Tours: filter chips, price cap, sort --------------------------------- */
  const grid = $("[data-tour-grid]");
  if (grid) {
    const cards = $$(".tcard", grid);
    const count = $("[data-tour-count]");
    const empty = $("[data-tour-empty]");
    const chips = $$("[data-kind-chip]");
    const cap = $("[data-price-cap]");
    const capOut = $("[data-price-out]");
    const sort = $("[data-sort]");
    cards.forEach((c, i) => { c.dataset.order = i; });

    const apply = () => {
      const kind = (chips.find((c) => c.getAttribute("aria-pressed") === "true") || {}).dataset?.kindChip || "all";
      const max = cap ? Number(cap.value) : Infinity;
      if (capOut) capOut.textContent = `$${max.toLocaleString("en-US")}`;
      let shown = 0;
      cards.forEach((c) => {
        // a card can carry several kinds ("wildlife hill"); cards without a price are never capped out
        const kinds = (c.dataset.kind || "").split(/\s+/);
        const price = c.dataset.price ? Number(c.dataset.price) : 0;
        const ok = (kind === "all" || kinds.includes(kind)) && price <= max;
        c.hidden = !ok;
        if (ok) shown += 1;
      });
      const key = sort ? sort.value : "featured";
      const by = {
        featured: (a, b) => a.dataset.order - b.dataset.order,
        "price-asc": (a, b) => a.dataset.price - b.dataset.price,
        "price-desc": (a, b) => b.dataset.price - a.dataset.price,
        days: (a, b) => a.dataset.days - b.dataset.days,
        "days-desc": (a, b) => b.dataset.days - a.dataset.days,
      }[key] || ((a, b) => a.dataset.order - b.dataset.order);
      cards.slice().sort(by).forEach((c) => grid.appendChild(c));
      if (count) count.textContent = T.tours(shown);
      if (empty) empty.hidden = shown > 0;
    };

    chips.forEach((chip) => chip.addEventListener("click", () => {
      chips.forEach((c) => c.setAttribute("aria-pressed", String(c === chip)));
      apply();
    }));
    cap?.addEventListener("input", apply);
    sort?.addEventListener("change", apply);
    $("[data-tour-reset]")?.addEventListener("click", () => {
      chips.forEach((c, i) => c.setAttribute("aria-pressed", String(i === 0)));
      if (cap) cap.value = cap.max;
      apply();
    });
    apply();
  }

  /* Accordion (itinerary, FAQ) ------------------------------------------- */
  $$("[data-accordion] .acc__btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const open = btn.getAttribute("aria-expanded") === "true";
      btn.setAttribute("aria-expanded", String(!open));
      $("#" + btn.getAttribute("aria-controls")).hidden = open;
    });
  });

  /* Tour gallery thumbnails ---------------------------------------------- */
  const stage = $("[data-gallery-stage]");
  if (stage) {
    const thumbs = $$("[data-gallery-thumb]");
    thumbs.forEach((thumb) => thumb.addEventListener("click", () => {
      stage.src = thumb.dataset.full;
      stage.alt = thumb.dataset.alt;
      thumbs.forEach((t) => t.setAttribute("aria-pressed", String(t === thumb)));
    }));
  }

  /* Contact form: pick up the trip chosen in the home page booking panel --- */
  const message = $("#c-msg");
  if (message) {
    try {
      const trip = sessionStorage.getItem("trip-request");
      if (trip && !message.value) message.value = trip + "\n\n";
      sessionStorage.removeItem("trip-request");
    } catch { /* storage blocked */ }
  }

  /* Email forms: validate, then send through FormSubmit --------------------
     The inbox is the address in each form's action="https://formsubmit.co/…". */
  $$("[data-mail-form]").forEach((form) => {
    const note = $(".form-note", form);
    const button = $('[type="submit"]', form);
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (button.disabled) return;
      const invalid = $$("input, select, textarea", form).filter((f) => !f.checkValidity());
      $$(".is-invalid", form).forEach((f) => f.classList.remove("is-invalid"));
      $$("[aria-invalid]", form).forEach((f) => f.removeAttribute("aria-invalid"));
      if (invalid.length) {
        invalid.forEach((f) => {
          f.classList.add("is-invalid");
          f.setAttribute("aria-invalid", "true");
        });
        invalid[0].focus();
        if (note) note.textContent = T.invalid;
        return;
      }

      const data = Object.fromEntries(new FormData(form));
      data.page = document.title;
      data._subject = `${form.dataset.mailForm} — Lanka Wind website`;
      data._template = "table";
      const action = form.getAttribute("action");
      const abort = new AbortController();
      const timer = setTimeout(() => abort.abort(), 20000);
      button.disabled = true;
      if (note) note.textContent = T.sending;
      try {
        const res = await fetch(action.replace("formsubmit.co/", "formsubmit.co/ajax/"), {
          method: "POST",
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify(data),
          signal: abort.signal,
        });
        const reply = await res.json();
        if (!res.ok || String(reply.success) !== "true") throw new Error(reply.message || res.status);
        if (note) note.textContent = T.thanks;
        form.reset();
      } catch (err) {
        console.error("Form not sent:", err);
        // Keep what they typed and offer a direct email instead.
        const link = document.createElement("a");
        link.textContent = action.split("/").pop();
        link.href = `mailto:${link.textContent}?subject=${encodeURIComponent(form.dataset.mailForm)}&body=${encodeURIComponent(data.message || "")}`;
        link.style.textDecoration = "underline";
        if (note) note.replaceChildren(T.failed, link);
      } finally {
        clearTimeout(timer);
        button.disabled = false;
      }
    });
  });

  /* Reveal on scroll ----------------------------------------------------- */
  const reveals = $$("[data-reveal]");
  if (reveals.length && !reduceMotion && "IntersectionObserver" in window) {
    document.documentElement.classList.add("js-reveal");
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-in");
        io.unobserve(entry.target);
      });
    }, { rootMargin: "0px 0px -8% 0px" });
    reveals.forEach((el) => io.observe(el));
  }

  $$("[data-year]").forEach((el) => { el.textContent = new Date().getFullYear(); });
})();
