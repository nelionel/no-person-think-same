// Targets: the benchmark's 45 questions (+ E7) from data/benchmark.json, and helpers for any target
// object with {id, kind, secret, anchors, items?, twin?, note?}.
import { unwrap } from "./b64.js";

export const KINDS = ["word", "statement", "list", "string", "question"];

export function indexById(questions) {
  const m = new Map();
  for (const q of questions) m.set(q.id, q);
  return m;
}

/** Load a wrapped target file (benchmark.json or pool.json) in the browser. */
export async function loadWrapped(url) {
  const res = await fetch(url, { cache: "no-cache" });
  if (!res.ok) throw new Error(`could not load ${url}: HTTP ${res.status}`);
  return unwrap(await res.json());
}

/** A list target's items from its secret, as pst.questions does for family G. */
export function listItems(secret) {
  return secret.split(",").map((s) => s.trim());
}

/**
 * A target typed by a visitor or a friend. The kind decides the decoder's answer-type hint.
 * Custom targets have no prewritten anchors: only the exact matcher works until anchors are written.
 */
export function customTarget(secret, kind) {
  const s = String(secret).trim();
  if (!s) throw new Error("the target is empty");
  if (!KINDS.includes(kind) || kind === "question") throw new Error(`unsupported kind ${kind}`);
  const t = { id: "custom", kind, secret: s, anchors: { "3": [s] }, custom: true };
  if (kind === "list") {
    t.items = listItems(s);
    if (t.items.length < 2 || t.items.some((x) => !x)) throw new Error("a list needs at least two items separated by commas");
  }
  return t;
}
