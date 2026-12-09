/* Data store, canonical schema adapters, Play ELO matching, Codex prompt slot-diffs,
 * explicit CoT provenance badges, and KaTeX math rendering.
 * Reads site/data/core.json + site/data/recorded/*.json + inspect/data/*.json.gz.
 */

export const ENABLE_EXTERNAL_CORRELATES = true;

export const EFFORT_ORDER = ["low", "medium", "high", "xhigh", "max"];
export const LAB_ORDER = ["openai", "anthropic", "google", "x-ai", "moonshotai"];
export const LAB_NAMES = {
  openai: "OpenAI",
  anthropic: "Anthropic",
  google: "Google",
  "x-ai": "xAI",
  moonshotai: "Moonshot AI",
};
export const LIST_NAMES = {
  "person-do-thing": "Person-Do-Thing (33 words)",
  "thing-do-thing": "Thing-Do-Thing (20 words)",
  "bear-eat-fish": "Bear-Eat-Fish v0 (keyed)",
  "bear-eat-fish-v1": "Bear-Eat-Fish (20 bear words)",
  "gen-z-v2": "Gen-Z slang (33 entries)",
  "brain-fuck-v1": "Five Words (5 words)",
};
export const FAMILY_NAMES = {
  A: "Named ideas",
  B: "Abstract words",
  C: "Near-twin words",
  D: "False statements",
  E: "Sayings & maxims",
  F: "Nested statements",
  G: "Lists of unrelated things",
  H: "Exact strings",
};

export const esc = (v) =>
  String(v == null ? "" : v)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");

export const fmt = (v, d = 1) => (v == null || Number.isNaN(Number(v)) ? "–" : Number(v).toFixed(d));
export const intFmt = (v) => (v == null ? "–" : Number(v).toLocaleString("en-US"));
export const pct = (v) => (v == null || Number.isNaN(Number(v)) ? "–" : `${Math.round(Number(v) * 100)}%`);

/* A file is a mail, coloured by the file it is. The drawing is the launch kit's own (kit/assets/js/chat.js). */
export function mailIcon(kind) {
  const chat = typeof window !== "undefined" && window.UST && window.UST.chat;
  if (chat && typeof chat.envelope === "function") return chat.envelope(kind, ' aria-hidden="true"');
  return `<span class="mail ${kind}" aria-hidden="true"><svg viewBox="0 0 11 7" shape-rendering="crispEdges"><path fill="var(--mi)" d="M0 0h11v7H0z"/><path fill="var(--mp)" d="M1 1h9v5H1z"/><path fill="var(--mi)" d="M1 1h1v1H1zm8 0h1v1H9zM2 2h1v1H2zm6 0h1v1H8zM3 3h1v1H3zm4 0h1v1H7zM4 4h3v1H4z"/></svg></span>`;
}

export function gradeClass(g) {
  if (g == null) return "na";
  const n = Number(g);
  if (n >= 2.75) return "full";
  if (n > 0) return "part";
  return "none";
}

export function refusalBand(refused, asked) {
  if (!asked || !refused) return 0;
  const r = refused / asked;
  if (r < 0.15) return 1;
  if (r < 0.5) return 2;
  return 3;
}

export function secretDiffMap(core) {
  return (core && core.ratings && core.ratings.secret_difficulties) || (core && core.secret_difficulties) || {};
}

export function vocabHandicapMap(core) {
  return (core && core.ratings && core.ratings.vocab_handicaps) || (core && core.vocab_handicaps) || {};
}

export function prettyModelName(mid, core) {
  if (!mid) return "model";
  const s = String(mid);
  const models = (core && core.ratings && core.ratings.models) || [];
  const hit = models.find((m) => m.id === s || m.id.endsWith(`/${s}`));
  if (hit) return hit.name;
  const parts = s.split("/").pop().split("-");
  if (parts[0] === "gpt" && parts.length > 1) {
    return `GPT-${parts[1]}${parts.slice(2).map((x) => ` ${x[0].toUpperCase()}${x.slice(1)}`).join("")}`;
  }
  if (parts[0] === "kimi") {
    return `Kimi ${parts.slice(1).map((x) => (/^k\d/i.test(x) ? x.toUpperCase() : x[0].toUpperCase() + x.slice(1))).join(" ")}`;
  }
  return parts.map((x) => (/^\d/.test(x) ? x : x[0].toUpperCase() + x.slice(1))).join(" ");
}

/* ---------- Native .json.gz / JSON fetch store */
async function gunzipJson(res) {
  const buf = await res.arrayBuffer();
  const bytes = new Uint8Array(buf);
  if (bytes.length >= 2 && bytes[0] === 0x1f && bytes[1] === 0x8b) {
    if (typeof DecompressionStream !== "function") {
      throw new Error("Browser lacks DecompressionStream for .json.gz");
    }
    const ds = new DecompressionStream("gzip");
    const stream = new Blob([bytes]).stream().pipeThrough(ds);
    return JSON.parse(await new Response(stream).text());
  }
  return JSON.parse(new TextDecoder("utf-8").decode(bytes));
}

export function createStore({ dataPath = "data", inspectPath = "inspect/data" } = {}) {
  const cache = new Map();
  let buildId = null;

  function fetchJson(url, { checkBuild = false } = {}) {
    if (cache.has(url)) return cache.get(url);
    const p = fetch(url).then(async (res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status} for ${url}`);
      const data = url.endsWith(".gz") ? await gunzipJson(res) : await res.json();
      if (checkBuild && buildId && data && data.build_id && data.build_id !== buildId) {
        throw new Error(`Shard build mismatch (${data.build_id} != ${buildId})`);
      }
      return data;
    });
    cache.set(url, p);
    return p;
  }

  return {
    setBuildId(id) { buildId = id || null; },
    getCore: () => fetchJson(`${dataPath}/core.json`),
    getExternal: () => fetchJson(`${dataPath}/external_correlates.json`).catch(() => null),
    getStormSvgs: () => fetchJson(`${dataPath}/storm_svgs.json.gz`).catch(() => null),
    getLimitNumbers: () => fetchJson(`${dataPath}/limit_numbers.json`).catch(() => ({})),
    getRecorded: (vocab) => fetchJson(`${dataPath}/recorded/${vocab}.json`),
    getIndex: () => fetchJson(`${inspectPath}/index.json.gz`, { checkBuild: true }),
    getGame: (qid) => fetchJson(`${inspectPath}/games/${qid}.json.gz`, { checkBuild: true }),
    getTrace: (qid, part) => fetchJson(`${inspectPath}/traces/${qid}.${part}.json.gz`, { checkBuild: true }),
    getStudy: (name) => fetchJson(`${inspectPath}/studies/${name}.json.gz`, { checkBuild: true }),
    getAudit: () => fetchJson(`${inspectPath}/audit.json.gz`, { checkBuild: true }),
  };
}

/* ---------- Clue Decoding Difficulty ELO & Matching Decoding Model
 * Prefers precomputed core.ratings.play_difficulty[clue.id] (ROBUST 62,012-reading fit),
 * then clue.decode_elo, then D_decode = 200 + q_k + v_l - W(i,a).
 */
export function clueDecodeElo(clue, core) {
  const pd = core && core.ratings && core.ratings.play_difficulty;
  if (clue && clue.id && pd && Number.isFinite(Number(pd[clue.id]))) {
    return Number(pd[clue.id]);
  }
  if (clue && Number.isFinite(Number(clue.decode_elo))) return Number(clue.decode_elo);
  const qMap = secretDiffMap(core);
  const vMap = vocabHandicapMap(core);
  const models = (core && core.ratings && core.ratings.models) || [];
  const qid = clue && (clue.qid || clue.question_id);
  const vocab = clue && clue.vocabulary;
  const qk = Number.isFinite(Number(qMap[qid])) ? Number(qMap[qid]) : 0;
  const vl = Number.isFinite(Number(vMap[vocab])) ? Number(vMap[vocab]) : 0;

  let w = 100;
  const wId = clue && clue.writer && (clue.writer.model || clue.writer);
  const wEff = clue && clue.writer && clue.writer.effort;
  const m = models.find((x) => x.id === wId);
  if (m) {
    const curve = m.curves && m.curves.writer && wEff && m.curves.writer[wEff];
    if (curve && Number.isFinite(Number(curve[0]))) w = Number(curve[0]);
    else if (m.lh && m.lh.writer && Number.isFinite(Number(m.lh.writer[0]))) w = Number(m.lh.writer[0]);
    else if (m.top && m.top.writer && Number.isFinite(Number(m.top.writer[0]))) w = Number(m.top.writer[0]);
  }
  return Math.round((200 + qk + vl - w) * 10) / 10;
}

export function matchingDecodingModel(targetElo, core) {
  const ladder = core && core.ratings && core.ratings.reader_ladder;
  if (Array.isArray(ladder) && ladder.length) {
    let best = null;
    for (const r of ladder) {
      if (!Number.isFinite(Number(r.elo))) continue;
      const dist = Math.abs(Number(r.elo) - targetElo);
      if (!best || dist < best.dist) {
        best = { id: r.model, name: r.name, lab: r.lab, effort: r.effort, elo: Number(r.elo), dist };
      }
    }
    if (best) return best;
  }
  const models = (core && core.ratings && core.ratings.models) || [];
  let best = null;
  for (const m of models) {
    const rc = m.curves && m.curves.reader;
    if (rc) {
      for (const eff of EFFORT_ORDER) {
        const pt = rc[eff];
        if (!pt || pt[0] == null) continue;
        const dist = Math.abs(pt[0] - targetElo);
        if (!best || dist < best.dist) best = { id: m.id, name: m.name, lab: m.lab, effort: eff, elo: pt[0], dist };
      }
    } else if (m.lh && m.lh.reader && m.lh.reader[0] != null) {
      const dist = Math.abs(m.lh.reader[0] - targetElo);
      if (!best || dist < best.dist) best = { id: m.id, name: m.name, lab: m.lab, effort: "low+high", elo: m.lh.reader[0], dist };
    }
  }
  return best;
}

export function estimateHumanDecodeElo(history) {
  if (!history || !history.length) return null;
  const ln10 = Math.log(10);
  const f = (R) => {
    let g = -(R - 100) / 1600;
    for (const h of history) {
      const y = Math.max(0, Math.min(1, Number(h.grade) / 3));
      const p = 1 / (1 + Math.pow(10, -(R - h.decodeElo) / 40));
      g += (y - p) * (ln10 / 40);
    }
    return g;
  };
  let lo = 20, hi = 180;
  for (let i = 0; i < 36; i++) {
    const mid = (lo + hi) / 2;
    if (f(mid) > 0) lo = mid; else hi = mid;
  }
  return Math.round(((lo + hi) / 2) * 10) / 10;
}

/* ---------- Codex Prompt Slot-Diff Renderer */
const SLOT_CLASS = {
  game_name: "ins-g", word_count: "ins-g", word_list: "ins-g", key_table: "ins-g",
  kind_hint: "ins-k", kind_label: "ins-k", secret_kind: "ins-k", rubric_hint: "ins-k",
  phrase: "ins-t", secret: "ins-t", target: "ins-t", anchors: "ins-t",
  clue: "ins-t", message: "ins-t", guess: "ins-t",
};

export function renderPromptDiff(segments, dynamicText = null) {
  if (typeof segments === "string") {
    return `<pre class="prompt-pre whole">${esc(segments)}</pre>`;
  }
  if (!Array.isArray(segments)) return `<p>Prompt not recorded.</p>`;
  const html = segments.map((part) => {
    if (typeof part === "string") return esc(part);
    if (Array.isArray(part) && part.length >= 2) {
      const [slot, val] = part;
      const cls = SLOT_CLASS[slot] || "ins-t";
      const shown = (val == null || val === "") && dynamicText != null ? dynamicText : val;
      return `<span class="${cls}" title="${esc(slot)}">${esc(shown)}</span>`;
    }
    return esc(String(part));
  }).join("");
  return `<div class="stack">
    <p>The coloured words were inserted into the fixed template: <span class="ins-g">the game and its word list</span>, <span class="ins-k">the kind of answer</span>, <span class="ins-t">the secret, message or guess</span>.</p>
    <pre class="prompt-pre whole">${html}</pre>
  </div>`;
}

export function renderToldRows(prompts, toldEntry) {
  if (!prompts || !toldEntry) return "";
  const roles = [
    ["enc", "Writer prompt template"],
    ["dec", "Reader prompt template"],
    ["eva", "Judge prompt template"],
  ];
  return roles.map(([k, label]) => {
    const idx = toldEntry[k];
    const seg = idx != null && prompts[k] ? prompts[k][idx] : null;
    if (!seg) return "";
    return `<details class="more"><summary>${esc(label)}</summary><div class="body">${renderPromptDiff(seg)}</div></details>`;
  }).filter(Boolean).join("");
}

/* ---------- Reasoning text: raw or a summary
 * Only Kimi returns its raw chain of thought. Every other model's reasoning text is a summary written by the
 * provider, so it is labelled as a summary and drawn differently, whatever the stored kind says. */
export function isRawCotModel(modelId) {
  return /kimi|moonshot/i.test(String(modelId || ""));
}

/* "raw" | "summary" | "encrypted" | "none" for a stored cot kind and the model that produced it. */
export function cotKind(kind, modelId) {
  const k = String(kind || "none").toLowerCase();
  if (k === "text" || k === "raw") return isRawCotModel(modelId) ? "raw" : "summary";
  if (k === "summary") return "summary";
  if (k === "encrypted" || k === "redacted") return "encrypted";
  return "none";
}

export function cotName(kind, modelId) {
  const k = cotKind(kind, modelId);
  return k === "raw" ? "Raw CoT" : k === "summary" ? "CoT summary" : k === "encrypted" ? "Encrypted CoT" : "No CoT";
}

export function renderCotBadge(kind, tokens, twoCalls = false, modelId = "") {
  const k = cotKind(kind, modelId);
  let label = cotName(kind, modelId);
  if (k === "none" && tokens > 0) label = "Unreturned CoT";
  const tok = tokens != null && tokens > 0 ? `, ${intFmt(tokens)} reasoning tokens` : "";
  const retry = twoCalls ? ", 2 calls (retry)" : "";
  return `<span class="cot-badge ${k}">${esc(label)}</span>${esc(tok)}${esc(retry)}`;
}

export function renderCleanText(text) {
  return esc(String(text || "")).replace(/___/g, '<span class="blank">___</span>');
}

export function renderStruckRaw(raw, struckBits) {
  const s = String(raw || "");
  if (!struckBits) return esc(s);
  // one bit for each word ([A-Za-z]+) of the text as written; the text is split before it is escaped, so that
  // "&quot;" and the like are never counted as words
  let i = 0;
  return s.split(/([A-Za-z]+)/).map((part, k) => {
    if (k % 2 === 0) return esc(part);
    return struckBits[i++] === "1" ? `<del class="sw">${part}</del>` : part;
  }).join("");
}

/* ---------- Files, as the video shows them (kit/assets/css/chat.css: .box.file, .file-bar, .file-body)
 * A file is the kit's file box: a title bar with the file's mail, its name in mono and a note on the right, then
 * the text. The mail's colour says which file it is: secret.txt purple, vocab.txt brown, message.txt and
 * explanation.txt beige, guess.txt green (kit/assets/js/chat.js). */
const FILE_KIND = { "secret.txt": "secret", "vocab.txt": "vocab", "guess.txt": "guess", "message.txt": "message", "explanation.txt": "explanation" };

/* name: one of the five file names. bodyHtml: the file's text, already HTML. note: HTML for the right of the bar
 * (the page's own words: a length, whose file it is). after: HTML set after the body (the judge's stamp). */
export function fileBoxHtml(name, bodyHtml, { note = "", cls = "", after = "", attrs = "" } = {}) {
  const kind = FILE_KIND[name] || "message";
  return `<div class="box file rd-file f-${kind}${cls ? ` ${cls}` : ""}"${attrs ? ` ${attrs}` : ""}><div class="file-bar">${mailIcon(kind)}<b>${esc(name)}</b>${note ? `<span class="len">${note}</span>` : ""}</div><div class="file-body">${bodyHtml}</div>${after}</div>`;
}

export const wordCount = (text) => (String(text || "").match(/\S+/g) || []).length;
const wordsText = (n) => `${intFmt(n)} ${Number(n) === 1 ? "word" : "words"}`;

/* A long text is folded the way the video folds a long message: its beginning, then the note "[566 more words]".
 * Here the note is a button that unfolds the rest in place, so no text sits in a box that scrolls.
 * render(piece, before) turns a piece of the text into HTML; `before` is the text that precedes the piece. */
export function foldTextHtml(text, { limit = 80, render = (piece) => esc(piece) } = {}) {
  const s = String(text || "");
  const marks = [...s.matchAll(/\S+/g)];
  if (marks.length <= Math.ceil(limit * 1.3)) return render(s, "");
  const cut = marks[limit - 1].index + marks[limit - 1][0].length;
  const more = `[${intFmt(marks.length - limit)} more words]`;
  return `${render(s.slice(0, cut), "")}<span class="fold-rest" hidden>${render(s.slice(cut), s.slice(0, cut))}</span> <button type="button" class="fold-more" data-unfold data-more="${esc(more)}" aria-expanded="false">${esc(more)}</button>`;
}

/* One listener for every folded text on the site, whichever page drew it. */
if (typeof document !== "undefined" && document.documentElement && !document.documentElement.dataset.ustFold) {
  document.documentElement.dataset.ustFold = "1";
  document.addEventListener("click", (ev) => {
    const btn = ev.target && ev.target.closest ? ev.target.closest("[data-unfold]") : null;
    const rest = btn && btn.previousElementSibling;
    if (!rest || !rest.classList.contains("fold-rest")) return;
    rest.hidden = !rest.hidden;
    btn.setAttribute("aria-expanded", String(!rest.hidden));
    btn.textContent = rest.hidden ? btn.dataset.more : "[show less]";
  });
}

/* ---------- KaTeX Math Renderer (graceful fallback + deferred hydration) */
export function renderMath(tex, displayMode = false, fallback = "") {
  if (typeof window !== "undefined" && window.katex && typeof window.katex.renderToString === "function") {
    try {
      return window.katex.renderToString(tex, { displayMode, throwOnError: false, strict: "ignore" });
    } catch { /* fallback below */ }
  }
  const tag = displayMode ? "div" : "span";
  return `<${tag} class="math-pending" data-tex="${esc(tex)}" data-display="${displayMode ? "1" : "0"}"><code>${esc(fallback || tex)}</code></${tag}>`;
}

export function hydratePendingMath(root = document) {
  if (typeof window === "undefined" || !window.katex || typeof window.katex.renderToString !== "function") return false;
  root.querySelectorAll(".math-pending[data-tex]").forEach((el) => {
    const tex = el.getAttribute("data-tex");
    const displayMode = el.getAttribute("data-display") === "1";
    try {
      el.innerHTML = window.katex.renderToString(tex, { displayMode, throwOnError: false, strict: "ignore" });
      el.classList.remove("math-pending");
    } catch { /* keep fallback */ }
  });
  return true;
}

/* ---------- Canonical games/<QID>.json.gz normalizer */
export function normalizeGameShard(G) {
  if (!G) return null;
  const q = G.question || {
    id: G.id,
    family: G.family,
    kind: G.kind,
    target: G.secret,
    aliases: G.aliases || [],
    anchors: G.anchors || {},
    period: G.period || "benchmark",
    in_rating: G.in_rating !== false,
    difficulty: G.difficulty ?? null,
  };
  const msgs = (G.msgs || []).map((m, idx) => ({
    _idx: idx,
    mid: m.mid || String(m.i ?? idx),
    row_id: m.row_id || m.recorded_id || m.mid || null,
    recorded_id: m.recorded_id || null,
    period: m.period || m.per || "nov",
    in_rating: m.in_rating !== false,
    run: m.source_run || m.run || "",
    arm: m.arm || null,
    list: m.vocabulary || m.list || "person-do-thing",
    w: m.writer || m.w || "",
    e: m.effort || m.e || "",
    clean: m.clue_delivered != null ? m.clue_delivered : (m.clean || ""),
    raw: m.clue_raw != null ? m.clue_raw : (m.raw || ""),
    words: m.clue_words ?? m.words ?? 0,
    nstruck: m.clue_struck ?? m.nstruck ?? 0,
    struck: m.struck || null,
    decode_elo: m.decode_elo ?? null,
    host: m.host || null,
    cost_usd: m.cost_usd ?? null,
    rk: m.cot_kind || m.rk || "none",
    rt: m.cot_tokens ?? m.rt ?? 0,
    two: Boolean(m.two_calls ?? m.two),
    tp: m.trace_part ?? m.tp ?? null,
    outcome: m.outcome || "ok",
    pw: m.pw ?? null,
  }));
  const midToIdx = new Map(msgs.map((m) => [m.mid, m._idx]));
  const reads = (G.reads || []).map((r, idx) => {
    const mIdx = r.mid != null && midToIdx.has(r.mid) ? midToIdx.get(r.mid) : r.m;
    return {
      _idx: idx,
      gid: r.gid || String(r.i ?? idx),
      m: mIdx,
      mid: r.mid || null,
      period: r.period || r.per || "nov",
      in_rating: r.in_rating !== false,
      run: r.source_run || r.run || "",
      list: r.vocabulary || r.list || "",
      relation: r.relation || "",
      r: r.reader || r.r || "",
      e: r.reader_effort || r.e || "",
      out: r.outcome || r.out || "played",
      score: r.score,
      meth: r.grading || r.meth || "",
      guess: r.guess || "",
      expl: r.explanation || r.expl || "",
      why: r.judge_reason || r.why || "",
      rk: r.cot_kind || r.rk || "none",
      rt: r.cot_tokens ?? r.rt ?? 0,
      two: Boolean(r.two_calls ?? r.two),
      tp: r.trace_part ?? r.tp ?? null,
      host: r.host || null,
      counted: r.counted !== false,
      pr: r.pr ?? null,
      pj: r.pj ?? null,
    };
  });
  return {
    id: q.id,
    family: FAMILY_NAMES[q.family] || q.family || "",
    familyCode: q.family || "",
    kind: q.kind || "word",
    secret: q.target || "",
    aliases: q.aliases || [],
    anchors: q.anchors || {},
    period: q.period || "benchmark",
    in_rating: q.in_rating !== false,
    difficulty: q.difficulty,
    told: G.told || {},
    prompts: G.prompts || {},
    msgs,
    reads,
  };
}

/* ---------- Shared page furniture: the head that opens every section page.
 * One title and at most one sentence. The section's name is already marked in the rail, so it is not repeated here. */
export function pageHead(kicker, title, ledeHtml = "") {
  return `<header class="page-head">
    <h1>${esc(title)}</h1>
    ${ledeHtml ? `<p class="lede">${ledeHtml}</p>` : ""}
  </header>`;
}

/* ---------- Charts. Drawn at the size they are shown, so their text never shrinks below reading size. */
export function isNarrow() {
  return typeof window !== "undefined" && window.innerWidth < 700;
}

/* Below this window width a list rail or a model card no longer stands beside the content (ust.css). */
export const SPLIT_MIN = 1241;

/* The width of the column a page is laid out in, in CSS pixels. */
export function contentW() {
  if (typeof window === "undefined") return 1000;
  const el = document.getElementById("view");
  if (!el) return Math.min(1080, window.innerWidth - 40);
  const cs = window.getComputedStyle(el);
  const w = el.clientWidth - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0);
  return Math.max(260, Math.min(1080, w));
}

/* The width to draw a chart at, so that one unit of its viewBox is one pixel on screen.
 * maxW: the widest it should get. inSplit: what a list rail or a model card beside it takes on wide windows. */
export function chartW(maxW = 760, inSplit = 0) {
  if (typeof window === "undefined") return maxW;
  const avail = contentW() - (window.innerWidth >= SPLIT_MIN ? inSplit : 0);
  return Math.round(Math.max(260, Math.min(maxW, avail)));
}

export const SERIES_COLORS = ["var(--accent)", "var(--lab-anthropic)", "var(--lab-openai)", "var(--struck)"];

/* Bars with their label on the left and their number on the right.
 * rows: [{ label, sub, labelHtml, rate (0..1), num, title }] */
export function barRowsHtml(rows, cls = "") {
  return `<div class="bars">${rows.map((r) => `<div class="bar-row${cls ? ` ${cls}` : ""}">
    <span class="lab">${r.labelHtml || `<b>${esc(r.label)}</b>${r.sub ? `<span class="said">${esc(r.sub)}</span>` : ""}`}</span>
    <span class="track"${r.title ? ` title="${esc(r.title)}"` : ""}><i style="width:${(Math.max(0, Math.min(1, r.rate)) * 100).toFixed(1)}%"></i></span>
    <span class="num">${esc(r.num)}</span>
  </div>`).join("")}</div>`;
}

/* Rows of marks on one shared scale: a row per thing, a mark per value, an axis under the rows.
 * rows: [{ labelHtml, marks: [{ v, cls, title, color, attrs }], span: [lo, hi] | null, numHtml }]
 * opts: { min, max, ticks: [numbers], tickFmt, cls ("no-num" | "mid-num" | "text-lab"), tag: "i" | "button" } */
export function markRowsHtml(rows, { min = 0, max = 1, ticks = null, tickFmt = (v) => String(v), cls = "no-num" } = {}) {
  const pos = (v) => (Math.max(min, Math.min(max, Number(v))) - min) / ((max - min) || 1) * 100;
  const hasNum = cls !== "no-num" && cls !== "text-lab";
  const body = rows.map((r) => {
    const span = r.span && r.span[0] != null && r.span[1] != null
      ? `<i class="span" style="left:${pos(Math.min(r.span[0], r.span[1])).toFixed(1)}%;width:${Math.abs(pos(r.span[1]) - pos(r.span[0])).toFixed(1)}%"></i>` : "";
    const marks = (r.marks || []).filter((m) => m && m.v != null && Number.isFinite(Number(m.v))).map((m) => {
      const style = `left:${pos(m.v).toFixed(1)}%${m.color ? `;background:${m.color}` : ""}`;
      if (m.attrs) return `<button type="button" class="pt ${m.cls || ""}" style="${style}" title="${esc(m.title || "")}" aria-label="${esc(m.title || "")}" ${m.attrs}></button>`;
      return `<i class="pt ${m.cls || ""}" style="${style}" title="${esc(m.title || "")}"></i>`;
    }).join("");
    return `<div class="bar-row ${cls}">
      <span class="lab">${r.labelHtml || ""}</span>
      <span class="track">${span}${marks}</span>
      ${hasNum ? `<span class="num">${r.numHtml || ""}</span>` : ""}
    </div>`;
  }).join("");
  // every tick stands at its own value on the axis
  const axis = ticks ? `<div class="axis-row ${cls}" aria-hidden="true"><span class="ticks">${ticks.map((t) => `<span style="left:${pos(t).toFixed(1)}%">${esc(tickFmt(t))}</span>`).join("")}</span></div>` : "";
  return `<div class="bars">${body}</div>${axis}`;
}

/* The squares of the judge's stamp for a grade from 0 to 3, with the grade written beside them. */
export function pipsHtml(score, withNumber = true) {
  if (score == null || !Number.isFinite(Number(score))) return `<span class="pips"><b>–</b></span>`;
  const n = Number(score);
  const text = Number.isInteger(n) ? String(n) : n.toFixed(1);
  return `<span class="pips" title="${text} / 3">${[1, 2, 3].map((k) => `<i class="${n >= k ? "on" : n >= k - 0.5 ? "half" : ""}"></i>`).join("")}${withNumber ? `<b>${text}</b>` : ""}</span>`;
}

/* A character of the video (kit/assets/js/avatars.js), at rest. With a name, the kit writes the name under it. */
function castHtml(who, unit, name = "") {
  if (!who || typeof customElements === "undefined" || !customElements.get("ust-avatar")) return "";
  return `<ust-avatar who="${esc(who)}" pose="idle" unit="${unit}"${name ? ` name="${esc(name)}"` : ' aria-hidden="true"'}></ust-avatar>`;
}

/* A model's character, small, for a row of a list. With a name it is a speaker of a scene: the name stands under it. */
export function avatarFor(modelId, unit = 3, name = "") {
  const lab = String(modelId || "").split("/")[0];
  const A = typeof window !== "undefined" && window.UST && window.UST.avatar;
  return castHtml(A && A.forLab && A.forLab[lab], unit, name);
}

/* ---------- The judge's stamp, as in the video: three squares, the score, and the word of the judge's scale.
 * A half point takes the word of the whole point below it (kit/assets/js/scenes.js: 2.5 is a strong match). */
const MATCH_WORDS = ["no match", "weak match", "strong match", "perfect match"];
const asGrade = (v) => (v == null || !Number.isFinite(Number(v)) ? null : Number(v));
const gradeText = (n) => (Number.isInteger(n) ? String(n) : n.toFixed(1));

export function matchWord(score) {
  const n = asGrade(score);
  return n == null ? "" : MATCH_WORDS[Math.max(0, Math.min(3, Math.floor(n)))];
}

export function stampHtml(score) {
  const n = asGrade(score);
  if (n == null) return "";
  return `<span class="rd-stamp" title="${gradeText(n)} of 3">${[1, 2, 3].map((k) => `<i class="${n >= k ? "on" : n >= k - 0.5 ? "half" : ""}"></i>`).join("")}<b>${gradeText(n)}/3</b><em>${matchWord(n)}</em></span>`;
}

/* Why a reading has no guess, in the page's own words. An outcome not listed here is shown as it was recorded. */
const OUTCOME_WORDS = {
  decoder_refused: "The reader refused to guess",
  decoder_out_of_tokens: "The reader ran out of tokens before it gave a guess",
  decoder_unreadable: "The reader's answer could not be read",
  encoder_refused: "The writer refused, so there was no message to read",
  encoder_out_of_tokens: "The writer ran out of tokens, so there was no message to read",
  encoder_empty: "The writer returned an empty message",
};
export function outcomeText(outcome) {
  const o = String(outcome || "");
  if (OUTCOME_WORDS[o]) return `${OUTCOME_WORDS[o]}.`;
  return o && o !== "played" ? `No guess was recorded. Recorded outcome: ${o}.` : "No guess was recorded.";
}

/* ---------- One reading as a turn of the video's game scene, built from the kit's parts (kit/assets/css/chat.css:
 * .turn, .speaker, .box, .box.file, .say): the reader with its name and effort, guess.txt (green) with the judge's
 * stamp hanging from it, explanation.txt (beige), then the judge with what it said about the guess.
 * explanation.txt stands beside the guess as its closed envelope, as the reader hands it out in the video. The
 * envelope is a button (the owner, 8 December: "allow to click on the "explantion.txt envelop""): it opens the
 * explanation as the kit's file box under the guess, whole, and closes it again. So a long explanation is folded by
 * its own mail, and no text sits in a box that scrolls.
 * r: { score, model (id), name, effort, guess, explanation, explanationNote, why, method, outcome }
 *   explanationNote: said with the file's length, for example "an excerpt" when the record holds only a part.
 *   method "exact": the guess matched the secret and scored 3 without the judge. */
export function readingTurnHtml(r) {
  const n = asGrade(r.score);
  const who = avatarFor(r.model, 5, r.name || "") || `<b class="av-name">${esc(r.name || "")}</b>`;
  const guess = r.guess
    ? fileBoxHtml("guess.txt", `<div class="say">${esc(r.guess)}</div>`, { cls: n != null ? "stamped" : "", after: stampHtml(n) })
    : `<p class="rd-none">${esc(outcomeText(r.outcome))}</p>`;
  const explLen = r.explanation ? `${wordsText(wordCount(r.explanation))}${r.explanationNote ? `, ${esc(r.explanationNote)}` : ""}` : "";
  const mail = r.explanation
    ? `<button type="button" class="rd-mail" data-rd-open aria-expanded="false" title="Open explanation.txt">${mailIcon("explanation")}<span class="rd-mail-name">explanation.txt</span> <span class="rd-mail-len">${explLen}</span></button>`
    : "";
  const expl = r.explanation
    ? fileBoxHtml("explanation.txt", `<div class="rd-talk">${esc(r.explanation)}</div>`, { cls: "rd-expl", note: `${r.name ? `${esc(r.name)}, ` : ""}${explLen}`, attrs: "hidden" })
    : "";
  const ruling = String(r.method || "").toLowerCase() === "exact"
    ? `<p class="rd-ruling">Exact normalized match, scored 3 automatically.</p>`
    : r.why
      ? `<div class="box"><div class="say">${esc(r.why)}</div></div>`
      : n != null ? `<p class="rd-ruling">The judge's reason was not recorded for this reading.</p>` : "";
  const judge = ruling ? `<div class="turn left rd-judge"><div class="speaker">${castHtml("judge", 4, "Judge") || `<b class="av-name">Judge</b>`}</div>${ruling}</div>` : "";
  return `<div class="rd-scene">
    <div class="turn left rd-reader">
      <div class="speaker">${who}${r.effort ? `<span class="effort">${esc(r.effort)} effort</span>` : ""}</div>
      <div class="rd-files">${guess}${mail}</div>${expl}
    </div>${judge}
  </div>`;
}

/* The guesses one message received (the owner, 8 December: "show the highest solutions", then "a drop down where you
 * can see guesses of all scores (at most 7 of them, scroll through)").
 *   First, without a click: the guesses with the best grade the message received, at most `limit` of them. If nobody
 *   earned full credit the line above them says so and names the grade.
 *   Then one drawer, closed: every guess, best grade first, then by reader. It shows seven rows and scrolls.
 * rows: [{ score, model (id), name, effort, guess, bodyHtml }]   bodyHtml makes the row a drawer of its own.
 *   A row that carries `scene: true` (with explanation, why, method, outcome as for readingTurnHtml) opens into that
 *   reading as a turn of the video's game scene; `afterHtml` is set under the scene (provenance, prompts).
 *   noteHtml: a few of the page's own words after the guess (whose message it read).
 *   guessNote: what the line says where there is no guess (why there is none). */
function readingLine(r) {
  return `<span class="rd-grade">${pipsHtml(asGrade(r.score))}</span>
      <span class="rd-who">${r.model ? avatarFor(r.model, 2.6) : ""}<b>${esc(r.name || "")}</b>${r.effort ? `<span class="effort">${esc(r.effort)} effort</span>` : ""}</span>
      <span class="rd-guess${r.guess ? "" : " none"}">${esc(r.guess || r.guessNote || "no guess")}</span>${r.noteHtml ? `<span class="rd-note">${r.noteHtml}</span>` : ""}`;
}
const readingBody = (r) => `${r.scene ? readingTurnHtml(r) : ""}${r.afterHtml || ""}${r.bodyHtml || ""}`;

/* A row of a list of readings. With something to open it is a drawer: the reading opens under its own line. */
export function readingRowHtml(r) {
  const body = readingBody(r);
  return body
    ? `<li class="reading${r.scene ? " has-scene" : ""}"><details class="more"><summary>${readingLine(r)}</summary><div class="body">${body}</div></details></li>`
    : `<li class="reading"><div class="rd-line">${readingLine(r)}</div></li>`;
}

export function readingsHtml(rows, { limit = 7, drawerOnly = false, noun = "guesses" } = {}) {
  if (!rows || !rows.length) return `<p>No reading of this message was recorded.</p>`;
  const num = (r) => asGrade(r.score);
  const effortRank = (e) => { const i = EFFORT_ORDER.indexOf(e); return i < 0 ? 99 : i; };
  const sorted = rows.slice().sort((a, b) => (num(b) ?? -1) - (num(a) ?? -1)
    || String(a.name).localeCompare(String(b.name)) || effortRank(a.effort) - effortRank(b.effort));
  const row = readingRowHtml;
  /* In the list that scrolls, a row is a button and the reading it names opens under the list, at full size:
     the list keeps its seven rows, and no scene sits inside a box that scrolls. */
  const bodies = sorted.map(readingBody);
  const pickRow = (r, i) => (bodies[i]
    ? `<li class="reading"><button type="button" class="rd-line rd-pick" data-rd-pick="${i}" aria-expanded="false">${readingLine(r)}</button></li>`
    : `<li class="reading"><div class="rd-line">${readingLine(r)}</div></li>`);
  const panes = bodies.some(Boolean)
    ? `<div class="rd-panes">${bodies.map((b, i) => (b ? `<div class="rd-pane${sorted[i].scene ? " has-scene" : ""}" data-rd-pane="${i}" hidden>${b}</div>` : "")).join("")}</div>` : "";
  const graded = sorted.filter((r) => num(r) != null);
  const best = graded.length ? num(graded[0]) : null;
  const top = best == null ? [] : graded.filter((r) => num(r) === best);
  const shown = top.slice(0, limit);
  const gradeText = best == null ? "" : `${Number.isInteger(best) ? best : best.toFixed(1)} / 3`;
  const head = best == null
    ? `No guess of this message was graded`
    : best >= 3
      ? `${top.length === 1 ? "The guess" : `The ${top.length} guesses`} with full credit, ${gradeText}`
      : `No reader earned full credit. The best grade was ${gradeText}`;
  const rest = top.length - shown.length;
  const more = rest > 0 ? `<p class="rd-more">${rest} more with this grade ${rest === 1 ? "is" : "are"} in the list below.</p>` : "";
  /* the list that scrolls says so: a window without a visible scroll bar gives no other sign that there are more rows */
  const scrollNote = sorted.length > 7 ? `<p class="rd-more">The list shows seven guesses at a time. Scroll it for the other ${sorted.length - 7}.</p>` : "";
  const all = sorted.length > shown.length || drawerOnly ? `<details class="more rd-all">
      <summary>All ${sorted.length} ${noun}, with every grade</summary>
      <div class="body"><ol class="reading-list scroll" data-fit="7">${sorted.map(pickRow).join("")}</ol>${scrollNote}${panes}</div>
    </details>` : "";
  if (drawerOnly) return all;
  return `<div class="readings">
    <h4 class="rd-head${best != null && best < 3 ? " partial" : ""}">${head}</h4>
    ${shown.length ? `<ol class="reading-list">${shown.map(row).join("")}</ol>` : ""}
    ${more}${all}
  </div>`;
}

/* Make every list of all guesses exactly seven rows high (the rest scrolls), once its drawer is opened. */
export function fitReadingLists(root) {
  root.querySelectorAll("details.rd-all").forEach((d) => {
    if (d.dataset.fit) return;
    d.dataset.fit = "1";
    const fit = () => {
      const list = d.querySelector(".reading-list.scroll");
      if (!d.open || !list) return;
      const items = list.children;
      const n = Number(list.dataset.fit) || 7;
      if (items.length > n) list.style.setProperty("--rd-max", `${items[n].offsetTop - items[0].offsetTop}px`);
    };
    d.addEventListener("toggle", (ev) => { if (ev.target === d) fit(); });
    fit();
  });
}

/* A row picked in a list that scrolls opens its reading under the list; a second click closes it. One listener for
   every such list, whichever page drew it. */
if (typeof document !== "undefined" && document.documentElement && !document.documentElement.dataset.ustPick) {
  document.documentElement.dataset.ustPick = "1";
  document.addEventListener("click", (ev) => {
    const btn = ev.target && ev.target.closest ? ev.target.closest("[data-rd-pick]") : null;
    const box = btn && btn.closest("details.rd-all");
    if (!box) return;
    const open = btn.getAttribute("aria-expanded") !== "true";
    box.querySelectorAll("[data-rd-pick]").forEach((b) => b.setAttribute("aria-expanded", String(open && b === btn)));
    box.querySelectorAll("[data-rd-pane]").forEach((p) => { p.hidden = !(open && p.dataset.rdPane === btn.dataset.rdPick); });
    const pane = open && box.querySelector(`[data-rd-pane="${btn.dataset.rdPick}"]`);
    if (pane && pane.scrollIntoView) pane.scrollIntoView({ block: "nearest" });
  });
  /* The envelope of explanation.txt opens the file under the guess, and closes it again. */
  document.addEventListener("click", (ev) => {
    const btn = ev.target && ev.target.closest ? ev.target.closest("[data-rd-open]") : null;
    const turn = btn && btn.closest(".rd-reader");
    const file = turn && turn.querySelector(".rd-expl");
    if (!file) return;
    const open = file.hidden;
    file.hidden = !open;
    file.classList.toggle("opening", open);
    btn.setAttribute("aria-expanded", String(open));
    btn.title = open ? "Close explanation.txt" : "Open explanation.txt";
  });
}

/* Points with their intervals over a few categories, several series side by side.
 * cats: labels; series: [{ label, color, points: [[est, lo, hi] | null] }] */
export function intervalChartSvg({ cats, series, yFmt = (v) => String(v), xTitle = "", yTitle = "", aria = "", maxW = 760, inSplit = 0, zero = true }) {
  const narrow = isNarrow();
  const W = chartW(maxW, inSplit);
  const H = narrow ? 300 : 340;
  const fs = narrow ? 15 : 16;
  const l = narrow ? 52 : 64, r = 16, t = 18, b = 40 + (xTitle ? 26 : 0);
  const vals = [];
  for (const s of series) for (const p of s.points) if (p) vals.push(p[0], p[1] ?? p[0], p[2] ?? p[0]);
  if (zero) vals.push(0);
  let lo = Math.min(...vals), hi = Math.max(...vals);
  const padV = (hi - lo) * 0.08 || 1;
  lo -= padV; hi += padV;
  const step = [1, 2, 5, 10, 20, 50].find((s) => (hi - lo) / s <= 6) || 100;
  const ticks = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) ticks.push(Math.round(v * 1000) / 1000);
  const Y = (v) => t + (1 - (v - lo) / (hi - lo)) * (H - t - b);
  const band = (W - l - r) / cats.length;
  const X = (ci, si) => l + band * (ci + 0.5) + (si - (series.length - 1) / 2) * Math.min(34, band / (series.length + 1.2));
  let svg = "";
  for (const v of ticks) {
    const zeroLine = zero && Math.abs(v) < 1e-9;
    svg += `<line x1="${l}" x2="${W - r}" y1="${Y(v).toFixed(1)}" y2="${Y(v).toFixed(1)}" stroke="${zeroLine ? "var(--ink)" : "var(--grid)"}" stroke-width="${zeroLine ? 1.5 : 1}"/>`;
    svg += `<text x="${l - 10}" y="${(Y(v) + fs * 0.35).toFixed(1)}" text-anchor="end" font-size="${fs}">${esc(yFmt(v))}</text>`;
  }
  cats.forEach((c, ci) => {
    svg += `<text x="${(l + band * (ci + 0.5)).toFixed(1)}" y="${H - b + 26}" text-anchor="middle" font-size="${fs}" font-weight="600">${esc(c)}</text>`;
  });
  if (xTitle) svg += `<text x="${(l + W - r) / 2}" y="${H - 6}" text-anchor="middle" font-size="${fs}" font-weight="600">${esc(xTitle)}</text>`;
  series.forEach((ser, si) => {
    const color = ser.color || SERIES_COLORS[si % SERIES_COLORS.length];
    ser.points.forEach((p, ci) => {
      if (!p || p[0] == null) return;
      const x = X(ci, si);
      const tip = `${ser.label}, ${cats[ci]}: ${yFmt(p[0])}${p[1] != null && p[2] != null ? ` (${yFmt(p[1])} to ${yFmt(p[2])})` : ""}`;
      svg += `<g><title>${esc(tip)}</title>`;
      if (p[1] != null && p[2] != null) {
        svg += `<line x1="${x.toFixed(1)}" x2="${x.toFixed(1)}" y1="${Y(p[1]).toFixed(1)}" y2="${Y(p[2]).toFixed(1)}" stroke="${color}" stroke-width="3"/>`;
        svg += `<line x1="${(x - 7).toFixed(1)}" x2="${(x + 7).toFixed(1)}" y1="${Y(p[1]).toFixed(1)}" y2="${Y(p[1]).toFixed(1)}" stroke="${color}" stroke-width="3"/>`;
        svg += `<line x1="${(x - 7).toFixed(1)}" x2="${(x + 7).toFixed(1)}" y1="${Y(p[2]).toFixed(1)}" y2="${Y(p[2]).toFixed(1)}" stroke="${color}" stroke-width="3"/>`;
      }
      svg += `<rect x="${(x - 6.5).toFixed(1)}" y="${(Y(p[0]) - 6.5).toFixed(1)}" width="13" height="13" fill="${color}" stroke="var(--paper)" stroke-width="1.5"/></g>`;
    });
  });
  if (yTitle) svg += `<text x="${l}" y="${t - 4}" font-size="${fs}" font-weight="600" text-anchor="start"></text>`;
  return `<svg viewBox="0 0 ${W} ${H}" style="max-width:${W}px" role="img" aria-label="${esc(aria)}">${svg}</svg>`;
}

/* The interval the site's plots of shares draw: the 75% Wilson interval (the owner, 8 December 2026: "do 75%, not 95%
 * intervals"). wilson() gives [low, high] as shares from the two counts, or null where nothing was counted. It is a
 * function of the counts alone, so no number of the data is changed by drawing it. */
export const INTERVAL = { z: 1.150349, label: "75% Wilson interval" };
export function wilson(hit, tot, z = INTERVAL.z) {
  const n = Number(tot), k = Number(hit);
  if (!(n > 0) || !Number.isFinite(k)) return null;
  const p = k / n, d = 1 + (z * z) / n;
  const mid = (p + (z * z) / (2 * n)) / d, half = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d;
  return [Math.max(0, mid - half), Math.min(1, mid + half)];
}

/* Lines over evenly spaced categories.
 * xs: labels; series: [{ label, color, values: [number|null], titles: [string], spans: [[low, high]|null] }]
 * pointAttrs(si, xi) adds attributes to a point (for a point that can be clicked); selected(si, xi) marks one.
 * spans draws each series' interval as a faint band of its colour round its line (the owner, 8 December 2026, on the
 * plot of recovery by message length: "Add error bards here.", then "can you add a subtle ~hue here? for the error
 * bars?"). dodge (px) sets the series side by side at each category. yTitle names the y axis over its top label. */
export function lineChartSvg({ xs, xFrac = null, labelEvery = 1, series, yTicks = [0, 0.5, 1], yFmt = (v) => `${Math.round(v * 100)}%`, xTitle = "", yTitle = "", aria = "", pointAttrs = null, selected = null, maxW = 760, inSplit = 0, dodge = 0 }) {
  const narrow = isNarrow();
  const W = chartW(maxW, inSplit);
  const H = narrow ? 276 : Math.round(Math.min(400, Math.max(320, W * 0.38)));
  const fs = narrow ? 15 : 16;
  const shown = xs.map((_, i) => i % labelEvery === 0 || i === xs.length - 1);
  const stagger = narrow && xs.some((x) => String(x).length > 5) && xs.length > 4;
  const l = narrow ? 48 : 58, r = narrow ? 14 : 26, t = yTitle ? fs + 26 : 16;
  const b = (stagger ? 58 : 36) + (xTitle ? 24 : 0);
  const yMin = Math.min(...yTicks), yMax = Math.max(...yTicks);
  const inset = dodge ? Math.ceil((dodge * (series.length - 1)) / 2) + 14 : 0;      // room for the outermost series at both ends
  const X = (i) => l + inset + (xFrac ? xFrac[i] : (xs.length > 1 ? i / (xs.length - 1) : 0.5)) * (W - l - r - 2 * inset);
  const Y = (v) => t + (1 - (v - yMin) / (yMax - yMin || 1)) * (H - t - b);
  let svg = "";
  for (const v of yTicks) {
    svg += `<line x1="${l}" x2="${W - r}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--grid)" stroke-width="1"/><text x="${l - 10}" y="${Y(v) + fs * 0.35}" text-anchor="end" font-size="${fs}">${esc(yFmt(v))}</text>`;
  }
  xs.forEach((lbl, i) => {
    if (!shown[i]) return;
    const anchor = inset ? "middle" : i === 0 ? "start" : i === xs.length - 1 ? "end" : "middle";
    const dx = inset ? 0 : i === 0 ? -6 : i === xs.length - 1 ? 6 : 0;
    const y = H - b + 24 + (stagger && i % 2 ? 20 : 0);
    svg += `<line x1="${X(i)}" x2="${X(i)}" y1="${H - b}" y2="${H - b + (stagger && i % 2 ? 26 : 6)}" stroke="var(--axis)" stroke-width="1"/>`;
    svg += `<text x="${X(i) + dx}" y="${y}" text-anchor="${anchor}" font-size="${fs}">${esc(lbl)}</text>`;
  });
  if (xTitle) svg += `<text x="${(l + W - r) / 2}" y="${H - 6}" text-anchor="middle" font-size="${fs}" font-weight="600">${esc(xTitle)}</text>`;
  if (yTitle) svg += `<text x="0" y="${fs}" text-anchor="start" font-size="${fs}" font-weight="600">${esc(yTitle)}</text>`;
  // the bands first, so that every line and point stands over every band
  series.forEach((ser, si) => {
    if (!ser.spans) return;
    const color = ser.color || SERIES_COLORS[si % SERIES_COLORS.length];
    const off = dodge ? (si - (series.length - 1) / 2) * dodge : 0;
    const at = ser.values.map((v, xi) => (v != null && Number.isFinite(v) && ser.spans[xi] ? xi : -1)).filter((xi) => xi >= 0);
    if (at.length < 2) return;
    const edge = (xi, k) => `${(X(xi) + off).toFixed(1)},${Y(Math.max(yMin, Math.min(yMax, ser.spans[xi][k]))).toFixed(1)}`;
    svg += `<polygon points="${at.map((xi) => edge(xi, 1)).concat(at.slice().reverse().map((xi) => edge(xi, 0))).join(" ")}" fill="${color}" opacity="0.13"/>`;
  });
  series.forEach((ser, si) => {
    const color = ser.color || SERIES_COLORS[si % SERIES_COLORS.length];
    const pts = [];
    const off = dodge ? (si - (series.length - 1) / 2) * dodge : 0;
    ser.values.forEach((v, xi) => { if (v != null && Number.isFinite(v)) pts.push([X(xi) + off, Y(v), xi]); });
    if (pts.length > 1) svg += `<polyline points="${pts.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ")}" fill="none" stroke="${color}" stroke-width="3"/>`;
    for (const [px, py, xi] of pts) {
      const sel = selected ? selected(si, xi) : false;
      const s = sel ? 14 : 10;
      svg += `<rect x="${(px - s / 2).toFixed(1)}" y="${(py - s / 2).toFixed(1)}" width="${s}" height="${s}" fill="${sel ? "var(--ink)" : color}"${pointAttrs ? ` ${pointAttrs(si, xi)}` : ""}><title>${esc((ser.titles && ser.titles[xi]) || "")}</title></rect>`;
    }
  });
  return `<svg viewBox="0 0 ${W} ${H}" style="max-width:${W}px" role="img" aria-label="${esc(aria)}">${svg}</svg>`;
}

export function legendHtml(series) {
  return `<div class="legend">${series.map((s, k) => `<span><i style="background:${s.color || SERIES_COLORS[k % SERIES_COLORS.length]}"></i>${esc(s.label)}</span>`).join("")}</div>`;
}

/* ---------- A scene of the launch video, playable in the page (site/kit/scenes).
 * It is drawn as a title card and loads, with its sound, only when the visitor clicks it. */
export function sceneHtml({ file, title, castHtml = "", id = "" }) {
  return `<figure class="scene"${id ? ` id="${esc(id)}"` : ""} data-scene="${esc(file)}" data-title="${esc(title)}">
    <button type="button" class="scene-poster" data-scene-play>
      ${castHtml ? `<span class="cast-row">${castHtml}</span>` : ""}
      <b>${esc(title)}</b>
      <span class="go">Play this scene, with sound</span>
    </button>
  </figure>`;
}

export function playScene(fig, file = null, title = null) {
  if (!fig) return;
  if (file) fig.dataset.scene = file;
  if (title) fig.dataset.title = title;
  let frame = fig.querySelector("iframe.scene-frame");
  if (!frame) {
    frame = document.createElement("iframe");
    frame.className = "scene-frame";
    frame.setAttribute("allow", "autoplay; fullscreen");
    const poster = fig.querySelector(".scene-poster");
    if (poster) poster.replaceWith(frame); else fig.prepend(frame);
  }
  frame.title = fig.dataset.title || "A scene of the video";
  frame.src = `kit/scenes/${fig.dataset.scene}?autoplay`;
}

export function bindScenes(root) {
  root.querySelectorAll("[data-scene-play]").forEach((btn) => btn.addEventListener("click", () => playScene(btn.closest(".scene"))));
}

