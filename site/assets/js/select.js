/* Every drop-down of the site, drawn by the site.
 *
 * The owner, 8 December 2026, with a picture of the system's own menu (rounded, shadowed, in the system face) over
 * the ratings page: "the ~drop downs are kinda bad still, they do not match the style." and, of the long list of
 * secrets on the short-messages page, "these large pannels still follow a sad defualt".
 *
 * A <select> keeps its closed look only as long as the browser draws its open menu, and that menu cannot be styled.
 * So this script stands a button and a list in the site's style in front of every <select> and keeps the <select>
 * itself, hidden, as the value: a page reads select.value and listens for "change" exactly as before, and no page
 * has to know about this file. New selects are picked up as pages draw themselves.
 *
 * While a list is open it hangs from <body> (position: fixed, placed at its field), because several fields stand
 * inside boxes that scroll, and such a box would cut the list or scroll under it. It follows its field when the
 * page scrolls and goes back beside the field when it closes.
 *
 * Keys: Enter, Space or an arrow opens; arrows, Home, End and typed letters move; Enter or Space chooses;
 * Escape or Tab closes.
 */
const seen = new WeakSet();
const relabel = new WeakMap();      // select -> the function that writes its chosen option on its button
let open = null;      // { close, place, btn, list } of the menu that is open now

function upgrade(sel) {
  if (seen.has(sel) || sel.multiple || sel.size > 1 || sel.closest("[data-native-select]")) return;
  seen.add(sel);

  const wrap = document.createElement("span");
  wrap.className = "sel";
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "sel-btn";
  btn.setAttribute("aria-haspopup", "listbox");
  btn.setAttribute("aria-expanded", "false");
  if (sel.getAttribute("aria-label")) btn.setAttribute("aria-label", sel.getAttribute("aria-label"));
  const now = document.createElement("span");
  now.className = "sel-now";
  btn.appendChild(now);
  const list = document.createElement("div");
  list.className = "sel-list";
  list.setAttribute("role", "listbox");
  list.tabIndex = -1;
  list.hidden = true;

  sel.parentNode.insertBefore(wrap, sel);
  wrap.append(btn, list, sel);      // the button first: a click on the field's label then goes to it
  sel.hidden = true;
  sel.tabIndex = -1;
  sel.setAttribute("aria-hidden", "true");

  let items = [];      // [{ el, option }]
  let active = -1;
  let typed = "", typedAt = 0;
  let wasOpen = false;

  const label = () => {
    const o = sel.selectedOptions[0];
    now.textContent = o ? o.textContent : "";
    btn.disabled = sel.disabled;
  };
  const build = () => {
    list.textContent = "";
    items = [];
    const add = (option, parent) => {
      const el = document.createElement("div");
      el.className = "sel-opt";
      el.setAttribute("role", "option");
      el.id = `selopt-${Math.random().toString(36).slice(2, 9)}`;
      el.textContent = option.textContent;
      if (option.disabled) el.setAttribute("aria-disabled", "true");
      el.setAttribute("aria-selected", String(option.selected));
      parent.appendChild(el);
      items.push({ el, option });
    };
    for (const child of sel.children) {
      if (child.tagName === "OPTGROUP") {
        const group = document.createElement("div");
        group.className = "sel-group";
        group.setAttribute("role", "group");
        const name = document.createElement("div");
        name.className = "sel-group-name";
        name.textContent = child.label;
        group.appendChild(name);
        for (const o of child.children) add(o, group);
        list.appendChild(group);
      } else if (child.tagName === "OPTION") add(child, list);
    }
  };
  /* the height of the group name that stays at the top of the list while its options scroll */
  const bandOver = (el) => (el.parentNode !== list && el.parentNode.firstElementChild !== el ? el.parentNode.firstElementChild.offsetHeight : 0);
  const reveal = (el) => {
    const top = el.offsetTop - bandOver(el), bottom = el.offsetTop + el.offsetHeight;
    if (top < list.scrollTop) list.scrollTop = top;
    else if (bottom > list.scrollTop + list.clientHeight) list.scrollTop = bottom - list.clientHeight;
  };
  const setActive = (i, scroll = true) => {
    if (!items.length) return;
    active = Math.max(0, Math.min(items.length - 1, i));
    items.forEach((it, k) => it.el.classList.toggle("on", k === active));
    list.setAttribute("aria-activedescendant", items[active].el.id);
    if (scroll) reveal(items[active].el);
  };
  const step = (from, by) => {
    let i = from;
    for (let n = 0; n < items.length; n++) {
      i = Math.max(0, Math.min(items.length - 1, i + by));
      if (!items[i].option.disabled) return i;
      if (i === 0 || i === items.length - 1) break;
    }
    return from;
  };
  const close = (refocus = false) => {
    if (list.hidden) return;
    list.hidden = true;
    wrap.classList.remove("open");
    btn.setAttribute("aria-expanded", "false");
    if (open && open.close === close) open = null;
    if (wrap.isConnected) wrap.insertBefore(list, sel); else list.remove();
    if (refocus && btn.isConnected) btn.focus();
  };
  /* The list stands under its field, as wide as the field at least; where there is too little room under the field
   * it stands over it; it never leaves the window, and scrolls inside itself when it is longer than its room. */
  const place = () => {
    const b = btn.getBoundingClientRect();
    const vw = document.documentElement.clientWidth, vh = window.innerHeight;
    if (b.bottom < 0 || b.top > vh) { close(); return; }
    const kept = list.scrollTop;
    list.style.maxHeight = "none";
    list.style.minWidth = `${Math.min(b.width, vw - 16)}px`;
    list.style.maxWidth = `${Math.min(Math.max(b.width, 560), vw - 16)}px`;
    const below = vh - b.bottom - 18, above = b.top - 18;
    const up = below < Math.min(list.scrollHeight + 4, 240) && above > below;
    list.style.maxHeight = `${Math.max(120, Math.min(480, up ? above : below))}px`;
    list.style.left = `${Math.max(8, Math.min(b.left, vw - 8 - list.offsetWidth))}px`;
    if (up) { list.style.top = "auto"; list.style.bottom = `${vh - b.top + 6}px`; }
    else { list.style.bottom = "auto"; list.style.top = `${b.bottom + 6}px`; }
    list.scrollTop = kept;
  };
  const show = () => {
    if (sel.disabled) return;
    if (open) open.close();
    build();
    document.body.appendChild(list);
    list.hidden = false;
    wrap.classList.add("open");
    btn.setAttribute("aria-expanded", "true");
    open = { close, place, btn, list };
    place();
    setActive(Math.max(0, items.findIndex((it) => it.option.selected)), false);
    // the chosen option opens in the middle of the list, with what stands before and after it in view
    const el = items[active] && items[active].el;
    if (el) list.scrollTop = Math.max(0, el.offsetTop - (list.clientHeight - el.offsetHeight) / 2);
    list.focus({ preventScroll: true });
  };
  const choose = (i) => {
    const it = items[i];
    if (!it || it.option.disabled) return;
    const changed = sel.value !== it.option.value || !it.option.selected;
    it.option.selected = true;
    label();
    close(true);
    if (changed) {
      sel.dispatchEvent(new Event("input", { bubbles: true }));
      sel.dispatchEvent(new Event("change", { bubbles: true }));
    }
  };

  // a press on the button of an open list closes it, also in a browser that takes the focus from the list first
  btn.addEventListener("pointerdown", () => { wasOpen = !list.hidden; });
  btn.addEventListener("click", (ev) => {
    ev.preventDefault();
    const was = wasOpen;
    wasOpen = false;
    if (was || !list.hidden) close(true); else show();
  });
  btn.addEventListener("keydown", (ev) => {
    if (["ArrowDown", "ArrowUp", "Enter", " "].includes(ev.key)) { ev.preventDefault(); show(); }
  });
  list.addEventListener("click", (ev) => {
    ev.preventDefault();
    const el = ev.target.closest(".sel-opt");
    if (el) choose(items.findIndex((it) => it.el === el));
  });
  list.addEventListener("mousemove", (ev) => {
    const el = ev.target.closest(".sel-opt");
    const i = el ? items.findIndex((it) => it.el === el) : -1;
    if (i >= 0 && i !== active) setActive(i, false);
  });
  list.addEventListener("keydown", (ev) => {
    const k = ev.key;
    if (k === "Escape") { ev.preventDefault(); ev.stopPropagation(); close(true); }
    else if (k === "Tab") close(true);
    else if (k === "ArrowDown") { ev.preventDefault(); setActive(step(active, 1)); }
    else if (k === "ArrowUp") { ev.preventDefault(); setActive(step(active, -1)); }
    else if (k === "Home") { ev.preventDefault(); setActive(step(-1, 1)); }
    else if (k === "End") { ev.preventDefault(); setActive(step(items.length, -1)); }
    else if (k === "Enter" || k === " ") { ev.preventDefault(); choose(active); }
    else if (k.length === 1 && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
      const t = Date.now();
      typed = (t - typedAt > 700 ? "" : typed) + k.toLowerCase();
      typedAt = t;
      const from = typed.length === 1 ? active + 1 : active;
      const order = items.map((_, i) => (from + i) % items.length);
      const hit = order.find((i) => !items[i].option.disabled && items[i].el.textContent.trim().toLowerCase().startsWith(typed));
      if (hit != null) setActive(hit);
    }
  });
  list.addEventListener("focusout", (ev) => { if (ev.relatedTarget !== btn && !list.contains(ev.relatedTarget)) close(); });
  sel.addEventListener("change", label);
  relabel.set(sel, label);

  label();
}

function scan(root) {
  if (!root || root.nodeType !== 1) return;
  if (root.tagName === "SELECT") upgrade(root);
  else root.querySelectorAll("select").forEach(upgrade);
}

if (typeof document !== "undefined") {
  const start = () => {
    scan(document.body);
    new MutationObserver((records) => {
      for (const r of records) {
        for (const n of r.addedNodes) scan(n);
        const own = r.target.nodeType === 1 && r.target.closest ? r.target.closest("select") : null;      // a page rewrote a menu's options
        if (own && relabel.has(own)) relabel.get(own)();
      }
      if (open && !open.btn.isConnected) open.close();      // the page drew itself again under an open list
    }).observe(document.body, { childList: true, subtree: true });
    document.addEventListener("pointerdown", (ev) => {
      if (open && !ev.target.closest(".sel.open") && !ev.target.closest(".sel-list")) open.close();
    });
    window.addEventListener("scroll", (ev) => {
      if (!open) return;
      if (ev.target === open.list || (ev.target.nodeType === 1 && open.list.contains(ev.target))) return;      // the list's own scrolling
      open.place();
    }, true);
    window.addEventListener("resize", () => { if (open) open.place(); });
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
}
