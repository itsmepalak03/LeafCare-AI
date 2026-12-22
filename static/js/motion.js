/* LeafCare AI - motion layer (GSAP + ScrollTrigger + Lenis, bundled locally in static/vendor).
 *
 * Presentation only: never touches forms, uploads, fetch calls, data or routes.
 *  - animates transform / opacity / clip-path only
 *  - respects prefers-reduced-motion (the page is then simply static)
 *  - if the libraries fail to load the page stays fully usable (CSS safety timer in base.html)
 * Authoring hooks (add as attributes in templates):
 *   data-split              headline words rise from a mask          data-reveal[="wipe|leaf"]   fade-up / image wipe / leaf drop-in
 *   data-stagger            children reveal one after another         data-draw (on .rule)         hairline draws itself
 *   data-speed="0.12"       scroll parallax                           data-depth="1"               pointer parallax (hero)
 *   data-count              number counts up                          svg.draw                     strokes draw themselves
 */
(() => {
  "use strict";
  const root = document.documentElement;
  const $ = (sel, ctx = document) => ctx.querySelector(sel);
  const $$ = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));
  const reduce = root.classList.contains("reduce");
  let lenis = null;

  /* ============================================================ header, progress (no library needed) */
  const header = $("#site-header"), bar = $("#scroll-progress");
  let lastY = window.scrollY, ticking = false;
  function onScroll() {
    ticking = false;
    const y = window.scrollY, max = root.scrollHeight - window.innerHeight;
    if (bar) bar.style.transform = `scaleX(${max > 0 ? Math.min(y / max, 1) : 0})`;
    if (header) {
      header.classList.toggle("is-scrolled", y > 24);
      if (!root.classList.contains("menu-open")) {
        if (y > lastY + 6 && y > 140 && !header.contains(document.activeElement)) header.classList.add("is-hidden");
        else if (y < lastY - 6 || y < 140) header.classList.remove("is-hidden");
      }
    }
    lastY = y;
  }
  window.addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  window.addEventListener("resize", onScroll);
  onScroll();

  /* ============================================================ mobile menu */
  const toggle = $(".menu-toggle"), menu = $("#mobile-menu");
  function setMenu(open) {
    root.classList.toggle("menu-open", open);
    if (toggle) { toggle.setAttribute("aria-expanded", String(open)); toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu"); }
    if (menu) menu.setAttribute("aria-hidden", String(!open));
    if (header && open) header.classList.remove("is-hidden");
    if (lenis) open ? lenis.stop() : lenis.start();
    document.body.style.overflow = open ? "hidden" : "";
  }
  if (toggle) toggle.addEventListener("click", () => setMenu(!root.classList.contains("menu-open")));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && root.classList.contains("menu-open")) { setMenu(false); toggle.focus(); } });
  window.addEventListener("resize", () => { if (window.innerWidth > 920 && root.classList.contains("menu-open")) setMenu(false); });
  $$("#mobile-menu a").forEach((a) => a.addEventListener("click", () => { document.body.style.overflow = ""; }));

  /* ============================================================ horizontal specimen scroller (drag + buttons) */
  $$(".scroller").forEach((sc) => {
    let down = false, moved = false, startX = 0, startLeft = 0;
    sc.addEventListener("pointerdown", (e) => { if (e.pointerType !== "mouse" || e.button !== 0) return; down = true; moved = false; startX = e.clientX; startLeft = sc.scrollLeft; });
    window.addEventListener("pointermove", (e) => {
      if (!down) return;
      const dx = e.clientX - startX;
      if (Math.abs(dx) > 5) { moved = true; sc.classList.add("is-dragging"); }
      sc.scrollLeft = startLeft - dx;
    });
    window.addEventListener("pointerup", () => { if (!down) return; down = false; setTimeout(() => sc.classList.remove("is-dragging"), 0); });
    sc.addEventListener("click", (e) => { if (moved) { e.preventDefault(); e.stopPropagation(); moved = false; } }, true);
    $$("[data-scroll]").forEach((btn) => btn.addEventListener("click", () =>
      sc.scrollBy({ left: (btn.dataset.scroll === "next" ? 1 : -1) * sc.clientWidth * 0.7, behavior: reduce ? "auto" : "smooth" })));
  });

  /* ============================================================ page transition (soft fade between pages) */
  if (!reduce) {
    document.addEventListener("click", (e) => {
      const a = e.target.closest("a[href]");
      if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      if ((a.target && a.target !== "_self") || a.hasAttribute("download") || a.hasAttribute("data-no-transition")) return;
      const url = new URL(a.href, location.href);
      if (url.origin !== location.origin || (url.pathname === location.pathname && url.search === location.search)) return;
      if (/\.(csv|pdf|zip)$/i.test(url.pathname)) return;
      e.preventDefault();
      root.classList.add("page-leaving");
      setTimeout(() => { location.href = url.href; }, 280);
    });
    window.addEventListener("pageshow", (e) => { if (e.persisted) root.classList.remove("page-leaving"); });
  }

  /* ============================================================ everything below needs GSAP */
  if (!window.gsap || !window.ScrollTrigger) return;          // CSS safety timer reveals the page
  gsap.registerPlugin(ScrollTrigger);
  clearTimeout(window.__fs);                                  // libraries are running: cancel the safety timer
  if (reduce) { window.LeafMotion = { refresh() {}, lenis: null }; return; }

  /* ---------- smooth scroll ---------- */
  if (window.Lenis) {
    lenis = new Lenis({ lerp: 0.1, smoothWheel: true });
    lenis.on("scroll", ScrollTrigger.update);
    gsap.ticker.add((t) => lenis.raf(t * 1000));
    gsap.ticker.lagSmoothing(0);
  }

  /* ---------- split headlines into masked words ---------- */
  function splitWords(el) {
    el.setAttribute("aria-label", el.textContent.replace(/\s+/g, " ").trim());
    const walk = (node) => Array.from(node.childNodes).forEach((child) => {
      if (child.nodeType === 3) {
        const frag = document.createDocumentFragment();
        child.nodeValue.split(/(\s+)/).forEach((part) => {
          if (!part) return;
          if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(" ")); return; }
          const w = document.createElement("span"), wi = document.createElement("span");
          w.className = "w"; wi.className = "wi"; w.setAttribute("aria-hidden", "true"); wi.textContent = part; w.appendChild(wi); frag.appendChild(w);
        });
        node.replaceChild(frag, child);
      } else if (child.nodeType === 1 && child.tagName !== "BR") walk(child);
    });
    walk(el);
    el.classList.add("is-split");
  }
  const splitEls = $$("[data-split]");
  splitEls.forEach(splitWords);
  gsap.set($$("[data-split] .wi"), { x: 0, y: 0, yPercent: 112 });        // explicit start state (replaces the CSS one)
  const heroSplit = $(".hero [data-split]");
  splitEls.filter((el) => el !== heroSplit).forEach((el) =>
    ScrollTrigger.create({ trigger: el, start: "top 90%", once: true, onEnter: () =>
      gsap.to($$(".wi", el), { yPercent: 0, duration: 1.15, ease: "power4.out", stagger: 0.055 }) }));

  /* ---------- hero intro timeline ---------- */
  const hero = $(".hero");
  if (hero) {
    const tl = gsap.timeline({ defaults: { ease: "power4.out" }, delay: 0.15 });
    if (heroSplit) tl.to($$(".wi", heroSplit), { yPercent: 0, duration: 1.25, stagger: 0.075 }, 0);
    tl.fromTo($$("[data-intro='fade']", hero), { opacity: 0, y: 22 }, { opacity: 1, y: 0, duration: 1, stagger: 0.12 }, 0.55);
    const arch = $(".arch", hero);
    if (arch) tl.fromTo(arch, { clipPath: "inset(100% 0 0 0)", opacity: 1 }, { clipPath: "inset(0% 0 0 0)", duration: 1.5, ease: "power4.inOut" }, 0.1);
    $$(".leaf", hero).forEach((leaf, i) => tl.fromTo($("img", leaf), { opacity: 0, y: 90, scale: 0.9 }, { opacity: 1, y: 0, scale: 1, duration: 1.5, ease: "power3.out" }, 0.55 + i * 0.16));
    const pins = $$(".pin", hero);
    if (pins.length) tl.from(pins, { scale: 0, transformOrigin: "50% 50%", duration: 0.7, ease: "back.out(2.4)", stagger: 0.16 }, 1.7);
    const callout = $(".callout", hero), line = $(".callout-line path", hero);
    if (callout) tl.fromTo(callout, { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 1 }, 2.05);
    if (line) { line.setAttribute("pathLength", "1"); line.style.strokeDasharray = "1"; line.style.strokeDashoffset = "1"; tl.to(line, { strokeDashoffset: 0, duration: 1, ease: "power2.inOut" }, 1.95); }
    tl.add(() => $$("[data-intro]", hero).forEach((el) => { el.removeAttribute("data-intro"); gsap.set(el, { clearProps: "opacity,transform" }); }));
  }

  /* leader line from the first lesion pin to the example callout (recomputed on resize) */
  function placeLeader() {
    const vis = $(".hero-visual"), pin = $(".pin[data-lead] .dot"), call = $(".callout"), svg = $(".callout-line");
    if (!vis || !pin || !call || !svg) return;
    const v = vis.getBoundingClientRect(), p = pin.getBoundingClientRect(), c = call.getBoundingClientRect();
    if (!v.width) return;
    svg.setAttribute("viewBox", `0 0 ${v.width} ${v.height}`);
    const x1 = p.left + p.width / 2 - v.left, y1 = p.top + p.height / 2 - v.top, x2 = c.left - v.left + c.width * 0.22, y2 = c.top - v.top;
    $("path", svg).setAttribute("d", `M${x1.toFixed(1)} ${y1.toFixed(1)} C${x1.toFixed(1)} ${((y1 + y2) / 2).toFixed(1)} ${x2.toFixed(1)} ${((y1 + y2) / 2).toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`);
  }
  placeLeader();
  window.addEventListener("resize", placeLeader);
  window.addEventListener("load", placeLeader);

  /* ---------- scroll parallax + pointer parallax ---------- */
  $$("[data-speed]").forEach((el) => {
    const section = el.closest(".hero") || el;
    gsap.to(el, { yPercent: -parseFloat(el.dataset.speed) * 100, ease: "none",
      scrollTrigger: { trigger: section, start: section === el ? "top bottom" : "top top", end: "bottom top", scrub: 0.8 } });
  });
  if (window.matchMedia("(hover: hover)").matches) {
    const vis = $(".hero-visual");
    if (vis) {
      const movers = $$("[data-depth]", vis).map((el) => ({ qx: gsap.quickTo(el, "x", { duration: 1.1, ease: "power3" }), qy: gsap.quickTo(el, "y", { duration: 1.1, ease: "power3" }), d: parseFloat(el.dataset.depth) }));
      const area = $(".hero");
      area.addEventListener("pointermove", (e) => {
        const r = area.getBoundingClientRect(), px = (e.clientX - r.left) / r.width - 0.5, py = (e.clientY - r.top) / r.height - 0.5;
        movers.forEach((m) => { m.qx(px * m.d * 34); m.qy(py * m.d * 26); });
      });
      area.addEventListener("pointerleave", () => movers.forEach((m) => { m.qx(0); m.qy(0); }));
    }
  }

  /* ---------- scroll reveals ---------- */
  $$("[data-stagger]").forEach((box) => Array.from(box.children).forEach((c) => { if (!c.hasAttribute("data-reveal")) c.setAttribute("data-reveal", ""); }));
  const variants = {
    "": { opacity: 1, y: 0, duration: 1, ease: "power3.out" },
    wipe: { clipPath: "inset(0 0 0% 0)", duration: 1.5, ease: "power3.inOut" },
    leaf: { opacity: 1, y: 0, rotation: 0, scale: 1, duration: 1.3, ease: "power3.out" },
  };
  ["", "wipe", "leaf"].forEach((kind) => {
    const sel = kind ? `[data-reveal="${kind}"]` : '[data-reveal=""]';
    if (!$$(sel).length) return;
    ScrollTrigger.batch(sel, { start: "top 92%", once: true, interval: 0.1, batchMax: 8,
      onEnter: (batch) => gsap.to(batch, { ...variants[kind], stagger: 0.1, overwrite: true,
        onComplete: () => batch.forEach((el) => { el.removeAttribute("data-reveal"); gsap.set(el, { clearProps: "opacity,transform,clipPath" }); }) }) });
  });

  /* ---------- hairlines, bars, gauges ---------- */
  $$(".rule[data-draw]").forEach((el) => ScrollTrigger.create({ trigger: el, start: "top 94%", once: true, onEnter: () => gsap.to(el, { scaleX: 1, duration: 1.5, ease: "power3.inOut" }) }));
  const grow = (sel, vars = {}) => $$(sel).length && ScrollTrigger.batch(sel, { start: "top 96%", once: true, interval: 0.08,
    onEnter: (b) => gsap.to(b, { scaleX: 1, scaleY: 1, duration: 1.3, ease: "power3.out", stagger: 0.07, ...vars }) });
  grow(".fillbar i"); grow(".sev-bar i"); grow(".stack i"); grow(".days div"); grow(".scale i", { delay: 0.3, ease: "back.out(2)" });

  /* ---------- SVG stroke drawing ---------- */
  const SHAPES = "path, circle, line, polyline, rect, ellipse";
  $$("svg.draw").forEach((svg) => {
    const shapes = $$(SHAPES, svg);
    shapes.forEach((s) => { s.setAttribute("pathLength", "1"); s.style.strokeDasharray = "1"; s.style.strokeDashoffset = "1"; });
    ScrollTrigger.create({ trigger: svg, start: "top 98%", once: true, onEnter: () =>
      gsap.to(shapes, { strokeDashoffset: 0, duration: 1.6, ease: "power2.inOut", stagger: { amount: shapes.length > 40 ? 2.2 : 0.6 }, delay: 0.1 }) });
  });
  $$("svg.ring").forEach((svg) => {
    const arc = $(".ring-value", svg), value = parseFloat(svg.dataset.value) || 0;
    if (!arc) return;
    arc.style.strokeDasharray = "0 100";
    ScrollTrigger.create({ trigger: svg, start: "top 98%", once: true, onEnter: () => gsap.to(arc, { strokeDasharray: `${value} 100`, duration: 1.8, ease: "power3.out", delay: 0.25 }) });
  });

  /* ---------- count-up numbers ---------- */
  $$("[data-count]").forEach((el) => {
    const node = Array.from(el.childNodes).find((n) => n.nodeType === 3 && /\d/.test(n.nodeValue));
    const m = node && node.nodeValue.match(/-?\d[\d,]*\.?\d*/);
    if (!m) return;
    const original = node.nodeValue, raw = m[0], pre = original.slice(0, m.index), post = original.slice(m.index + raw.length);
    const target = parseFloat(raw.replace(/,/g, "")), decimals = (raw.split(".")[1] || "").length;
    if (!isFinite(target) || target === 0) return;
    const fmt = (v) => (raw.includes(",") ? Math.round(v).toLocaleString("en-US") : v.toFixed(decimals));
    node.nodeValue = pre + fmt(0) + post;
    const state = { v: 0 };
    ScrollTrigger.create({ trigger: el, start: "top 94%", once: true, onEnter: () => gsap.to(state, { v: target, duration: 1.7, ease: "power2.out", delay: 0.2,
      onUpdate: () => { node.nodeValue = pre + fmt(state.v) + post; }, onComplete: () => { node.nodeValue = original; } }) });
  });

  window.addEventListener("load", () => { ScrollTrigger.refresh(); placeLeader(); });
  window.LeafMotion = { refresh: () => ScrollTrigger.refresh(), lenis };
})();
