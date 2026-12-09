/* Games: every secret, message, reading and grade, at increasing levels of detail.
 *   difficulty ranking, or a list of secrets (by family or by difficulty)
 *   -> one secret: secret.txt, its score distribution, who wrote for it, what each role was told, the rubric
 *   -> its messages (filter and sort sit in a drawer)
 *   -> one message: message.txt as readers saw it or as written, the word list, the writer's reasoning and prompt
 *   -> one reading, as a turn of the video's game scene: the reader, guess.txt with the judge's stamp,
 *      explanation.txt, the judge and its reason; then the reasoning and the prompts.
 * Every file is the launch kit's file box with its mail (data.js: fileBoxHtml, readingTurnHtml).
 * Covers the benchmark secrets and the Test B secrets. Reads the inspect/data/ shards.
 */
import {
  esc, fmt, intFmt, pct, gradeClass, EFFORT_ORDER, LIST_NAMES, FAMILY_NAMES, mailIcon,
  secretDiffMap, prettyModelName, normalizeGameShard,
  renderPromptDiff, renderToldRows, renderCotBadge, renderCleanText, renderStruckRaw,
  pageHead, isNarrow, chartW, barRowsHtml, markRowsHtml, pipsHtml, readingsHtml, fitReadingLists, cotName, cotKind,
  fileBoxHtml, foldTextHtml, avatarFor, outcomeText, readingTurnHtml,
} from "./data.js";
import { slug, pagerHtml } from "./router.js";

const plural = (n, one, many) => `${intFmt(n)} ${Number(n) === 1 ? one : many}`;

/* The judge's rubric: each grade as the stamp's squares, then the example answers that earn it, one to a line. */
function formatAnchorsTable(anchors) {
  if (!anchors || typeof anchors !== "object") return "";
  const order = ["3", "2.5", "2", "1.5", "1", "0.5", "0"];
  const rows = order.filter((k) => Array.isArray(anchors[k]) && anchors[k].length);
  if (!rows.length) return "";
  return `<div class="rubric">${rows.map((k) => `<div>${pipsHtml(Number(k))}<ul class="rubric-ex">${anchors[k].map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>`).join("")}</div>`;
}

/* secret.txt: the purple mail, the file's name, a note in the page's own words, and the secret. */
function secretFileHtml(secret, note) {
  return `<div class="file secretfile"><header>${mailIcon("secret")} secret.txt${note ? ` <span class="meta note">${esc(note)}</span>` : ""}</header><p class="secret-text">${esc(secret)}</p></div>`;
}

/* message.txt, as the video shows an open message: the kit's file box, "from <writer>, N words" on the right of its
   bar, the text in mono. A long message shows its beginning and "[N more words]", which unfolds the rest. */
const MSG_FOLD = 150;
function messageFileHtml(textHtml, note) {
  return fileBoxHtml("message.txt", `<div class="rd-talk" data-mbox>${textHtml}</div>`, { note });
}
const cleanTextHtml = (text) => foldTextHtml(text, { limit: MSG_FOLD, render: (piece) => renderCleanText(piece) });

/* Which words of a message as written were blanked before the readers saw it: one bit for each word ([A-Za-z]+).
   The record keeps the two texts and the number of blanked words, so the texts are laid side by side word by word;
   the marks are shown only when every word lines up and their number equals the recorded one. */
function struckBits(raw, clean, nstruck) {
  const a = String(raw || "").split(/\s+/).filter(Boolean), b = String(clean || "").split(/\s+/).filter(Boolean);
  if (!nstruck || a.length !== b.length) return null;
  let bits = "", n = 0;
  for (let i = 0; i < a.length; i++) {
    const wa = a[i].match(/[A-Za-z]+/g) || [], wb = b[i].match(/[A-Za-z]+|___/g) || [];
    if (wa.length !== wb.length) return null;
    for (let k = 0; k < wa.length; k++) {
      if (wb[k] === "___") { bits += "1"; n++; } else if (wa[k].toLowerCase() === wb[k].toLowerCase()) bits += "0"; else return null;
    }
  }
  return n === Number(nstruck) ? bits : null;
}
function rawTextHtml(m) {
  const raw = m.raw || m.clean || "";
  const bits = m.struck || struckBits(m.raw, m.clean, m.nstruck);
  if (!bits) return foldTextHtml(raw, { limit: MSG_FOLD });
  return foldTextHtml(raw, { limit: MSG_FOLD, render: (piece, before) => renderStruckRaw(piece, bits.slice((before.match(/[A-Za-z]+/g) || []).length)) });
}

/* vocab.txt, as the video shows it (the owner, 8 December: "THE VOCAB SHOULD BE DISPLAYED AS IN THE VIDEO ASSETS"):
   the brown mail and the file's name, then one table of the words across the width (the kit's .vocab-block; the
   table's rules are the ones Play uses, .vocab-words in ust.css). usedText: a message; the words of the list that it
   uses are marked, green on the tint, as in the video. */
function usedWords(text, words) {
  const edge = /^[^\p{L}\p{N}\p{Extended_Pictographic}]+|[^\p{L}\p{N}\p{Extended_Pictographic}]+$/gu;
  const toks = new Set(String(text || "").toLowerCase().split(/\s+/).map((t) => t.replace(edge, "")));
  return new Set(words.filter((w) => toks.has(String(w).toLowerCase()) || (/\p{Extended_Pictographic}/u.test(w) && String(text || "").includes(w))));
}
function vocabHtml(vocab, listId, usedText = "") {
  if (!vocab || !Array.isArray(vocab.words) || !vocab.words.length) return "";
  const words = vocab.words;
  const longest = Math.max(1, ...words.map((w) => Array.from(String(w)).length));
  const used = usedText ? usedWords(usedText, words) : new Set();
  return `<div class="rd-vocab">
    <p class="rd-vocab-cap">${mailIcon("vocab")} vocab.txt <span class="note">${esc(LIST_NAMES[listId] || vocab.name || listId)}${used.size ? `. In green: the ${plural(used.size, "word", "words")} this message uses.` : ""}</span></p>
    <div class="vocab-words" data-longest="${longest}">${words.map((w) => `<span class="lex-word${used.has(w) ? " used" : ""}">${esc(w)}</span>`).join("")}</div>
  </div>`;
}
/* The table's shape is the kit's: as many columns as fit at the page's size for a word, the rows as even as they go.
   Set whenever a table gets its width (a drawer opens, the window changes). */
let vocabWatch = null;
function fitVocabTables(root) {
  const fit = (el) => {
    if (!el.isConnected) { if (vocabWatch) vocabWatch.unobserve(el); return; }
    const w = el.clientWidth, n = el.children.length, longest = Number(el.dataset.longest) || 8;
    if (!w || !n) return;
    const most = Math.max(1, Math.min(n, Math.floor(w / (longest * 0.6 * 17 + 16))));      // IBM Plex Mono: every letter is 0.6 em wide
    const want = `repeat(${Math.ceil(n / Math.ceil(n / most))}, minmax(0, 1fr))`;
    if (el.style.gridTemplateColumns !== want) el.style.gridTemplateColumns = want;
  };
  if (!vocabWatch && typeof ResizeObserver === "function") vocabWatch = new ResizeObserver((entries) => entries.forEach((e) => fit(e.target)));
  root.querySelectorAll(".rd-vocab .vocab-words").forEach((el) => { if (vocabWatch) vocabWatch.observe(el); fit(el); });
}

function scoreHistogramHtml(msgs, readsByMsg) {
  const enc = [0, 0, 0, 0, 0, 0, 0], dec = [0, 0, 0, 0, 0, 0, 0];
  let encN = 0, decN = 0;
  const bin = (v) => Math.min(6, Math.max(0, Math.floor(v * 2)));
  for (const m of msgs) {
    const rs = (readsByMsg.get(m._idx) || []).filter((r) => r.score != null && r.counted !== false);
    if (!rs.length) continue;
    let sum = 0;
    for (const r of rs) { dec[bin(r.score)]++; decN++; sum += r.score; }
    enc[bin(sum / rs.length)]++; encN++;
  }
  if (!decN) return "";
  const maxP = Math.max(...enc.map((c) => c / (encN || 1)), ...dec.map((c) => c / decN), 0.1);
  const ceil = Math.ceil(maxP * 10) / 10;
  const narrow = isNarrow();
  const W = chartW(520, 344), H = narrow ? 196 : 210, fs = 15;
  const l = 50, r = 10, t = 14, b = 52;
  const base = H - b, top = t;
  const step = (W - l - r) / 7, bw = Math.min(22, step * 0.34);
  let bars = `<path d="M${l} ${top}H${W - r} M${l} ${base}H${W - r}" stroke="var(--line)" fill="none"/>
    <text x="${l - 8}" y="${top + 5}" text-anchor="end" font-size="${fs}">${pct(ceil)}</text>
    <text x="${l - 8}" y="${base + 5}" text-anchor="end" font-size="${fs}">0%</text>`;
  for (let i = 0; i < 7; i++) {
    const x = l + step * (i + 0.5);
    const hE = ((base - top) * (enc[i] / (encN || 1))) / ceil;
    const hD = ((base - top) * (dec[i] / decN)) / ceil;
    bars += `<rect x="${(x - bw - 1).toFixed(1)}" y="${(base - hE).toFixed(1)}" width="${bw.toFixed(1)}" height="${hE.toFixed(1)}" fill="var(--enc)"><title>Score ${i / 2}: ${enc[i]} messages (mean grade)</title></rect>`;
    bars += `<rect x="${(x + 1).toFixed(1)}" y="${(base - hD).toFixed(1)}" width="${bw.toFixed(1)}" height="${hD.toFixed(1)}" fill="var(--dec)"><title>Score ${i / 2}: ${dec[i]} readings</title></rect>`;
    bars += `<text x="${x.toFixed(1)}" y="${base + 20}" text-anchor="middle" font-size="${fs}">${i / 2}</text>`;
  }
  bars += `<text x="${(l + W - r) / 2}" y="${H - 6}" text-anchor="middle" font-size="16" font-weight="600">Grade, 0 to 3</text>`;      // the axis' title is a label (16); only the tick text is 15
  return `<div class="chart">
    <div class="legend">
      <span><i class="sq" style="background:var(--enc)"></i>Messages, by mean grade (${intFmt(encN)})</span>
      <span><i class="sq" style="background:var(--dec)"></i>Readings, by grade (${intFmt(decN)})</span>
    </div>
    <svg viewBox="0 0 ${W} ${H}" style="max-width:${W}px" role="img" aria-label="Share of messages and of readings at each grade from 0 to 3">${bars}</svg>
  </div>`;
}

/* One line under a message or a reading that says where it came from. */
function provenanceHtml(parts) {
  const shown = parts.filter(Boolean);
  return shown.length ? `<p class="prov">${shown.join(". ")}.</p>` : "";
}

/* The reasoning of a writer or a reader, in a drawer that loads its text when opened. Only Kimi returns raw
   reasoning; every other model's text is a summary, and is named and drawn as one (data.js: cotName, cotKind). */
function traceDrawerHtml(whose, part, key, kind, modelId) {
  return `<details class="more" data-trace-p="${part}" data-trace-key="${esc(key)}"><summary>The ${whose}'s reasoning (${cotName(kind, modelId)})</summary><div class="body"><div class="trace-pre ${cotKind(kind, modelId)}">Loading…</div></div></details>`;
}
function bindTraces(root, traceLoader) {
  root.querySelectorAll("[data-trace-p]").forEach((td) => td.addEventListener("toggle", async () => {
    if (!td.open || td.dataset.loaded) return;
    td.dataset.loaded = "1";
    const box = td.querySelector(".trace-pre");
    try {
      const shard = await traceLoader(td.dataset.traceP);
      const entry = shard && shard[td.dataset.traceKey];
      const txt = entry && typeof entry === "object" ? entry.text : entry;
      if (txt) box.innerHTML = foldTextHtml(txt, { limit: 150 });
      else box.textContent = "(Trace text unavailable in this shard.)";
    } catch {
      box.textContent = "Could not load reasoning trace shard.";
    }
  }));
}

/* The judge model reads its prompt only for a guess that is not an exact match (the record's grading is "judge").
   An exact match is scored 3 by the matcher, and a reading without a guess is not graded, so the drawer says so. */
function judgePromptTitle(r) {
  if (r.meth === "judge") return "The prompt the judge received";
  if (r.meth === "exact") return "The judge's prompt for this secret (not sent: an exact match is scored without the judge)";
  return "The judge's prompt for this secret (not sent: this reading has no graded guess)";
}

function renderMessageBody(body, G, m, rs, core, traceLoader, vocabs = null) {
  const told = G.told && G.told[m.list];
  const encPrompt = G.prompts && G.prompts.enc
    ? (m.pw != null ? G.prompts.enc[m.pw] : (told && told.enc != null ? G.prompts.enc[told.enc] : null))
    : null;
  const decPromptDefault = G.prompts && G.prompts.dec && told && told.dec != null ? G.prompts.dec[told.dec] : null;
  const evaPromptDefault = G.prompts && G.prompts.eva && told && told.eva != null ? G.prompts.eva[told.eva] : null;

  const hasWriterTrace = m.tp != null && (m.rk === "text" || m.rk === "summary" || m.rt > 0);

  const vocab = vocabs && vocabs.get(m.list);
  const vocabDrawer = vocab ? vocabHtml(vocab, m.list, m.clean || m.raw || "") : "";
  const msgNote = `from ${esc(prettyModelName(m.w, core))}, ${plural(m.words, "word", "words")}${m.nstruck ? `, ${intFmt(m.nstruck)} blanked` : ""}`;

  /* a message with no text (the writer refused, ran out of tokens or returned nothing) is said in words, not shown
     as an empty file */
  const hasText = Boolean(String(m.clean || m.raw || "").trim());
  const writerOutcome = (rs.find((r) => /^encoder_/.test(String(r.out || ""))) || {}).out;
  body.innerHTML = `
    ${hasText ? `<div class="seg" role="group" aria-label="Which text to show">
      <button type="button" data-mv="clean" aria-pressed="true">As readers saw it</button>
      <button type="button" data-mv="raw" aria-pressed="false">As written</button>
    </div>
    ${messageFileHtml(cleanTextHtml(m.clean || m.raw || ""), msgNote)}` : `<p class="rd-none">The record holds no text for this message. ${esc(writerOutcome ? outcomeText(writerOutcome) : (m.outcome && !["ok", "written"].includes(m.outcome) ? `The writer's recorded outcome: ${m.outcome}.` : ""))}</p>`}
    ${provenanceHtml([
      m.decode_elo != null ? `Decoding difficulty <b>${fmt(m.decode_elo, 1)} ELO</b>` : "",
      renderCotBadge(m.rk, m.rt, m.two, m.w),
      m.period === "test_b" ? "Test B, outside the rating" : "",
      m.run ? `Run <code>${esc(m.run)}</code>` : "",
      m.host ? `Host ${esc(m.host)}` : "",
    ])}
    ${hasWriterTrace || encPrompt || vocabDrawer ? `<div class="stack">
      ${vocabDrawer ? `<details class="more"><summary>The word list the writer had (${plural(vocab.words.length, "word", "words")})</summary><div class="body">${vocabDrawer}</div></details>` : ""}
      ${hasWriterTrace ? traceDrawerHtml("writer", m.tp, `encoder:${m.mid}`, m.rk, m.w) : ""}
      ${encPrompt ? `<details class="more"><summary>The prompt the writer received</summary><div class="body">${renderPromptDiff(encPrompt)}</div></details>` : ""}
    </div>` : ""}
    ${readingsHtml(rs.map((r) => {
      const rp = (G.prompts && G.prompts.dec && r.pr != null ? G.prompts.dec[r.pr] : decPromptDefault);
      const jp = (G.prompts && G.prompts.eva && r.pj != null ? G.prompts.eva[r.pj] : evaPromptDefault);
      const hasReaderTrace = r.tp != null && (r.rk === "text" || r.rk === "summary" || r.rt > 0);
      return {
        score: r.score, model: r.r, name: prettyModelName(r.r, core), effort: r.e || "",
        guess: r.guess || "", guessNote: r.guess ? "" : outcomeText(r.out),
        scene: true, explanation: r.expl, why: r.why, method: r.meth, outcome: r.out,
        afterHtml: `
          ${provenanceHtml([renderCotBadge(r.rk, r.rt, r.two, r.r), r.host ? `Host ${esc(r.host)}` : ""])}
          ${hasReaderTrace || rp || jp ? `<div class="stack">
            ${hasReaderTrace ? traceDrawerHtml("reader", r.tp, `decoder:${r.gid}`, r.rk, r.r) : ""}
            ${rp ? `<details class="more"><summary>The prompt the reader received</summary><div class="body">${renderPromptDiff(rp, m.clean || "")}</div></details>` : ""}
            ${jp ? `<details class="more"><summary>${judgePromptTitle(r)}</summary><div class="body">${renderPromptDiff(jp, r.guess || "")}</div></details>` : ""}
          </div>` : ""}`,
      };
    }))}
  `;
  fitReadingLists(body);
  fitVocabTables(body);

  body.querySelectorAll("[data-mv]").forEach((b) => b.addEventListener("click", () => {
    body.querySelectorAll("[data-mv]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    const mbox = body.querySelector("[data-mbox]");
    if (mbox) mbox.innerHTML = b.dataset.mv === "raw" ? rawTextHtml(m) : cleanTextHtml(m.clean || m.raw || "");
  }));
  bindTraces(body, traceLoader);
}

/* The one-line summary of a message row. */
function messageSummary(m, rs, mean, core, { withWriter = true } = {}) {
  const g = mean == null || mean < 0 ? null : mean;
  return `<span class="chip ${gradeClass(g)}" title="Mean grade of its readings, out of 3">${g == null ? "–" : fmt(g, 1)}</span>
    <span class="rd-who">${withWriter ? `${avatarFor(m.w, 2.6)}<b>${esc(prettyModelName(m.w, core))}</b>` : ""}${m.e ? `<span class="effort">${esc(m.e)} effort</span>` : ""}</span>
    <span class="facts">${plural(m.words, "word", "words")}, ${intFmt(m.nstruck)} blanked, ${plural(rs.length, "reading", "readings")}, ${esc(LIST_NAMES[m.list] || m.list)}</span>`;
}

/* A secret as a row of a list: the page's normal face, green, a link without an underline, and nothing under it
   (the owner, 8 December: "Normal fonts, green, no underline, no special ~category"). Its family and id are in the
   hover title. */
function secretLinkHtml(s, where = "") {
  const tip = [s.id, where].filter(Boolean).join(", ");
  return `<a class="sec-link" href="#games-${esc(s.id)}"${tip ? ` title="${esc(tip)}"` : ""}>${esc(s.secret)}</a>`;
}

/* The secrets as the choices of a menu, grouped by family as the list beside the page groups them. */
function secretOptionsHtml(secrets, selected) {
  const fams = new Map();
  for (const s of secrets) { const f = s.family || "Other"; if (!fams.has(f)) fams.set(f, []); fams.get(f).push(s); }
  return [...fams.entries()].map(([fam, items]) => `<optgroup label="${esc(fam)}">${items.map((s) =>
    `<option value="${esc(s.id)}"${s.id === selected ? " selected" : ""}>${esc(s.secret)}</option>`).join("")}</optgroup>`).join("");
}

/* ---------- By model: what one model wrote and what it guessed. The owner, 8 December 2026, of the rows as they were
 * (each message as "3.0 / low effort / 306 words, 26 blanked, 4 readings, Person-Do-Thing (33 words)", in the order
 * of the record, under a menu of 69 secrets): "too amny numbers, not sorted, hard to navigate, uply". Now:
 *   - the model's record, one kind of secret at a time: a line for each secret, a cell for each effort the model was
 *     run at, the stamp's three squares filled to the mean grade. It is how a secret is chosen (the menu is gone);
 *     a cell opens the rows of that effort;
 *   - the rows of the chosen secret, grouped by word list and, in a list, by effort from low to max, the effort
 *     written once for its rows. A closed row is the squares and the message's length (or the guess); everything
 *     else is in the opened row;
 *   - a request that gave no message, or a reading that got no grade, is not drawn as a row of data: those records
 *     stand behind one line after their list's rows, which says in words what they are.
 * The record of a kind of secret is counted from the shards of its secrets (inspect/data/games/<id>.json.gz, the
 * files the inspector reads anyway), the chosen secret's first. */

/* A mean grade as the stamp's three squares, each filled as far as the mean reaches into it. */
function meanPipsHtml(mean) {
  if (mean == null || !Number.isFinite(Number(mean))) return "";
  const v = Number(mean);
  return `<span class="pips mean" role="img" aria-label="mean grade ${fmt(v, 1)} of 3">${[0, 1, 2].map((k) => {
    const f = Math.max(0, Math.min(1, v - k));
    return f >= 0.995 ? `<i class="on"></i>` : f <= 0.005 ? `<i></i>` : `<i style="--f:${Math.round(f * 100)}%"></i>`;
  }).join("")}</span>`;
}

/* What every model did for one secret, counted once from the secret's shard and kept while the site is open: for
   each role and model, at each effort, the number of records, and the sum and the number of the grades. For a
   writer a record is a message it was asked for, and the grades are those of the readings of its messages; for a
   reader a record is a reading. Only graded readings that count are summed, as everywhere in the inspector. */
const recordWait = new Map(), recordDone = new Map(), recordFailed = new Set();
function secretRecord(store, qid) {
  if (!recordWait.has(qid)) {
    const p = store.getGame(qid).then((raw) => {
      const G = normalizeGameShard(raw);
      const rec = { w: new Map(), r: new Map() };
      const cell = (role, model, effort) => {
        let byEffort = rec[role].get(model);
        if (!byEffort) rec[role].set(model, (byEffort = {}));
        return byEffort[effort] || (byEffort[effort] = { asked: 0, sum: 0, n: 0 });
      };
      for (const m of G.msgs) cell("w", m.w, m.e).asked++;
      for (const r of G.reads) {
        const graded = r.score != null && r.counted !== false;
        const m = G.msgs[r.m];
        if (m && graded) { const c = cell("w", m.w, m.e); c.sum += Number(r.score); c.n++; }
        const c = cell("r", r.r, r.e);
        c.asked++;
        if (graded) { c.sum += Number(r.score); c.n++; }
      }
      recordDone.set(qid, rec);
      recordFailed.delete(qid);
      return rec;
    });
    p.catch(() => { recordWait.delete(qid); recordFailed.add(qid); });
    recordWait.set(qid, p);
  }
  return recordWait.get(qid);
}

/* Why a request to a writer gave no message, in the page's words. November's records of the message say only
   "failed"; the readings assigned to it carry the reason. December's records carry it themselves. Three of
   November's (pilot run, low effort: Haiku 4.5 on A4, Gemini 4 Carbon on B3, Opus 4.6 on D6) have no readings,
   so no reason. */
const NO_MESSAGE = {
  encoder_refused: "it refused to write", refused: "it refused to write",
  encoder_out_of_tokens: "it ran out of tokens before it finished",
  cut: "its reply was cut short",
  encoder_empty: "it returned an empty message", empty: "it returned an empty message",
};
function noMessageWords(m, rs) {
  const o = (rs.find((r) => NO_MESSAGE[r.out]) || {}).out || m.outcome;
  return NO_MESSAGE[o] || "the record gives no reason";
}
/* Why a reading has no grade: the reader's own failure, or no message to read because the writer failed. */
const NO_GRADE = {
  decoder_refused: "it refused to guess",
  decoder_out_of_tokens: "it ran out of tokens before it guessed",
  decoder_unreadable: "its answer could not be read",
  encoder_refused: "there was no message to read", encoder_out_of_tokens: "there was no message to read",
  encoder_empty: "there was no message to read", cut: "there was no message to read",
};
const NO_GRADE_WRITER = {
  encoder_refused: "refused to write", encoder_out_of_tokens: "ran out of tokens", encoder_empty: "returned an empty message", cut: "was cut short",
};
function noGradeWords(r) {
  if (r.guess) return "its guess was not graded";
  return NO_GRADE[r.out] || "the record gives no reason";
}
const capital = (s) => s.charAt(0).toUpperCase() + s.slice(1);
/* the different reasons among some records, the most frequent first: "it refused to write, or it ran out of tokens" */
function reasonsText(words) {
  const n = new Map();
  for (const w of words) n.set(w, (n.get(w) || 0) + 1);
  return [...n].sort((a, b) => b[1] - a[1]).map(([w]) => w).join(", or ");
}
const timesWord = (n) => (n === 1 ? "once" : n === 2 ? "twice" : `${intFmt(n)} times`);

/* The secret, the role and the kind of secret that were chosen stay chosen when another model is picked. */
const modelState = { qid: null, role: "writer", fam: null };

export async function renderGames(root, { core, store, route }) {
  const sub = route.sub || "secret";
  const qMap = secretDiffMap(core);
  const facts = (core && core.facts) || {};

  const shellHead = `${pageHead("Games", "Every message, guess and grade", "Pick a secret, then a message. Each message opens to its prompt, its reasoning and every reader's guess.")}
  <nav class="subtabs" aria-label="Ways into the games">
    <a href="#games" aria-current="${sub === "secret" ? "page" : "false"}">By secret</a>
    <a href="#difficulty" aria-current="${sub === "difficulty" ? "page" : "false"}">Difficulty ranking</a>
    <a href="#models" aria-current="${sub === "model" ? "page" : "false"}">By model</a>
    <a href="#lists" aria-current="${sub === "lists" ? "page" : "false"}">Short messages</a>
  </nav>`;
  const foot = pagerHtml("games");

  // The index lists every secret: the benchmark ones and the Test B ones.
  let ix = null;
  try { ix = await store.getIndex(); } catch { ix = null; }
  const nTestB = ix && Array.isArray(ix.secrets) ? ix.secrets.filter((s) => s.period === "test_b").length : 0;
  const secrets = (ix && Array.isArray(ix.secrets) && ix.secrets.length)
    ? ix.secrets.map((s) => ({
      id: s.id,
      secret: s.target,
      kind: s.kind,
      family: s.period === "test_b" ? `Test B random secrets (${nTestB})` : (FAMILY_NAMES[s.family] || s.family || ""),
      period: s.period || "benchmark",
      difficulty: s.difficulty ?? qMap[s.id] ?? null,
      n_msgs: s.n_msgs,
      n_graded: s.n_graded,
      n_full: s.n_full,
    }))
    : Object.entries(qMap).map(([id, d]) => ({ id, secret: id, family: FAMILY_NAMES[id[0]] || "", period: "benchmark", difficulty: d }));

  const qid = route.qid || (secrets[0] && secrets[0].id) || "A1";
  const vocabs = new Map(((ix && Array.isArray(ix.vocabularies) && ix.vocabularies) || []).map((v) => [v.id, v]));

  // 1. Difficulty ranking
  if (sub === "difficulty") {
    const bench = secrets.filter((s) => s.period !== "test_b").sort((a, b) => (b.difficulty ?? -999) - (a.difficulty ?? -999));
    const testb = secrets.filter((s) => s.period === "test_b");
    const elos = bench.map((s) => (s.difficulty != null ? 100 + s.difficulty : null)).filter((v) => v != null);
    const eMin = Math.floor((Math.min(...elos) - 2) / 10) * 10, eMax = Math.ceil((Math.max(...elos) + 2) / 10) * 10;
    const eTicks = [];
    for (let v = eMin; v <= eMax; v += (eMax - eMin) / 4) eTicks.push(Math.round(v));
    root.innerHTML = `<div class="view">${shellHead}
      <div class="card lead">
        <h3>All ${bench.length} benchmark secrets, hardest first</h3>
        ${markRowsHtml(bench.map((s) => {
          const elo = s.difficulty != null ? 100 + s.difficulty : null;
          const full = s.n_graded ? pct(s.n_full / s.n_graded) : "–";
          const tip = `${s.secret}: difficulty ${elo != null ? fmt(elo) : "–"}, full credit ${full}${s.n_msgs != null ? `, ${intFmt(s.n_msgs)} messages` : ""}`;
          return {
            labelHtml: secretLinkHtml(s, s.family),
            marks: [{ v: elo, cls: "a", title: tip }],
            numHtml: elo != null ? fmt(elo) : "–",
          };
        }), { min: eMin, max: eMax, ticks: eTicks, cls: "mid-num" })}
        <p class="cap">Each mark is one secret's difficulty on the models' rating scale (<code>100 + q_k</code>). A harder secret stands further right. Hover a mark for its full-credit share and its number of messages. Click a secret to open every message written for it.</p>
      </div>
      ${testb.length ? `
        <div class="card lead">
          <h3>Test B: ${testb.length} random validation secrets, outside the main ratings</h3>
          ${barRowsHtml(testb.map((s) => ({
            labelHtml: secretLinkHtml(s, s.kind || ""),
            rate: s.n_graded ? s.n_full / s.n_graded : 0,
            num: s.n_graded ? pct(s.n_full / s.n_graded) : "–",
            title: `${s.secret}: full credit on ${intFmt(s.n_full || 0)} of ${intFmt(s.n_graded || 0)} graded readings, ${intFmt(s.n_msgs)} messages`,
          })))}
          <p class="cap">Share of graded readings with full credit, for each secret. Drawn fresh on 2 Dec to validate the GPT-6.2 Astra and Sol writer gaps across ${facts.testb_graded ? intFmt(facts.testb_graded) : "1,536"} graded readings.</p>
        </div>
      ` : ""}
      ${foot}
    </div>`;
    return;
  }

  // 2. By model
  if (sub === "model") {
    const models = (core && core.ratings && core.ratings.models) || [];
    const cur = (route.model && models.find((m) => slug(m.id) === route.model)) || models[0];
    const S = modelState;
    const famOrder = [...new Set(secrets.map((s) => s.family || "Other"))];
    const famOf = (id) => (secrets.find((s) => s.id === id) || {}).family || famOrder[0];
    const inFam = (f) => secrets.filter((s) => (s.family || "Other") === f);
    if (!S.qid || !secrets.some((s) => s.id === S.qid)) S.qid = secrets[0] ? secrets[0].id : "A1";
    if (!S.fam || !famOrder.includes(S.fam)) S.fam = famOf(S.qid);
    const listOrder = [...vocabs.keys()];
    const listRank = (l) => { const i = listOrder.indexOf(l); return i < 0 ? 99 : i; };
    const listName = (l) => LIST_NAMES[l] || (vocabs.get(l) || {}).name || l;
    const effortRank = (e) => { const i = EFFORT_ORDER.indexOf(e); return i < 0 ? 99 : i; };
    const hasText = (m) => Boolean(String(m.clean || m.raw || "").trim());
    const SHOWN = 7;      // guesses of one effort in one word list; a button shows the rest

    root.innerHTML = `<div class="view">${shellHead}<div class="split-bench">
      <div class="bench-list">
        <div class="pick"><select id="mpick" aria-label="Model">${models.map((m) => `<option value="${slug(m.id)}"${cur && m.id === cur.id ? " selected" : ""}>${esc(m.name)}</option>`).join("")}</select></div>
        <div class="groups"><h4>Models (${models.length})</h4>${models.map((m) => `<a class="item plain" href="#model-${slug(m.id)}" aria-current="${cur && m.id === cur.id ? "true" : "false"}"><span>${esc(m.name)}</span><span class="v">${fmt(m.top?.both?.[0])}</span></a>`).join("")}</div>
        <span class="rail-divider" data-rail="bench" title="Drag to resize. Double-click to reset."></span>
      </div>
      <div class="col" id="m-detail"></div>
    </div>${foot}</div>`;
    root.querySelector("#mpick").addEventListener("change", (e) => { location.hash = `#model-${e.target.value}`; });

    const det = root.querySelector("#m-detail");
    if (!cur) { det.innerHTML = `<p>No model is listed.</p>`; return; }
    const writerOf = (r, G) => { const m = G.msgs[r.m]; return m ? prettyModelName(m.w, core) : ""; };
    const roleKey = () => (S.role === "writer" ? "w" : "r");
    /* One column for each effort the model was run at in this role (the efforts of its rating's curves, which hold
       every effort found in the game shards), from low to max. */
    const effortsOf = (role) => {
      const c = cur.curves && cur.curves[role];
      const es = c ? EFFORT_ORDER.filter((e) => c[e]) : [];
      return es.length ? es : EFFORT_ORDER;
    };
    let shown = null;      // the secret whose rows stand on the page: { G, readsByMsg, rest }
    let rowsRun = 0, recRun = 0;

    /* ----- The record: a line for each secret of one kind, a cell for each effort, the stamp's squares in it. */
    function recCellsHtml(s, cols) {
      const rec = recordDone.get(s.id);
      if (!rec) return `<span class="mrec-wait">${recordFailed.has(s.id) ? "could not be loaded" : "loading"}</span>`;
      const mine = rec[roleKey()].get(cur.id);
      return cols.map((e) => {
        const c = mine && mine[e];
        if (!c) return `<span class="mrec-cell"></span>`;
        const what = c.n ? `mean grade ${fmt(c.sum / c.n, 1)} of 3` : "nothing graded";
        return `<button type="button" class="mrec-cell" data-pq="${esc(s.id)}" data-pe="${esc(e)}" aria-label="${esc(`${s.secret}, ${e} effort: ${what}`)}">${c.n ? meanPipsHtml(c.sum / c.n) : `<span class="mr-dash">–</span>`}</button>`;
      }).join("");
    }
    const recRowHtml = (s, cols) => `<div class="mrec-row" data-rec="${esc(s.id)}" aria-current="${s.id === S.qid}"><button type="button" class="mrec-name" data-pq="${esc(s.id)}">${esc(s.secret)}</button>${recCellsHtml(s, cols)}</div>`;
    /* A kind of secret where the model has no record at all in this role (all but four models wrote for none of the
       Test B secrets) is one sentence, which names the models that have one. */
    const famEmpty = (list) => list.every((s) => recordDone.has(s.id)) && !list.some((s) => recordDone.get(s.id)[roleKey()].has(cur.id));
    function famEmptyHtml(list) {
      const ids = new Set();
      for (const s of list) for (const id of recordDone.get(s.id)[roleKey()].keys()) ids.add(id);
      const names = [...ids].map((id) => prettyModelName(id, core)).sort((a, b) => a.localeCompare(b));
      const who = names.length > 1 && names.length <= 6 ? `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}` : names.length === 1 ? names[0] : "";
      return S.role === "writer"
        ? `<p class="mrec-none">${esc(cur.name)} wrote for none of these secrets.${who ? ` ${esc(who)} wrote for them.` : ""}</p>`
        : `<p class="mrec-none">${esc(cur.name)} read none of the messages for these secrets.${who ? ` ${esc(who)} read them.` : ""}</p>`;
    }
    function recGridHtml(cols) {
      const list = inFam(S.fam);
      if (famEmpty(list)) return famEmptyHtml(list);
      return `<div class="mrec-head" aria-hidden="true"><span></span>${cols.map((e) => `<span>${esc(e)}</span>`).join("")}</div>
        ${list.map((s) => recRowHtml(s, cols)).join("")}`;
    }
    /* The shards of the kind's secrets are counted one after another, the chosen secret's first; each line is drawn
       when its shard has been counted. */
    async function fillRecord(cols) {
      const my = ++recRun;
      const list = inFam(S.fam);
      const order = list.slice().sort((a, b) => Number(b.id === S.qid) - Number(a.id === S.qid));
      for (const s of order) {
        if (!recordDone.has(s.id)) {
          try { await secretRecord(store, s.id); } catch { /* its line says that it could not be loaded */ }
          if (my !== recRun || !det.isConnected) return;
        }
        const row = [...det.querySelectorAll("[data-rec]")].find((el) => el.dataset.rec === s.id);
        if (row && row.querySelector(".mrec-wait")) row.outerHTML = recRowHtml(s, cols);
      }
      const grid = det.querySelector("#m-grid");
      if (grid && famEmpty(list) && !grid.querySelector(".mrec-none")) grid.innerHTML = famEmptyHtml(list);
    }

    function drawCard() {
      const writer = S.role === "writer";
      const cols = effortsOf(S.role);
      det.innerHTML = `<div class="card lead mr-card">
        <div class="row-actions spread">
          <h3 class="m-name">${avatarFor(cur.id, 4)}<span>${esc(cur.name)}</span></h3>
          <div class="seg" role="group" aria-label="Role">
            <button type="button" data-mr="writer" aria-pressed="${writer}">As writer</button>
            <button type="button" data-mr="reader" aria-pressed="${!writer}">As reader</button>
          </div>
        </div>
        <p>Rating <b>${fmt(cur.top?.both?.[0])}</b> at its top setting, ${esc(cur.top_setting)} effort. <a href="#ratings-${slug(cur.id)}">Its rating card &rarr;</a></p>
        <div class="mrec" id="m-rec">
          <h4>${writer ? "What it wrote" : "What it guessed"}, secret by secret</h4>
          <div class="seg mrec-fams" role="group" aria-label="Kind of secret">${famOrder.map((f, i) => `<button type="button" data-fam="${i}" aria-pressed="${f === S.fam}">${esc(/^Test B/.test(f) ? "Test B" : f)}</button>`).join("")}</div>
          <div class="mrec-grid" id="m-grid" style="--ne:${cols.length}">${recGridHtml(cols)}</div>
          <p class="cap">${writer
            ? "A cell is the mean grade, out of 3, that readers gave the messages it wrote for that secret at that effort, drawn as the stamp's squares. A dash: it was asked, and nothing was graded. No cell: it was not asked."
            : "A cell is the mean grade, out of 3, of the guesses it made for that secret at that effort, drawn as the stamp's squares. A dash: it read there, and no guess was graded. No cell: it read nothing there."} Click a secret or a cell to see ${writer ? "the messages" : "the guesses"}.</p>
        </div>
        <div class="mr-box" id="mq-rows"></div>
      </div>`;
      det.querySelectorAll("[data-mr]").forEach((b) => b.addEventListener("click", () => {
        if (S.role === b.dataset.mr) return;
        S.role = b.dataset.mr;
        drawCard();
      }));
      det.querySelector("#m-rec").addEventListener("click", (ev) => {
        const famBtn = ev.target.closest("[data-fam]");
        if (famBtn) {
          const f = famOrder[Number(famBtn.dataset.fam)];
          if (f === S.fam) return;
          /* another kind of secret: its first secret is chosen, so the rows under the record are always of a line in it */
          S.fam = f;
          S.qid = (inFam(f)[0] || {}).id || S.qid;
          det.querySelectorAll("[data-fam]").forEach((x) => x.setAttribute("aria-pressed", String(x === famBtn)));
          det.querySelector("#m-grid").innerHTML = recGridHtml(cols);
          drawRows();
          fillRecord(cols);
          return;
        }
        const place = ev.target.closest("[data-pq]");
        if (!place) return;
        S.qid = place.dataset.pq;
        det.querySelectorAll("[data-rec]").forEach((row) => row.setAttribute("aria-current", String(row.dataset.rec === S.qid)));
        drawRows({ effort: place.dataset.pe || "", scroll: true });
      });
      /* a row is filled when it is first opened; "toggle" does not bubble, so it is caught on its way down */
      const box = det.querySelector("#mq-rows");
      box.addEventListener("toggle", (ev) => {
        const el = ev.target;
        if (!shown || !el.classList || !el.classList.contains("mrow") || !el.open || el.dataset.done) return;
        el.dataset.done = "1";
        fillRow(el);
      }, true);
      box.addEventListener("click", (ev) => {
        const b = ev.target.closest("[data-rest]");
        if (!b || !shown) return;
        const line = b.closest(".mr-restrow") || b;
        line.insertAdjacentHTML("beforebegin", (shown.rest.get(b.dataset.rest) || []).map((r) => readRowHtml(r, shown.G)).join(""));
        line.remove();
      });
      drawRows();
      fillRecord(cols);
    }

    /* ----- The rows of the chosen secret. In a word list the rows stand by effort, from low to max, under the effort's
       name. A closed row is the squares and one more thing: the message's length, or the guess and whose message it
       read. */
    const effortHeadHtml = (e) => `<p class="mr-eff" data-eff="${esc(e)}">${esc(e)} effort</p>`;
    const lengthText = (m) => `${plural(m.words, "word", "words")}${m.nstruck ? `, ${intFmt(m.nstruck)} blanked` : ""}`;
    const writeRowHtml = ({ m, mean }) => `<details class="more mrow" data-mi="${m._idx}" data-e="${esc(m.e)}">
        <summary>${mean != null ? meanPipsHtml(mean) : `<span class="mr-dash">–</span>`}<span class="mr-len">${lengthText(m)}${mean == null ? ", nothing graded" : ""}</span></summary>
        <div class="body"></div>
      </details>`;
    const noMessageRowHtml = ({ m, rs }) => `<details class="more mrow" data-mi="${m._idx}" data-e="${esc(m.e)}">
        <summary><span class="mr-why">${esc(capital(`${m.e} effort: ${noMessageWords(m, rs)}`))}.</span></summary>
        <div class="body"></div>
      </details>`;
    function readRowHtml(r, G) {
      const by = writerOf(r, G);
      if (r.score == null) {
        const why = !r.guess && NO_GRADE_WRITER[r.out]
          ? `${by || "the writer"} ${NO_GRADE_WRITER[r.out]}, so there was no message to read`
          : `${noGradeWords(r)}${by ? `; the message was by ${by}` : ""}`;
        return `<details class="more mrow has-scene" data-ri="${r._idx}" data-e="${esc(r.e)}">
          <summary><span class="mr-why">${esc(capital(`${r.e} effort: ${why}`))}.</span></summary>
          <div class="body"></div>
        </details>`;
      }
      return `<details class="more mrow has-scene" data-ri="${r._idx}" data-e="${esc(r.e)}">
        <summary>${pipsHtml(r.score, false)}<span class="rd-guess">${esc(r.guess || "no guess")}</span>${by ? `<span class="mr-by">message by ${esc(by)}</span>` : ""}</summary>
        <div class="body"></div>
      </details>`;
    }
    /* records without a message, or without a grade, are not rows of data: they stand behind one line after the rows
       of their list, which says what they are */
    const foldHtml = (title, rowsHtml) => `<details class="more mr-none"><summary>${title}</summary><div class="body">${rowsHtml}</div></details>`;
    const askedText = (n, more) => (more ? (n === 1 ? "once more" : n === 2 ? "twice more" : `${intFmt(n)} more times`) : timesWord(n));
    /* a list given only to some models for some secrets (Bear-Eat-Fish v0): every message with it lies outside the
       rating of a secret that is in it */
    const outsideRating = (G, list) => G.in_rating !== false && G.msgs.some((m) => m.list === list) && G.msgs.filter((m) => m.list === list).every((m) => m.in_rating === false);
    const listHeadHtml = (G, list) => `<h4 class="mr-list">${mailIcon("vocab")}<span>${esc(listName(list))}</span></h4>${outsideRating(G, list)
      ? `<p class="note mr-listnote">Outside the rating. Only some models were given this list, and only for some secrets.</p>` : ""}`;

    function writerRowsHtml(G, readsByMsg) {
      const mine = G.msgs.filter((m) => m.w === cur.id);
      if (!mine.length) return `<p>The record holds no message by ${esc(cur.name)} for this secret.</p>`;
      const rows = mine.map((m) => {
        const rs = readsByMsg.get(m._idx) || [];
        const scored = rs.filter((r) => r.score != null && r.counted !== false);
        return { m, rs, mean: scored.length ? scored.reduce((a, r) => a + r.score, 0) / scored.length : null, text: hasText(m) };
      });
      const lists = [...new Set(mine.map((m) => m.list))].sort((a, b) => listRank(a) - listRank(b));
      const absent = [...new Set(G.msgs.map((m) => m.list))].filter((l) => !lists.includes(l)).sort((a, b) => listRank(a) - listRank(b));
      return `<p class="note">At one effort the best-read message comes first. Its squares are the mean grade of its readings, out of 3.</p>
        ${lists.map((list) => {
          const inList = rows.filter((x) => x.m.list === list);
          const real = inList.filter((x) => x.text).sort((a, b) => effortRank(a.m.e) - effortRank(b.m.e) || (b.mean ?? -1) - (a.mean ?? -1) || (b.m.words || 0) - (a.m.words || 0));
          const none = inList.filter((x) => !x.text).sort((a, b) => effortRank(a.m.e) - effortRank(b.m.e));
          return `<section class="mr-group">
            ${listHeadHtml(G, list)}
            ${real.map((x, i) => `${i === 0 || real[i - 1].m.e !== x.m.e ? effortHeadHtml(x.m.e) : ""}${writeRowHtml(x)}`).join("")}
            ${none.length ? foldHtml(`Asked ${askedText(none.length, real.length > 0)}, it wrote no message: ${esc(reasonsText(none.map((x) => noMessageWords(x.m, x.rs))))}.`, none.map(noMessageRowHtml).join("")) : ""}
          </section>`;
        }).join("")}
        ${absent.map((l) => `<p class="note">No message by ${esc(cur.name)} with ${esc(listName(l))} for this secret${outsideRating(G, l) ? ": only some models were given that list" : ""}.</p>`).join("")}`;
    }

    function readerRowsHtml(G, rest) {
      const listOf = (r) => r.list || (G.msgs[r.m] || {}).list || "";
      const mine = G.reads.filter((r) => r.r === cur.id);
      if (!mine.length) return `<p>The record holds no reading by ${esc(cur.name)} for this secret.</p>`;
      const lists = [...new Set(mine.map(listOf))].sort((a, b) => listRank(a) - listRank(b));
      return `<p class="note">Grouped by the word list of the message it read. At one effort the best grade comes first.</p>
        ${lists.map((list) => {
          const inList = mine.filter((r) => listOf(r) === list);
          const real = inList.filter((r) => r.score != null).sort((a, b) => effortRank(a.e) - effortRank(b.e) || b.score - a.score || writerOf(a, G).localeCompare(writerOf(b, G)));
          const none = inList.filter((r) => r.score == null).sort((a, b) => effortRank(a.e) - effortRank(b.e));
          let rowsHtml = "";
          for (const e of [...new Set(real.map((r) => r.e))]) {
            const block = real.filter((r) => r.e === e);
            const cut = block.length > SHOWN + 2 ? SHOWN : block.length;      // never a button for one or two rows
            rowsHtml += effortHeadHtml(e) + block.slice(0, cut).map((r) => readRowHtml(r, G)).join("");
            if (cut < block.length) {
              const key = `${list}|${e}`;
              rest.set(key, block.slice(cut));
              rowsHtml += `<div class="mr-restrow"><button type="button" class="btn-quiet mr-rest" data-rest="${esc(key)}">Show the other ${intFmt(block.length - cut)} guesses at ${esc(e)} effort</button></div>`;
            }
          }
          return `<section class="mr-group">
            ${listHeadHtml(G, list)}
            ${rowsHtml}
            ${none.length ? foldHtml(`${real.length ? plural(none.length, "more reading", "more readings") : plural(none.length, "reading", "readings")} without a grade: ${esc(reasonsText(none.map(noGradeWords)))}.`, none.map((r) => readRowHtml(r, G)).join("")) : ""}
          </section>`;
        }).join("")}`;
    }

    /* What a row holds when it is opened. A message: the message as the By secret page opens it, and over its
       readings the mean grade that its squares stand for. A reading: the turn of the game scene, then the message
       it read. */
    function fillRow(el) {
      const { G, readsByMsg } = shown;
      const body = el.querySelector(".body");
      if (el.dataset.mi != null) {
        const m = G.msgs[Number(el.dataset.mi)];
        const rs = (readsByMsg.get(m._idx) || []).slice();
        const scored = rs.filter((r) => r.score != null && r.counted !== false);
        renderMessageBody(body, G, m, rs, core, (p) => store.getTrace(G.id, p), vocabs);
        const readings = body.querySelector(".readings");
        if (readings && scored.length) {
          const mean = scored.reduce((a, r) => a + r.score, 0) / scored.length;
          readings.insertAdjacentHTML("afterbegin", `<p class="mr-mean">${meanPipsHtml(mean)}<span>Mean grade <b>${fmt(mean, 1)}</b> of 3, over ${plural(scored.length, "graded reading", "graded readings")}.</span></p>`);
        }
        return;
      }
      const r = G.reads[Number(el.dataset.ri)];
      const m = G.msgs[r.m];
      body.innerHTML = `${readingTurnHtml({ score: r.score, model: r.r, name: cur.name, effort: r.e || "", guess: r.guess || "", explanation: r.expl, why: r.why, method: r.meth, outcome: r.out })}
        ${m && hasText(m) ? `<div class="stack"><details class="more"><summary>The message it read (${plural(m.words, "word", "words")})</summary><div class="body">${messageFileHtml(cleanTextHtml(m.clean || m.raw || ""), `from ${esc(prettyModelName(m.w, core))}, ${lengthText(m)}`)}</div></details></div>` : ""}`;
    }

    async function drawRows({ effort = "", scroll = false } = {}) {
      const my = ++rowsRun;
      const box = det.querySelector("#mq-rows");
      if (!box) return;
      const s = secrets.find((x) => x.id === S.qid);
      shown = null;
      box.innerHTML = `<p>Loading ${esc(s ? s.secret : S.qid)}…</p>`;
      let G;
      try { G = normalizeGameShard(await store.getGame(S.qid)); }
      catch (err) {
        if (my === rowsRun && box.isConnected) box.innerHTML = `<p>Could not load <code>inspect/data/games/${esc(S.qid)}.json.gz</code> (${esc(err.message)}).</p>`;
        return;
      }
      if (my !== rowsRun || !box.isConnected) return;
      const readsByMsg = new Map();
      for (const r of G.reads) { const a = readsByMsg.get(r.m) || []; a.push(r); readsByMsg.set(r.m, a); }
      shown = { G, readsByMsg, rest: new Map() };
      box.innerHTML = `${secretFileHtml(G.secret, [s && s.family, G.in_rating === false ? "outside the rating" : ""].filter(Boolean).join(", "))}
        ${S.role === "writer" ? writerRowsHtml(G, readsByMsg) : readerRowsHtml(G, shown.rest)}
        <p><a href="#games-${esc(G.id)}">Every model's messages for this secret &rarr;</a></p>`;
      if (!scroll) return;
      /* a cell of the record: its rows are marked, and the page goes to the first of them that holds a message (to the
         effort's name over them), or else to the line that holds the records without one, opened */
      const hits = effort ? [...box.querySelectorAll(".mrow")].filter((el) => el.dataset.e === effort) : [];
      if (!hits.length) { box.scrollIntoView({ block: "start" }); return; }
      hits.forEach((el) => el.classList.add("jumped"));
      const hit = hits.find((el) => !el.closest(".mr-none")) || hits[0];
      const fold = hit.closest("details.mr-none");
      if (fold) fold.open = true;
      const head = fold ? null : [...box.querySelectorAll(".mr-eff")].find((el) => el.dataset.eff === effort);
      (head || hit).scrollIntoView({ block: "start" });
      const sum = hit.querySelector("summary");
      if (sum) sum.focus({ preventScroll: true });
    }

    drawCard();
    return;
  }

  // 3. Short messages (#lists), from inspect/data/studies/short_encodings.json.gz
  if (sub === "lists") {
    root.innerHTML = `<div class="view">${shellHead}<div class="col" id="lists-body"><p>Loading the short messages…</p></div>${foot}</div>`;
    const box = root.querySelector("#lists-body");
    try {
      const data = await store.getStudy("short_encodings");
      const rows = data.vocabulary_and_length || [];
      const byVocab = new Map();
      for (const r of rows) {
        const v = r.vocabulary || "person-do-thing";
        if (!byVocab.has(v)) byVocab.set(v, new Map());
        const qm = byVocab.get(v);
        if (!qm.has(r.question_id)) qm.set(r.question_id, { id: r.question_id, target: r.target, rows: [] });
        qm.get(r.question_id).rows.push(r);
      }
      const vocabIds = [...byVocab.keys()];
      const curVocab = (route.vocab && byVocab.has(route.vocab)) ? route.vocab : (vocabIds[0] || "person-do-thing");
      const secList = [...(byVocab.get(curVocab) || new Map()).values()];
      const curSec = (route.qid && secList.find((s) => s.id === route.qid)) || secList[0];

      const navHtml = vocabIds.map((v) => {
        const items = [...byVocab.get(v).values()];
        return `<h4>${esc(LIST_NAMES[v] || v)}</h4>` + items.map((s) => {
          const scored = s.rows.filter((x) => x.score != null);
          const mean = scored.length ? scored.reduce((a, x) => a + Number(x.score), 0) / scored.length : null;
          return `<a class="item" href="#list-${esc(v)}-${esc(s.id)}" title="${esc(s.id)}" aria-current="${v === curVocab && curSec && s.id === curSec.id ? "true" : "false"}"><span>${esc(s.target)}</span><span class="v">${mean != null ? fmt(mean, 2) : "–"}</span></a>`;
        }).join("");
      }).join("");

      // the menu that stands in for the list on a narrow window: a group for each word list, its secrets under it
      const pickOpts = vocabIds.map((v) => `<optgroup label="${esc(LIST_NAMES[v] || v)}">${[...byVocab.get(v).values()].map((s) =>
        `<option value="${esc(v)}-${esc(s.id)}"${v === curVocab && curSec && s.id === curSec.id ? " selected" : ""}>${esc(s.target)}</option>`
      ).join("")}</optgroup>`).join("");

      // The readings of the chosen secret, grouped by the message they read
      const byClue = new Map();
      for (const r of (curSec ? curSec.rows : [])) {
        const cid = r.clue_id || r.read_id;
        if (!byClue.has(cid)) byClue.set(cid, { meta: r, reads: [] });
        byClue.get(cid).reads.push(r);
      }
      const clues = [...byClue.values()].sort((a, b) => (a.meta.word_budget || 0) - (b.meta.word_budget || 0));

      box.innerHTML = `<div class="split-bench">
        <div class="bench-list">
          <div class="pick"><select id="lpick" aria-label="Word list and secret">${pickOpts}</select></div>
          <div class="groups">${navHtml}</div>
          <span class="rail-divider" data-rail="bench" title="Drag to resize. Double-click to reset."></span>
        </div>
        <div class="col">
          ${curSec ? `
            ${secretFileHtml(curSec.target, `${curSec.id}, ${LIST_NAMES[curVocab] || curVocab}`)}
            <div class="card">
              <h3>${plural(clues.length, "message", "messages")}, shortest word budget first</h3>
              ${vocabs.get(curVocab) ? `<details class="more"><summary>The word list of these messages (${plural(vocabs.get(curVocab).words.length, "word", "words")})</summary><div class="body">${vocabHtml(vocabs.get(curVocab), curVocab)}</div></details>` : ""}
              <div class="stack">
                ${clues.map((c, idx) => {
                  const m = c.meta;
                  const open = route.msgIdx != null && route.msgIdx === idx;
                  const scored = c.reads.filter((x) => x.score != null);
                  const mean = scored.length ? scored.reduce((a, x) => a + Number(x.score), 0) / scored.length : null;
                  const writer = prettyModelName(m.encoder_model, core);
                  return `<details class="more msg-row"${open ? " open" : ""}>
                    <summary><span class="chip ${gradeClass(mean)}" title="Mean grade of its readings, out of 3">${mean == null ? "–" : fmt(mean, 1)}</span>
                      <span class="rd-who">${avatarFor(m.encoder_model, 2.6)}<b>${esc(writer)}</b>${m.encoder_effort ? `<span class="effort">${esc(m.encoder_effort)} effort</span>` : ""}</span>
                      <span class="facts">budget of ${m.word_budget || "–"} words, ${intFmt(m.clue_words)} written, ${plural(c.reads.length, "reading", "readings")}</span></summary>
                    <div class="body">
                      ${messageFileHtml(cleanTextHtml(m.clue_delivered || m.clue_raw || ""), `from ${esc(writer)}, ${plural(m.clue_words, "word", "words")}`)}
                      ${readingsHtml(c.reads.map((r) => ({
                        score: r.score, model: r.decoder_model, name: prettyModelName(r.decoder_model, core), effort: r.decoder_effort || "",
                        guess: r.guess || "", guessNote: r.guess ? "" : outcomeText(r.outcome),
                        scene: true, explanation: r.explanation_excerpt, explanationNote: "an excerpt", why: r.judge_reason, method: r.grading, outcome: r.outcome,
                        afterHtml: !r.guess && !r.judge_reason && !r.explanation_excerpt ? `<p>Nothing more was recorded for this reading.</p>` : "",
                      })))}
                    </div>
                  </details>`;
                }).join("")}
              </div>
            </div>
          ` : `<div class="card"><p>Choose a word list and a secret.</p></div>`}
        </div>
      </div>`;
      box.querySelector("#lpick").addEventListener("change", (e) => { location.hash = `#list-${e.target.value}`; });
      fitReadingLists(box);
      fitVocabTables(box);
    } catch (err) {
      box.innerHTML = `<div class="card"><p>The short-message study could not load (${esc(err.message)}).</p></div>`;
    }
    return;
  }

  // 4. Default: by secret, the full drill-down
  let indexSort = "family";
  function buildLeftList() {
    if (indexSort === "elo") {
      const ordered = secrets.slice().sort((a, b) => (b.difficulty ?? -999) - (a.difficulty ?? -999));
      return `<h4>All ${ordered.length} secrets, hardest first</h4>` + ordered.map((s) =>
        `<a class="item" href="#games-${esc(s.id)}" title="${esc(`${s.id}, ${s.family}`)}" aria-current="${s.id === qid ? "true" : "false"}"><span>${esc(s.secret)}</span><span class="v">${s.difficulty != null ? fmt(100 + s.difficulty) : "Test B"}</span></a>`
      ).join("");
    }
    const fams = new Map();
    for (const s of secrets) { const f = s.family || "Other"; if (!fams.has(f)) fams.set(f, []); fams.get(f).push(s); }
    return [...fams.entries()].map(([fam, items]) => {
      const diffs = items.map((s) => s.difficulty).filter(Number.isFinite);
      const mean = diffs.length ? `, mean ${fmt(100 + diffs.reduce((a, b) => a + b, 0) / diffs.length)}` : "";
      return `<h4>${esc(fam)}${mean}</h4>` + items.map((s) =>
        `<a class="item" href="#games-${esc(s.id)}" title="${esc(s.id)}" aria-current="${s.id === qid ? "true" : "false"}"><span>${esc(s.secret)}</span><span class="v">${s.difficulty != null ? fmt(100 + s.difficulty) : ""}</span></a>`
      ).join("");
    }).join("");
  }

  root.innerHTML = `<div class="view">${shellHead}<div class="split-bench">
    <div class="bench-list">
      <div class="pick"><select id="qpick" aria-label="Secret">${secretOptionsHtml(secrets, qid)}</select></div>
      <div class="seg" role="group" aria-label="Order of the secrets">
        <button type="button" data-qsort="family" aria-pressed="true">By family</button>
        <button type="button" data-qsort="elo" aria-pressed="false">By difficulty</button>
      </div>
      <div class="groups" id="q-groups">${buildLeftList()}</div>
      <span class="rail-divider" data-rail="bench" title="Drag to resize. Double-click to reset."></span>
    </div>
    <div class="col" id="q-detail"><p>Loading secret ${esc(qid)}…</p></div>
  </div>${foot}</div>`;

  root.querySelector("#qpick").addEventListener("change", (e) => { location.hash = `#games-${e.target.value}`; });
  root.querySelectorAll("[data-qsort]").forEach((b) => b.addEventListener("click", () => {
    indexSort = b.dataset.qsort;
    root.querySelectorAll("[data-qsort]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    root.querySelector("#q-groups").innerHTML = buildLeftList();
  }));

  let G;
  try { G = normalizeGameShard(await store.getGame(qid)); }
  catch (err) {
    root.querySelector("#q-detail").innerHTML = `<div class="card"><p>Could not load <code>inspect/data/games/${esc(qid)}.json.gz</code> (${esc(err.message)}). Run <code>python3 -B tools/build_workbench_data.py --out site/inspect/data</code> in the repository to build them.</p></div>`;
    return;
  }

  const msgs = G.msgs;
  const readsByMsg = new Map();
  for (const r of G.reads) { const a = readsByMsg.get(r.m) || []; a.push(r); readsByMsg.set(r.m, a); }

  const filter = { list: "", per: "", writer: "", effort: "", crossed: "", exactCrossed: "", sort: "best", shown: 15, open: false };
  const targetMsg = route.msg || null;

  function renderSecretDetail() {
    const filtered = msgs.filter((m) => {
      if (filter.list && m.list !== filter.list) return false;
      if (filter.per && m.period !== filter.per) return false;
      if (filter.writer && m.w !== filter.writer) return false;
      if (filter.effort && m.e !== filter.effort) return false;
      if (filter.exactCrossed !== "" && /^\d+$/.test(filter.exactCrossed)) {
        if ((m.nstruck ?? -1) !== Number(filter.exactCrossed)) return false;
      } else if (filter.crossed === "some" && !(m.nstruck > 0)) return false;
      else if (filter.crossed === "zero" && m.nstruck !== 0) return false;
      return true;
    });

    const byWriter = new Map(), byRun = new Map();
    for (const m of filtered) {
      const entry = byWriter.get(m.w) || { w: m.w, efforts: {}, draws: 0, reads: 0, scored: 0, sum: 0 };
      entry.draws++; entry.efforts[m.e] = (entry.efforts[m.e] || 0) + 1;
      const runKey = m.run || m.period || "unknown";
      const re = byRun.get(runKey) || { run: runKey, msgs: 0, reads: 0, scored: 0 };
      re.msgs++;
      for (const r of (readsByMsg.get(m._idx) || [])) {
        entry.reads++; re.reads++;
        if (r.score != null && r.counted !== false) { entry.scored++; entry.sum += r.score; re.scored++; }
      }
      byWriter.set(m.w, entry); byRun.set(runKey, re);
    }
    const writerRows = [...byWriter.values()].sort((a, b) => b.draws - a.draws || a.w.localeCompare(b.w));
    const runRows = [...byRun.values()].sort((a, b) => b.reads - a.reads);

    const meanOf = (m) => {
      const rs = (readsByMsg.get(m._idx) || []).filter((r) => r.score != null && r.counted !== false);
      return rs.length ? rs.reduce((a, r) => a + r.score, 0) / rs.length : -1;
    };
    const isTarget = (m) => targetMsg && (m.recorded_id === targetMsg || m.row_id === targetMsg || m.mid === targetMsg);
    const sorted = filtered.slice().sort((a, b) => {
      if (targetMsg) {
        const aHit = isTarget(a) ? 1 : 0, bHit = isTarget(b) ? 1 : 0;
        if (aHit !== bHit) return bHit - aHit;
      }
      if (filter.sort === "worst") return meanOf(a) - meanOf(b);
      if (filter.sort === "struck") return (b.nstruck || 0) - (a.nstruck || 0);
      return meanOf(b) - meanOf(a);
    });

    const listsPresent = [...new Set(msgs.map((m) => m.list))];
    const writersPresent = [...new Set(msgs.map((m) => m.w))].sort();
    const toldKey = filter.list || listsPresent[0];
    const toldHtml = G.told && G.told[toldKey] ? renderToldRows(G.prompts, G.told[toldKey]) : "";
    const anchorsHtml = formatAnchorsTable(G.anchors);
    const filtering = Boolean(filter.list || filter.per || filter.writer || filter.effort || filter.crossed || filter.exactCrossed);
    const sorting = filter.sort !== "best";

    const det = root.querySelector("#q-detail");
    det.innerHTML = `
      ${secretFileHtml(G.secret, `${G.id}, ${G.family}${G.difficulty != null ? `, difficulty ELO ${fmt(100 + G.difficulty)}` : (G.period === "test_b" ? ", Test B (outside rating)" : "")}`)}

      <div class="card">
        <h3>How this secret scored</h3>
        ${scoreHistogramHtml(filtered, readsByMsg)}
        <div class="stack">
          <details class="more" ${filter.writer ? "open" : ""}>
            <summary>Who wrote for it (${plural(writerRows.length, "writer", "writers")}). Click one to see only its messages.</summary>
            <div class="body">
              ${markRowsHtml(writerRows.map((x) => ({
                labelHtml: `<button type="button" class="lab" data-drill-w="${esc(x.w)}"><b>${esc(prettyModelName(x.w, core))}</b></button>
                  <div class="efforts">${EFFORT_ORDER.filter((e) => x.efforts[e]).map((e) => `<button type="button" class="btn-quiet" data-drill-w="${esc(x.w)}" data-drill-e="${e}" title="${x.efforts[e]} ${x.efforts[e] === 1 ? "message" : "messages"} at ${e} effort">${e}</button>`).join(" ")}</div>`,
                marks: x.scored ? [{ v: x.sum / x.scored, cls: "a", title: `${prettyModelName(x.w, core)}: mean grade ${fmt(x.sum / x.scored, 2)} / 3 over ${intFmt(x.scored)} scored of ${intFmt(x.reads)} readings, ${intFmt(x.draws)} messages` }] : [],
                numHtml: x.scored ? fmt(x.sum / x.scored, 2) : "–",
              })), { min: 0, max: 3, ticks: [0, 1, 2, 3], cls: "mid-num" })}
              <p class="cap">Mean grade, from 0 to 3, of the readings of each writer's messages for this secret. Click a writer, or one of its efforts, to see only those messages.</p>
            </div>
          </details>
          <details class="more">
            <summary>Source runs (${runRows.length})</summary>
            <div class="body">
              ${barRowsHtml(runRows.map((r) => ({
                labelHtml: `<code>${esc(r.run)}</code>`,
                rate: r.reads / Math.max(1, ...runRows.map((x) => x.reads)),
                num: intFmt(r.reads),
                title: `${r.run}: ${intFmt(r.msgs)} messages, ${intFmt(r.reads)} readings, ${intFmt(r.scored)} scored`,
              })))}
              <p class="cap">Readings from each run. Hover a bar for its messages and scored readings.</p>
            </div>
          </details>
          ${toldHtml ? `<details class="more"><summary>What each role was told (the exact prompts)</summary><div class="body">${toldHtml}</div></details>` : ""}
          ${anchorsHtml ? `<details class="more"><summary>The judge's rubric for this secret</summary><div class="body">${anchorsHtml}</div></details>` : ""}
        </div>
      </div>

      <div class="card" id="messages">
        <div class="row-actions spread">
          <h3>${filtering ? `${intFmt(filtered.length)} of ${intFmt(msgs.length)} messages` : plural(msgs.length, "message", "messages")}</h3>
          ${filtering ? `<button type="button" class="btn-quiet" id="f-clear">Clear filters</button>` : ""}
        </div>
        <details class="more" id="f-drawer"${filter.open || filtering || sorting ? " open" : ""}>
          <summary>Filter and sort</summary>
          <div class="body"><div class="filters">
            <label class="field">Word list<select id="f-list"><option value="">All</option>${listsPresent.map((l) => `<option value="${esc(l)}"${filter.list === l ? " selected" : ""}>${esc(LIST_NAMES[l] || l)}</option>`).join("")}</select></label>
            <label class="field">Period<select id="f-per"><option value="">All</option><option value="nov"${filter.per === "nov" ? " selected" : ""}>November</option><option value="dec"${filter.per === "dec" ? " selected" : ""}>2 December</option><option value="test_b"${filter.per === "test_b" ? " selected" : ""}>Test B</option></select></label>
            <label class="field">Writer<select id="f-writer"><option value="">All (${writersPresent.length})</option>${writersPresent.map((w) => `<option value="${esc(w)}"${filter.writer === w ? " selected" : ""}>${esc(prettyModelName(w, core))}</option>`).join("")}</select></label>
            <label class="field">Effort<select id="f-effort"><option value="">All</option>${EFFORT_ORDER.map((e) => `<option value="${e}"${filter.effort === e ? " selected" : ""}>${e}</option>`).join("")}</select></label>
            <label class="field">Blanked words<select id="f-crossed"><option value="">Any</option><option value="some"${filter.crossed === "some" ? " selected" : ""}>1 or more</option><option value="zero"${filter.crossed === "zero" ? " selected" : ""}>None</option></select></label>
            <label class="field">Exact number blanked<input id="f-exact" type="text" inputmode="numeric" placeholder="for example 3" value="${esc(filter.exactCrossed)}"></label>
            <label class="field">Order<select id="f-sort"><option value="best"${filter.sort === "best" ? " selected" : ""}>Best mean grade first</option><option value="worst"${filter.sort === "worst" ? " selected" : ""}>Worst mean grade first</option><option value="struck"${filter.sort === "struck" ? " selected" : ""}>Most blanked words first</option></select></label>
          </div></div>
        </details>

        <div class="stack" id="msg-stack">
          ${sorted.slice(0, filter.shown).map((m) => {
            const rs = (readsByMsg.get(m._idx) || []).sort((a, b) => (b.score ?? -1) - (a.score ?? -1));
            const autoOpen = Boolean(isTarget(m));
            return `<details class="more msg-row" data-mi="${m._idx}"${autoOpen ? " open" : ""}>
              <summary>${messageSummary(m, rs, meanOf(m), core)}${autoOpen ? `<span class="played-note">This is the message you played.</span>` : ""}</summary>
              <div class="body"></div>
            </details>`;
          }).join("")}
          ${sorted.length ? "" : `<p>No message matches these filters.</p>`}
        </div>
        ${sorted.length > filter.shown ? `<button type="button" class="btn" id="msg-more">Show more (${intFmt(sorted.length - filter.shown)} remaining)</button>` : ""}
      </div>
    `;

    det.querySelector("#f-drawer").addEventListener("toggle", (e) => { filter.open = e.target.open; });
    det.querySelector("#f-list").addEventListener("change", (e) => { filter.list = e.target.value; renderSecretDetail(); });
    det.querySelector("#f-per").addEventListener("change", (e) => { filter.per = e.target.value; renderSecretDetail(); });
    det.querySelector("#f-writer").addEventListener("change", (e) => { filter.writer = e.target.value; renderSecretDetail(); });
    det.querySelector("#f-effort").addEventListener("change", (e) => { filter.effort = e.target.value; renderSecretDetail(); });
    det.querySelector("#f-crossed").addEventListener("change", (e) => { filter.crossed = e.target.value; filter.exactCrossed = ""; renderSecretDetail(); });
    det.querySelector("#f-exact").addEventListener("change", (e) => { filter.exactCrossed = e.target.value.trim(); renderSecretDetail(); });
    det.querySelector("#f-sort").addEventListener("change", (e) => { filter.sort = e.target.value; renderSecretDetail(); });
    const clr = det.querySelector("#f-clear");
    if (clr) clr.addEventListener("click", () => { Object.assign(filter, { list: "", per: "", writer: "", effort: "", crossed: "", exactCrossed: "" }); renderSecretDetail(); });
    det.querySelectorAll("[data-drill-w]").forEach((b) => b.addEventListener("click", () => {
      filter.writer = b.dataset.drillW;
      if (b.dataset.drillE) filter.effort = b.dataset.drillE;
      renderSecretDetail();
      const box = det.querySelector("#messages");
      if (box) box.scrollIntoView({ block: "start" });
    }));
    const more = det.querySelector("#msg-more");
    if (more) more.addEventListener("click", () => { filter.shown += 25; renderSecretDetail(); });

    det.querySelectorAll(".msg-row").forEach((el) => {
      const fill = () => {
        if (el.dataset.done) return; el.dataset.done = "1";
        const m = msgs[Number(el.dataset.mi)];
        const rs = (readsByMsg.get(m._idx) || []).sort((a, b) => (b.score ?? -1) - (a.score ?? -1));
        renderMessageBody(el.querySelector(".body"), G, m, rs, core, (p) => store.getTrace(G.id, p), vocabs);
      };
      if (el.open) fill();
      el.addEventListener("toggle", () => { if (el.open) fill(); });
    });

    if (targetMsg && !renderSecretDetail.scrolled) {
      renderSecretDetail.scrolled = true;
      if (det.querySelector(".msg-row[open]")) det.querySelector("#messages").scrollIntoView({ block: "start" });
    }
  }

  renderSecretDetail();
}
