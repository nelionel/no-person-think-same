/* Hash & deep-link router for Universal Semantic Tunneling.
 * Short aliases (#play, #erasure, #kimi, #visual, #difficulty), Play->Inspect (?msg=<row_id>),
 * and friend-shared encoded clues (#m=<base64>). Links made for older versions of the site still open:
 * #studies and #studies-<part> open the same part of Findings; #limitations and #audit-..., whose
 * section was removed on 10 December 2026, open Start.
 */

export const VIEWS = ["start", "findings", "ratings", "games", "method"];

export function slug(id) {
  return String(id || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

export function parseRoute(rawHash) {
  const clean = String(rawHash || "").replace(/^#/, "");
  if (!clean) return { view: "start" };

  // Friend-shared clue (#m=...)
  if (clean.startsWith("m=")) {
    return { view: "start", anchor: "play", sharePayload: decodeURIComponent(clean.slice(2)) };
  }

  const qIdx = clean.indexOf("?");
  const pathPart = qIdx >= 0 ? clean.slice(0, qIdx) : clean;
  const query = new URLSearchParams(qIdx >= 0 ? clean.slice(qIdx + 1) : "");
  const msg = query.get("msg") || null;

  // Short X-thread & convenience aliases
  if (pathPart === "start") return { view: "start" };
  if (pathPart === "play") return { view: "start", anchor: "play" };
  if (pathPart === "erasure") return { view: "findings", part: "encoding-robustness" };
  if (pathPart === "kimi") return { view: "findings", part: "cot-free" };
  if (pathPart === "visual") return { view: "findings", part: "svg-reconstructions" };
  if (pathPart === "difficulty") return { view: "games", sub: "difficulty" };

  // Ratings & Correlates map
  if (pathPart === "ratings") return { view: "ratings", sub: "rank" };
  if (pathPart.startsWith("ratings-")) return { view: "ratings", sub: "rank", model: pathPart.slice(8) };
  if (pathPart === "map") return { view: "ratings", sub: "map" };
  if (pathPart.startsWith("map-")) return { view: "ratings", sub: "map", model: pathPart.slice(4) };

  // Games (By secret, By model, Short messages / lists)
  if (pathPart === "games") return { view: "games", sub: "secret", msg };
  if (pathPart.startsWith("games-")) return { view: "games", sub: "secret", qid: pathPart.slice(6), msg };
  if (pathPart === "models") return { view: "games", sub: "model" };
  if (pathPart.startsWith("model-")) return { view: "games", sub: "model", model: pathPart.slice(6) };
  if (pathPart === "lists") return { view: "games", sub: "lists" };
  if (pathPart.startsWith("list-")) {
    const m = /^list-([a-z0-9-]+)-([A-Z]\d+)(?:-m(\d+))?$/.exec(pathPart);
    if (m) {
      return { view: "games", sub: "lists", vocab: m[1], qid: m[2], msgIdx: m[3] != null ? Number(m[3]) : null };
    }
    return { view: "games", sub: "lists" };
  }

  // Findings and its parts (#studies... is the old name of the parts), Method
  if (pathPart === "findings" || pathPart === "studies") return { view: "findings" };
  if (pathPart.startsWith("findings-")) return { view: "findings", part: pathPart.slice(9) };
  if (pathPart.startsWith("studies-")) return { view: "findings", part: pathPart.slice(8) };
  if (pathPart === "method") return { view: "method" };

  return { view: "start" };
}

export function gameDeepLink(qid, rowId) {
  const base = `#games-${encodeURIComponent(qid)}`;
  return rowId ? `${base}?msg=${encodeURIComponent(rowId)}` : base;
}

/* The sections in reading order. The rail lists them in this order and every page ends with a
 * link to the one before and the one after, so the site reads as one story from Start to Method. */
export const STORY = [
  { view: "start", href: "#start", label: "Start", title: "The game, and one round to play" },
  { view: "findings", href: "#findings", label: "Findings", title: "What gets through, and how narrow the channel can get" },
  { view: "ratings", href: "#ratings", label: "Ratings", title: "Who plays best" },
  { view: "games", href: "#games", label: "Games", title: "Every message, guess and grade" },
  { view: "method", href: "#method", label: "Method", title: "How it is measured" },
];

/* parts: a section that has parts of its own ({ steps: [{ href, label, title }], at }) steps through them
 * before it leaves for the section before or after it. */
export function pagerHtml(view, parts = null) {
  const i = STORY.findIndex((s) => s.view === view);
  if (i < 0) return "";
  let prev = i > 0 ? STORY[i - 1] : null;
  let next = i < STORY.length - 1 ? STORY[i + 1] : { href: "#start", label: "Start", title: "Back to the start" };
  if (parts && Array.isArray(parts.steps) && parts.at >= 0) {
    if (parts.at > 0) prev = parts.steps[parts.at - 1];
    if (parts.at < parts.steps.length - 1) next = parts.steps[parts.at + 1];
  }
  const cell = (s, cls, word) => `<a class="${cls}" href="${s.href}"><span>${word}: ${s.label}</span><b>${s.title}</b></a>`;
  return `<nav class="pager" aria-label="Continue reading">
    ${prev ? cell(prev, "pager-prev", "Back") : ""}
    ${cell(next, `pager-next${prev ? "" : " pager-only"}`, "Next")}
  </nav>`;
}
