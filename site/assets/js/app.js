/* App entry point: the top bar, the hash router, the kit's pixel characters (<ust-avatar>),
 * the dialog for a visitor's own API key (site/play/js/providers/keystore.js), the resizable list rail,
 * deferred KaTeX hydration, the zoom dialog, and the seven views.
 */
import { parseRoute } from "./router.js";
import { createStore, hydratePendingMath, ENABLE_EXTERNAL_CORRELATES } from "./data.js";
import { renderStart } from "./exposition.js";
import { renderRatings } from "./ratings.js";
import { renderGames } from "./workbench.js";
import { renderFindings, renderStudies, renderMethod, renderAudit } from "./studies_audit.js";
import { setKey, forgetAll } from "../../play/js/providers/keystore.js";

const VIEW = document.getElementById("view");
const store = createStore({ dataPath: "data", inspectPath: "inspect/data" });
let CORE = null;

const PROVIDERS = [
  ["openrouter", "OpenRouter"],
  ["anthropic", "Anthropic"],
  ["openai", "OpenAI"],
  ["google", "Google"],
];

const LAB_TO_AVATAR = {
  openai: "gpt",
  anthropic: "claude",
  google: "gemini",
  "x-ai": "grok",
  moonshotai: "kimi",
};

/* A character at rest. Drawn as the kit's <ust-avatar> element, so that kit/assets/css/avatar.css keeps the glasses,
 * the paper, the thinking squares, the drop and the sparks put away until a pose asks for them. */
function renderAvatar(who, unit = 3, opts = {}) {
  const key = LAB_TO_AVATAR[who] || who;
  const known = typeof window !== "undefined" && window.UST && window.UST.avatar
    && (window.UST.avatar.names.includes(key) || window.UST.avatar.extras.includes(key));
  if (known && window.customElements && window.customElements.get("ust-avatar")) {
    const name = opts.name ? ` name="${String(opts.name).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]))}"` : "";
    const id = opts.id ? ` id="${opts.id}"` : "";
    return `<ust-avatar${id} who="${key}" pose="${opts.pose || "idle"}" unit="${unit}"${name}${opts.flip ? " flip" : ""} aria-hidden="true"></ust-avatar>`;
  }
  return `<span style="display:inline-block;width:12px;height:12px;background:var(--lab-${who},var(--accent))" aria-hidden="true"></span>`;
}

function setNav(viewName) {
  document.querySelectorAll(".section-rail a[data-v]").forEach((a) => {
    if (a.dataset.v === viewName) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
}

/* On a narrow screen the section rail waits behind the word Menu and opens as a drawer. */
function setRail(open) {
  document.body.classList.toggle("rail-open", open);
  const t = document.getElementById("rail-toggle");
  if (t) { t.setAttribute("aria-expanded", String(open)); t.textContent = open ? "Close" : "Menu"; }
}
function initRail() {
  const t = document.getElementById("rail-toggle");
  const scrim = document.getElementById("rail-scrim");
  const rail = document.getElementById("section-rail");
  if (t) t.addEventListener("click", () => setRail(!document.body.classList.contains("rail-open")));
  if (scrim) scrim.addEventListener("click", () => setRail(false));
  if (rail) rail.addEventListener("click", (ev) => { if (ev.target.closest("a")) setRail(false); });
  document.addEventListener("keydown", (ev) => { if (ev.key === "Escape") setRail(false); });
}

function openKeyDialog() {
  return new Promise((resolve) => {
    const dlg = document.getElementById("key-dialog");
    const box = document.getElementById("key-provider");
    const inp = document.getElementById("key-input");
    const rem = document.getElementById("key-remember");
    const err = document.getElementById("key-error");
    if (!dlg) { resolve(null); return; }
    let prov = "openrouter";
    const drawProv = () => {
      box.innerHTML = PROVIDERS.map(([id, name]) => `<button type="button" data-p="${id}" aria-pressed="${id === prov}">${name}</button>`).join("");
    };
    drawProv();
    inp.value = "";
    err.hidden = true;
    box.onclick = (ev) => { const b = ev.target.closest("button"); if (b) { prov = b.dataset.p; drawProv(); } };
    const finish = (v) => { if (dlg.open) dlg.close(); resolve(v); };
    document.getElementById("key-close").onclick = () => finish(null);
    document.getElementById("key-forget").onclick = () => { forgetAll(); finish(null); };
    document.getElementById("key-save").onclick = () => {
      try { setKey(prov, inp.value.trim(), { remember: rem.checked }); finish(prov); }
      catch { err.textContent = "That does not look like an API key."; err.hidden = false; }
    };
    dlg.oncancel = () => resolve(null);
    if (!dlg.open) dlg.showModal();
    inp.focus();
  });
}

function openZoom(title, html) {
  const dlg = document.getElementById("zoom-dialog");
  if (!dlg) return;
  document.getElementById("zoom-title").textContent = title;
  document.getElementById("zoom-body").innerHTML = html;
  if (!dlg.open) dlg.showModal();
}

function initDialogsAndRail() {
  const zDlg = document.getElementById("zoom-dialog");
  const zClose = document.getElementById("zoom-close");
  if (zClose && zDlg) zClose.addEventListener("click", () => zDlg.close());

  /* Two rails can be dragged at their inner edge: the section menu and a page's own list. Each keeps its width in a
     CSS variable, within limits, saved in this browser. Arrow keys move the edge, a double click resets it. */
  const RAILS = {
    sections: { prop: "--section-width", min: 150, max: 340, key: "ust.rail.sections" },
    bench: { prop: "--bench-rail", min: 220, max: 420, key: "ust.bench.rail" },
  };
  const rootEl = document.documentElement;
  const sync = () => document.querySelectorAll("[data-rail]").forEach((h) => {
    const cfg = RAILS[h.dataset.rail];
    if (!cfg || !h.offsetWidth) return;
    const px = Math.round(h.parentElement.getBoundingClientRect().width);
    h.setAttribute("aria-valuemin", cfg.min);
    h.setAttribute("aria-valuemax", cfg.max);
    h.setAttribute("aria-valuenow", px);
    h.setAttribute("aria-valuetext", `${px} pixels`);
  });
  const setWidth = (name, requested, save) => {
    const cfg = RAILS[name];
    if (!cfg) return;
    const value = requested == null ? null : Math.round(Math.max(cfg.min, Math.min(cfg.max, requested)));
    if (value == null) rootEl.style.removeProperty(cfg.prop);
    else rootEl.style.setProperty(cfg.prop, `${value}px`);
    if (save) {
      try {
        if (value == null) localStorage.removeItem(cfg.key);
        else localStorage.setItem(cfg.key, String(value));
      } catch { /* storage can be off */ }
    }
    sync();
  };
  for (const [name, cfg] of Object.entries(RAILS)) {
    try {
      const saved = Number(localStorage.getItem(cfg.key));
      if (Number.isFinite(saved) && saved >= cfg.min && saved <= cfg.max) rootEl.style.setProperty(cfg.prop, `${saved}px`);
    } catch { /* ignore */ }
  }

  let drag = null;
  document.addEventListener("pointerdown", (ev) => {
    const h = ev.target.closest && ev.target.closest("[data-rail]");
    if (!h || ev.button !== 0 || !ev.isPrimary) return;
    drag = { h, id: ev.pointerId, x: ev.clientX, w: h.parentElement.getBoundingClientRect().width };
    h.focus({ preventScroll: true });
    try { h.setPointerCapture(ev.pointerId); } catch { /* a pointer that cannot be captured still drags */ }
    rootEl.classList.add("dragging-rail");
    h.classList.add("is-dragging");
    ev.preventDefault();
  });
  document.addEventListener("pointermove", (ev) => {
    if (drag && ev.pointerId === drag.id) setWidth(drag.h.dataset.rail, drag.w + ev.clientX - drag.x, false);
  });
  const endDrag = (ev) => {
    if (!drag || ev.pointerId !== drag.id) return;
    const { h, w, x } = drag;
    drag = null;
    if (ev.type === "pointerup" && ev.clientX !== x) setWidth(h.dataset.rail, h.parentElement.getBoundingClientRect().width, true);
    else if (ev.type === "pointercancel") setWidth(h.dataset.rail, w, false);
    rootEl.classList.remove("dragging-rail");
    h.classList.remove("is-dragging");
  };
  document.addEventListener("pointerup", endDrag);
  document.addEventListener("pointercancel", endDrag);
  document.addEventListener("keydown", (ev) => {
    const h = ev.target.closest && ev.target.closest("[data-rail]");
    const cfg = h && RAILS[h.dataset.rail];
    if (!cfg) return;
    const now = h.parentElement.getBoundingClientRect().width;
    const to = ev.key === "ArrowLeft" ? now - 12 : ev.key === "ArrowRight" ? now + 12 : ev.key === "Home" ? cfg.min : ev.key === "End" ? cfg.max : null;
    if (to == null) return;
    setWidth(h.dataset.rail, to, true);
    ev.preventDefault();
  });
  document.addEventListener("dblclick", (ev) => {
    const h = ev.target.closest && ev.target.closest("[data-rail]");
    if (h) { setWidth(h.dataset.rail, null, true); ev.preventDefault(); }
  });
  sync();
}

function scheduleMathHydration() {
  if (hydratePendingMath(VIEW)) return;
  let tries = 0;
  const iv = setInterval(() => {
    if (hydratePendingMath(VIEW) || ++tries > 25) clearInterval(iv);
  }, 120);
}

async function dispatch() {
  if (!CORE) return;
  const route = parseRoute(location.hash);
  const ctx = { core: CORE, store, route, avatar: renderAvatar, openKeyDialog, openZoom };
  setNav(route.view);

  if (route.view === "start") renderStart(VIEW, ctx);
  else if (route.view === "ratings") renderRatings(VIEW, ctx);
  else if (route.view === "games") await renderGames(VIEW, ctx);
  else if (route.view === "findings") renderFindings(VIEW, ctx);
  else if (route.view === "studies") await renderStudies(VIEW, ctx);
  else if (route.view === "method") renderMethod(VIEW, ctx);
  else if (route.view === "audit") await renderAudit(VIEW, ctx);
  else renderStart(VIEW, ctx);

  scheduleMathHydration();
  if (!route.anchor && !route.finding && !route.msg) window.scrollTo(0, 0);
}

async function boot() {
  initDialogsAndRail();
  initRail();
  const brandCast = document.getElementById("brandcast");
  if (brandCast) {
    brandCast.innerHTML = renderAvatar("judge", 4);   // the judge alone, at rest, without glasses; 4 px a cell, so every cell is whole pixels
  }

  try {
    const [core, ext] = await Promise.all([
      store.getCore(),
      ENABLE_EXTERNAL_CORRELATES ? store.getExternal() : Promise.resolve(null),
    ]);
    CORE = core;
    if (CORE && CORE.build_id) store.setBuildId(CORE.build_id);
    if (ext && ext.models && CORE && CORE.ratings && Array.isArray(CORE.ratings.models)) {
      for (const m of CORE.ratings.models) {
        if (!m.external && ext.models[m.id]) m.external = ext.models[m.id];
      }
    }
  } catch (err) {
    VIEW.innerHTML = `<div class="view"><div class="card"><h2>Could not load benchmark data</h2><p>${String(err)}</p></div></div>`;
    return;
  }

  window.addEventListener("hashchange", dispatch);
  /* The layout follows the window's width with CSS alone. A route is never drawn again because the width changed:
     that threw away what the visitor had on the page (a round of Play, a playing video, an opened drawer, the place
     they had scrolled to). A chart therefore keeps the size it was drawn at until its route is opened again.
     The one thing done here: the narrow window's menu is put away when the window grows wide enough for the rail. */
  if (typeof window.matchMedia === "function") {
    const wide = window.matchMedia("(min-width: 901px)");
    if (wide.addEventListener) wide.addEventListener("change", () => { if (wide.matches) setRail(false); });
  }
  /* For a page that wants to draw one of its own charts again at the new size: the event "ust:width" on window,
     sent once the content column has settled at another width (the window was resized, the rail was dragged). */
  if (typeof ResizeObserver === "function") {
    let last = Math.round(VIEW.clientWidth), timer = null;
    new ResizeObserver(() => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        const now = Math.round(VIEW.clientWidth);
        if (now === last) return;
        last = now;
        window.dispatchEvent(new CustomEvent("ust:width", { detail: { width: now } }));
      }, 150);
    }).observe(VIEW);
  }
  await dispatch();
}

boot();
