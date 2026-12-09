// Model lists: defaults from data/models.json (the models the paper used), refreshed at runtime from
// OpenRouter's public model list (GET, no key, cannot spend).
import { baseFor } from "./client.js";

let catalog = null;

export async function loadCatalog(url = "data/models.json") {
  if (catalog) return catalog;
  const res = await fetch(url, { cache: "no-cache" });
  if (!res.ok) throw new Error(`could not load ${url}`);
  catalog = await res.json();
  return catalog;
}

export function setCatalog(c) { catalog = c; }

/** Models for a provider: [{id, name, efforts, usd_per_m_in, usd_per_m_out, in_paper}]. */
export function modelsFor(provider, c = catalog) {
  if (!c) return [];
  return provider === "openrouter" ? c.openrouter : (c.direct[provider] || []);
}

/** A model with listed prices: the paper's models, and for OpenRouter also the live public list. */
export function findModel(provider, id, c = catalog) {
  const hit = modelsFor(provider, c).find((m) => m.id === id);
  if (hit) return hit;
  if (provider === "openrouter" && c && c.openrouter_others) return c.openrouter_others.find((m) => m.id === id) || null;
  return null;
}

export function judgeModel(provider, c = catalog) {
  if (!c) return null;
  if (provider === "openrouter") return c.judge.openrouter;
  if (provider === "anthropic") return c.judge.anthropic;
  return null; // the benchmark's judge is Claude Opus 5.5: reachable via OpenRouter or Anthropic only
}

export function maxTokensFor(effort, c = catalog) {
  return (c && c.max_tokens_by_effort[effort]) || 8000;
}

export function typicalCompletion(stage, effort, c = catalog) {
  const t = c && c.typical_tokens && c.typical_tokens[stage];
  const e = t && (t[effort] || t.high || t.low);
  return e ? e.completion_median : 2000;
}

/**
 * Refresh OpenRouter models and prices from the public list (no key). Keeps the paper's models first,
 * updates their prices and effort levels, and appends the rest of the list for a custom choice.
 */
export async function refreshOpenRouter(fetchImpl = globalThis.fetch.bind(globalThis)) {
  const url = `${baseFor("openrouter")}/api/v1/models`;
  const res = await fetchImpl(url, { credentials: "omit", referrerPolicy: "no-referrer", cache: "no-cache" });
  if (!res.ok) throw new Error(`OpenRouter model list: HTTP ${res.status}`);
  const data = (await res.json()).data || [];
  const byId = new Map(data.map((m) => [m.id, m]));
  const order = ["max", "xhigh", "high", "medium", "low"];
  const paper = new Set(catalog.openrouter.map((m) => m.id));
  for (const m of catalog.openrouter) {
    const live = byId.get(m.id);
    if (!live) { m.listed = false; continue; }
    m.listed = true;
    const pin = Number(live.pricing && live.pricing.prompt), pout = Number(live.pricing && live.pricing.completion);
    if (Number.isFinite(pin) && pin >= 0) m.usd_per_m_in = pin * 1e6;
    if (Number.isFinite(pout) && pout >= 0) m.usd_per_m_out = pout * 1e6;
    const eff = live.reasoning && live.reasoning.supported_efforts;
    if (Array.isArray(eff) && eff.length) m.efforts = order.filter((e) => eff.includes(e));
  }
  const others = [];
  for (const live of data) {
    if (paper.has(live.id)) continue;
    const pin = Number(live.pricing && live.pricing.prompt), pout = Number(live.pricing && live.pricing.completion);
    if (!(pin >= 0 && pout >= 0)) continue; // dynamic routers have negative sentinel prices
    const eff = (live.reasoning && live.reasoning.supported_efforts) || [];
    others.push({ id: live.id, name: live.name || live.id, usd_per_m_in: pin * 1e6, usd_per_m_out: pout * 1e6,
      efforts: order.filter((e) => eff.includes(e)), in_paper: false, listed: true });
  }
  others.sort((a, b) => a.id.localeCompare(b.id));
  catalog.openrouter_others = others;
  catalog.openrouter_refreshed = new Date().toISOString();
  return { paper: catalog.openrouter.length, others: others.length };
}
