/* Hash & deep-link router for Universal Semantic Tunneling.
 * Preserves every existing _drafts/explorer/ hash route, adds clean X-thread aliases
 * (#play, #erasure, #kimi, #visual, #limitations, #difficulty), Play->Inspect (?msg=<row_id>),
 * and friend-shared encoded clues (#m=<base64>).
 */

export const VIEWS = ["start", "ratings", "games", "findings", "studies", "method", "audit"];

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
  if (pathPart === "erasure") return { view: "studies", study: "encoding-robustness" };
  if (pathPart === "kimi") return { view: "studies", study: "cot-free" };
  if (pathPart === "visual") return { view: "studies", study: "svg-reconstructions" };
  if (pathPart === "limitations") return { view: "audit", audit: "00" };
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

  // Findings, Studies, Method, Audit
  if (pathPart === "findings") return { view: "findings" };
  if (pathPart === "studies") return { view: "studies" };
  if (pathPart.startsWith("studies-")) return { view: "studies", study: pathPart.slice(8) };
  if (pathPart === "method") return { view: "method" };
  if (pathPart === "audit") return { view: "audit" };
  if (pathPart.startsWith("audit-")) {
    const rest = pathPart.slice(6);
    const fm = /^(\d{2})-(A\d+-[FC]\d+)$/i.exec(rest);
    if (fm) return { view: "audit", audit: fm[1], finding: fm[2].toUpperCase() };
    return { view: "audit", audit: rest };
  }

  return { view: "start" };
}

export function gameDeepLink(qid, rowId) {
  const base = `#games-${encodeURIComponent(qid)}`;
  return rowId ? `${base}?msg=${encodeURIComponent(rowId)}` : base;
}

/* The sections in reading order. The top bar lists them in this order and every page ends with a
 * link to the one before and the one after, so the site reads as one story from Start to Method. */
export const STORY = [
  { view: "start", href: "#start", label: "Start", title: "The game, and one round to play" },
  { view: "findings", href: "#findings", label: "Findings", title: "What gets through" },
  { view: "studies", href: "#studies", label: "Studies", title: "How narrow the channel can get" },
  { view: "ratings", href: "#ratings", label: "Ratings", title: "Who plays best" },
  { view: "audit", href: "#limitations", label: "Limits", title: "What this cannot show" },
  { view: "games", href: "#games", label: "Games", title: "Every message, guess and grade" },
  { view: "method", href: "#method", label: "Method", title: "How it is measured" },
];

export function pagerHtml(view) {
  const i = STORY.findIndex((s) => s.view === view);
  if (i < 0) return "";
  const prev = i > 0 ? STORY[i - 1] : null;
  const next = i < STORY.length - 1 ? STORY[i + 1] : { href: "#start", label: "Start", title: "Back to the start" };
  const cell = (s, cls, word) => `<a class="${cls}" href="${s.href}"><span>${word}: ${s.label}</span><b>${s.title}</b></a>`;
  return `<nav class="pager" aria-label="Continue reading">
    ${prev ? cell(prev, "pager-prev", "Back") : ""}
    ${cell(next, `pager-next${prev ? "" : " pager-only"}`, "Next")}
  </nav>`;
}
