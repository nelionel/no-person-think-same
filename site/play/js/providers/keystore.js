// The visitor's key: in memory only, unless they opt in to "remember on this device" (localStorage),
// which the page shows with a visible Forget button. Nothing here ever logs or exports a key.
const PREFIX = "ust-play-key:";
const memory = new Map();

function storage(store) {
  try { return store || globalThis.localStorage || null; } catch { return null; }
}

export function getKey(provider, store) {
  if (memory.has(provider)) return memory.get(provider);
  const s = storage(store);
  try {
    const v = s && s.getItem(PREFIX + provider);
    if (v) { memory.set(provider, v); return v; }
  } catch { /* storage blocked */ }
  return null;
}

export function setKey(provider, key, { remember = false } = {}, store) {
  const k = String(key || "").trim();
  if (!k) throw new Error("empty key");
  if (/\s/.test(k)) throw new Error("the key contains spaces or line breaks");
  memory.set(provider, k);
  const s = storage(store);
  try {
    if (s) { if (remember) s.setItem(PREFIX + provider, k); else s.removeItem(PREFIX + provider); }
  } catch { if (remember) throw new Error("this browser blocks local storage, so the key stays in memory only"); }
}

export function isRemembered(provider, store) {
  const s = storage(store);
  try { return Boolean(s && s.getItem(PREFIX + provider)); } catch { return false; }
}

/** Forget a provider's key everywhere (memory and this device). */
export function forgetKey(provider, store) {
  memory.delete(provider);
  const s = storage(store);
  try { if (s) s.removeItem(PREFIX + provider); } catch { /* nothing stored */ }
}

export function forgetAll(store) {
  for (const p of ["openrouter", "anthropic", "openai", "google"]) forgetKey(p, store);
}

/** "sk-or-v1-ab...yz": enough to recognise a key on screen, never enough to use it. */
export function maskKey(key) {
  if (!key) return "";
  return key.length <= 10 ? "\u2022".repeat(key.length) : `${key.slice(0, 6)}\u2026${key.slice(-2)}`;
}
