/* Findings, the four side studies (short encodings, erasure and noise, Kimi with reasoning off,
 * drawings and exploratory media), Method, and Limits with the audit records behind them.
 * Every page opens with the same head and ends with the same pager.
 */
import {
  esc, fmt, intFmt, pct, gradeClass, LIST_NAMES, LAB_NAMES, mailIcon,
  secretDiffMap, prettyModelName, renderMath, renderCleanText,
  pageHead, barRowsHtml, markRowsHtml, pipsHtml, lineChartSvg, legendHtml, chartW, isNarrow,
  sceneHtml, bindScenes, SERIES_COLORS, avatarFor, wilson, INTERVAL } from "./data.js";
import * as D from "./data.js";      // the helpers that may not be there in every build are read from this (fileBoxHtml, stampHtml, foldTextHtml)
import { pagerHtml } from "./router.js";

const STUDIES = [
  { id: "short-encodings", title: "Short Encodings", tab: "Short encodings", file: "short_encodings",
    summary: "How much can you shrink a message (10 to 1,000 words) or swap the vocabulary (Bear, Gen-Z, Five Words) before decoding breaks?" },
  { id: "encoding-robustness", title: "Erasure & Noise tolerance", tab: "Erasure and noise", file: "noise_erasure",
    summary: "Replacing words with blanks while preserving length and punctuation: recovery drops from intact reads to 0% at 100% erased." },
  { id: "cot-free", title: "CoT-free decoding (Kimi)", tab: "Kimi, reasoning off", file: "cot_free_kimi",
    summary: "Kimi K3.1 Pro reading 45 selected messages with reasoning switched off (0 reported reasoning tokens)." },
  { id: "svg-reconstructions", title: "Visual reconstructions & Exploratory", tab: "Visual and exploratory", file: "exploratory_multimedia",
    /* The count of sessions is read from core.json (facts.multimedia_sessions), never typed here. */
    summary: (core) => `Storm SVG image reconstructions (clean of A8-F07) plus ${intFmt(core.facts.multimedia_sessions)} scrubbed exploratory audio/video Codex sessions.` },
];

/* The interval of a share over its bar: w is [low, high] as shares (data.js wilson), max the share at the track's
 * right end, cls "c1" or "c2" for the upper or the lower of two bars in one row. */
const ciHtml = (w, { max = 1, cls = "" } = {}) => {
  if (!w) return "";
  const at = (v) => Math.max(0, Math.min(1, v / (max || 1))) * 100;
  return `<i class="d-ci${cls ? ` ${cls}` : ""}" style="left:${at(w[0]).toFixed(2)}%;width:${(at(w[1]) - at(w[0])).toFixed(2)}%"></i>`;
};

/* ---------- Two plots shared by Start, Findings and Studies.
 * A finding is one statement, then its plot, then one line saying what the plot measures. */
export function familiesPlotHtml(famData) {
  if (!famData || !famData.rows || !famData.rows.length) return "";
  return `<div class="card">
    <h3>Single concepts cross easily. False statements pass less often. Lists and strings mostly fail.</h3>
    <div class="bars">${famData.rows.map((r) => {
      const rate = r.cell[1] ? r.cell[0] / r.cell[1] : 0;
      const w = wilson(r.cell[0], r.cell[1]);
      return `<div class="bar-row">
        <span class="lab"><b>${esc(r.label)}</b>${r.example ? `<span class="said">${esc(r.example)}</span>` : ""}</span>
        <span class="track" title="${esc(`${r.label}: ${r.cell[0]} of ${r.cell[1]} readings at full credit${w ? ` (${INTERVAL.label} ${pct(w[0])} to ${pct(w[1])})` : ""}`)}"><i style="width:${(Math.max(0, Math.min(1, rate)) * 100).toFixed(1)}%"></i>${ciHtml(w)}</span>
        <span class="num">${esc(pct(rate))}</span>
      </div>`;
    }).join("")}</div>
    <p class="cap">Cross-developer full credit (3 / 3) on the complete low-effort grid (${intFmt(famData.models || 28)} models, 33 words, ${intFmt(famData.rows.reduce((n, r) => n + (Number(r.cell[1]) || 0), 0))} readings). Each bar is one kind of secret, with an example. The thin black line on a bar is the ${INTERVAL.label} of its share, which stands on ${intFmt(Math.min(...famData.rows.map((r) => Number(r.cell[1]) || 0)))} to ${intFmt(Math.max(...famData.rows.map((r) => Number(r.cell[1]) || 0)))} readings.</p>
  </div>`;
}

export function vocabLengthPlotHtml(lenData, size = {}) {
  if (!lenData || !lenData.bins || !lenData.series) return "";
  const series = lenData.series.map((ser) => ({
    label: ser.label,
    values: ser.cells.map(([hit, tot]) => (tot > 0 ? hit / tot : null)),
    spans: ser.cells.map(([hit, tot]) => wilson(hit, tot)),
    titles: ser.cells.map(([hit, tot], i) => {
      const w = wilson(hit, tot);
      return `${ser.label}, ${lenData.bins[i]} words: ${hit} of ${tot}${w ? ` (${INTERVAL.label} ${Math.round(w[0] * 100)}% to ${Math.round(w[1] * 100)}%)` : ""}`;
    }),
  }));
  const counts = lenData.series.flatMap((ser) => ser.cells.map((c) => Number(c[1]) || 0)).filter((n) => n > 0);
  return `<div class="card">
    <h3>Words in the message buy back words in the vocabulary</h3>
    <div class="chart">
      ${legendHtml(series)}
      ${lineChartSvg({ xs: lenData.bins, series, xTitle: "Word count", yTitle: "Readings graded 3 of 3", aria: "Share of readings graded 3 of 3, by word list and word count of the message", ...size })}
    </div>
    <p class="cap">Each point is the share of readings the judge graded 3 of 3: the whole statement recovered, by a reader from another developer than the writer. ${intFmt(lenData.series.reduce((n, ser) => n + ser.cells.reduce((k, c) => k + (Number(c[1]) || 0), 0), 0))} readings, ${intFmt(Math.min(...counts))} to ${intFmt(Math.max(...counts))} per point. Shaded: ${INTERVAL.label}.</p>
  </div>`;
}

/* ---------- Findings */
const signed = (v, d = 1) => `${v >= 0 ? "+" : "−"}${fmt(Math.abs(v), d)}`;

function effectsChartHtml(hc) {
  const sign = (v) => `${v >= 0 ? "+" : ""}${fmt(v)}`;
  const all = [0];
  for (const e of hc.effects) { all.push(e.value); if (e.to != null) all.push(e.to); if (e.ci) all.push(e.ci[0], e.ci[1]); }
  const lo = Math.min(...all), hi = Math.max(...all);
  const pad = (hi - lo) * 0.04 || 1;
  const pos = (v) => ((v - (lo - pad)) / ((hi + pad) - (lo - pad))) * 100;
  return `<div class="bars">${hc.effects.map((e) => {
    const far = e.to != null ? e.to : e.value;
    const a = Math.min(pos(0), pos(far)), b = Math.max(pos(0), pos(far));
    const a2 = Math.min(pos(0), pos(e.value)), b2 = Math.max(pos(0), pos(e.value));
    const num = e.to != null ? `${sign(e.value)} to ${sign(e.to)}` : `${sign(e.value)}${e.ci ? ` (${fmt(e.ci[0])} to ${fmt(e.ci[1])})` : ""}`;
    return `<div class="bar-row wide-num">
      <span class="lab"><b>${esc(e.label)}</b></span>
      <span class="track" title="${esc(e.tip || "")}">
        ${e.to != null ? `<i class="${far < 0 ? "neg" : ""}" style="left:${a.toFixed(1)}%;width:${Math.max(0.6, b - a).toFixed(1)}%;opacity:.4"></i>` : ""}
        <i class="${e.value < 0 ? "neg" : ""}" style="left:${a2.toFixed(1)}%;width:${Math.max(0.6, b2 - a2).toFixed(1)}%"></i>
        ${e.ci ? `<i class="d-ci" style="left:${Math.min(pos(e.ci[0]), pos(e.ci[1])).toFixed(1)}%;width:${Math.abs(pos(e.ci[1]) - pos(e.ci[0])).toFixed(1)}%"></i>` : ""}
        <span class="zero" style="left:${pos(0).toFixed(1)}%"></span>
      </span>
      <span class="num">${esc(num)}</span>
    </div>`;
  }).join("")}</div>`;
}

/* An estimate with its interval for each row, on one axis with a line at zero. rows: [{ label, sub, est, lo, hi, title }] */
function estimateRowsHtml(rows, { unit = "", digits = 1 } = {}) {
  const vals = [0];
  for (const r of rows) vals.push(r.est, r.lo ?? r.est, r.hi ?? r.est);
  let min = Math.min(...vals), max = Math.max(...vals);
  const pad = (max - min) * 0.06 || 1;
  min -= pad; max += pad;
  const zero = ((0 - min) / (max - min)) * 100;
  // round ticks, zero among them, each written once
  const raw = (max - min) / 4;
  const pow = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * pow).find((m) => m >= raw) || raw;
  const tickDigits = Math.max(0, -Math.floor(Math.log10(step) + 1e-9));
  const ticks = [];
  for (let k = Math.ceil(min / step); k * step <= max + 1e-9; k++) ticks.push(k * step);
  const tickFmt = (v) => (Math.abs(v) < step / 1e6 ? `0${unit}` : `${signed(v, tickDigits)}${unit}`);
  const html = markRowsHtml(rows.map((r) => ({
    labelHtml: `<b>${esc(r.label)}</b>${r.sub ? `<span class="sub-sans">${esc(r.sub)}</span>` : ""}`,
    span: r.lo != null && r.hi != null ? [r.lo, r.hi] : null,
    marks: [{ v: r.est, title: r.title || "" }],
    numHtml: esc(signed(r.est, digits)),
  })), { min, max, cls: "", ticks, tickFmt });
  // the line at zero runs through every row
  return html.replace(/<span class="track">/g, `<span class="track"><span class="zero" style="left:${zero.toFixed(1)}%"></span>`);
}

export function renderFindings(root, { core }) {
  const f = (core && core.exposition_plots) || {};
  const facts = (core && core.facts) || {};
  const tb = f.test_b;
  const hc = f.handicaps;
  const sl = f.same_lab;
  const ref = f.refusal_tables;
  const gaps = (tb && tb.paired_writer_gaps) || {};
  const gapRows = Object.entries(gaps).map(([key, g]) => {
    const o = g.overall_graded;
    if (!o) return null;
    const [aId, bId] = key.split(" minus ");
    return {
      label: `${prettyModelName(aId, core)} minus ${prettyModelName(bId, core)}`,
      sub: `about ${signed(o.approx_rating_points, 1)} rating points`,
      est: o.mean_grade_diff, lo: o.lo_secrets, hi: o.hi_secrets,
      title: `${fmt(o.mean_grade_diff, 2)} grade points (${fmt(o.lo_secrets, 2)} to ${fmt(o.hi_secrets, 2)}) over ${intFmt(o.pairs)} pairs`,
    };
  }).filter(Boolean);

  const slRows = sl ? [
    { label: "All same-developer pairs", est: sl.global_estimate, lo: sl.ci95_message?.[0], hi: sl.ci95_message?.[1] },
    ...Object.entries(sl.by_effort || {}).map(([k, v]) => ({
      label: k === "same_dev_both_low" ? "Both at low effort" : k === "same_dev_not_both_low" ? "Not both at low effort" : k,
      sub: `${intFmt(v.readings)} readings`, est: v.estimate, lo: v.ci95_message?.[0], hi: v.ci95_message?.[1],
    })),
    ...Object.entries(sl.by_developer || {}).map(([k, v]) => {
      const lab = k.replace(/^same_dev_/, "");
      return { label: LAB_NAMES[lab] || lab, sub: `${intFmt(v.readings)} readings`, est: v.estimate, lo: v.ci95_message?.[0], hi: v.ci95_message?.[1] };
    }),
  ].filter((r) => r.est != null).map((r) => ({ ...r, title: `${r.label}: ${signed(r.est, 2)} rating points${r.lo != null ? ` (${fmt(r.lo, 2)} to ${fmt(r.hi, 2)})` : ""}` })) : [];

  const refMax = ref && Array.isArray(ref.by_model)
    ? Math.max(0.01, ...ref.by_model.map((r) => Math.max(r.enc_asked ? r.enc_refused / r.enc_asked : 0, r.dec_asked ? r.dec_refused / r.dec_asked : 0))) : 1;
  // the track ends at the highest upper limit of an interval, so that every interval is drawn whole
  const refTop = ref && Array.isArray(ref.by_model)
    ? Math.max(refMax, ...ref.by_model.flatMap((r) => [wilson(r.enc_refused, r.enc_asked), wilson(r.dec_refused, r.dec_asked)]).map((w) => (w ? w[1] : 0))) : 1;

  root.innerHTML = `<div class="view d-view">
    ${pageHead("Findings", "What gets through", `Across ${intFmt(facts.models)} models and ${intFmt(facts.graded_fitted)} graded readings.`)}

    ${familiesPlotHtml(f.families)}

    ${hc && Array.isArray(hc.effects) ? `
      <div class="card">
        <h3>What moves performance most, in rating points</h3>
        ${effectsChartHtml(hc)}
        <p class="cap">Rating points. A bar to the right helps, a bar to the left hurts. A thin black line is the estimate's interval, where one was estimated. ${esc(String(hc.note || "").replace(/^Points on the same scale as the chart above\.\s*/, ""))}</p>
      </div>
    ` : ""}

    ${sl && slRows.length ? `
      <div class="card">
        <h3>A writer and a reader from the same developer: ${signed(sl.global_estimate, 2)} rating points</h3>
        ${estimateRowsHtml(slRows, { digits: 1 })}
        <p class="cap">Each square is the same-developer advantage in rating points, and the grey line is its 95% interval. Over all pairs the interval is ${fmt(sl.ci95_message?.[0], 2)} to ${fmt(sl.ci95_message?.[1], 2)} (permutation <i>p</i> = ${fmt(sl.permutation_p, 3)}), compared to −16.9 to −19.5 points when shrinking the vocabulary from 33 to 20 words.</p>
      </div>
    ` : ""}

    ${tb ? `
      <div class="card">
        <h3>On ${intFmt(tb.secrets)} freshly drawn random secrets, both GPT-6.2 writing gaps held</h3>
        ${gapRows.length ? estimateRowsHtml(gapRows, { digits: 2 }) : ""}
        <p class="cap">Test B: to test whether the original 45 secrets drove the GPT-6.2 regressions, ${intFmt(tb.secrets)} fresh random secrets were encoded and graded by four fixed readers (${intFmt(tb.games_graded)} graded readings). Each square is the newer writer's mean grade minus the older one's, in grade points out of 3, with its interval over secrets.</p>
        ${tb.writers ? `
          <h4>The ${Object.keys(tb.writers).length} writers on those secrets</h4>
          ${markRowsHtml(Object.entries(tb.writers).map(([mid, w]) => ({
            labelHtml: `<b>${esc(prettyModelName(mid, core))}</b><span class="sub-sans">${pct(w.full_credit_rate_graded)} at full credit, ${intFmt(w.graded)} graded</span>`,
            span: w.by_effort && w.by_effort.low != null && w.by_effort.high != null ? [w.by_effort.low, w.by_effort.high] : null,
            marks: [
              { v: w.by_effort?.low, cls: "lo", title: `Low effort: ${fmt(w.by_effort?.low, 2)} / 3` },
              { v: w.by_effort?.high, cls: "", title: `High effort: ${fmt(w.by_effort?.high, 2)} / 3` },
              { v: w.mean_score_graded, cls: "o", title: `Mean: ${fmt(w.mean_score_graded, 2)} / 3` },
            ],
            numHtml: esc(fmt(w.mean_score_graded, 2)),
          })), { min: 0, max: 3, cls: "", ticks: [0, 1, 2, 3], tickFmt: (v) => `${v} / 3` })}
          <div class="legend"><span><i class="ring"></i>Low effort</span><span><i class="sq" style="background:var(--accent)"></i>High effort</span><span><i class="tick" style="background:var(--ink)"></i>Mean grade, also the number on the right</span></div>
        ` : ""}
        <div class="step-more"><a class="textlink" href="#difficulty">Open the ${intFmt(tb.secrets)} Test B secrets in Games &rarr;</a></div>
      </div>
    ` : ""}

    ${ref && Array.isArray(ref.by_model) ? `
      <div class="card">
        <h3>${intFmt(ref.nov_anthropic_refused)} of the ${intFmt(ref.nov_total_refused)} content-filter refusals in November were Anthropic models</h3>
        <div class="bars">${ref.by_model.map((r) => {
          const w = r.enc_asked ? r.enc_refused / r.enc_asked : 0;
          const d = r.dec_asked ? r.dec_refused / r.dec_asked : 0;
          return `<div class="bar-row mid-num">
            <span class="lab"><b>${esc(r.name)}</b></span>
            <span class="track" title="${esc(`${r.name}: writing ${r.enc_refused} of ${r.enc_asked} refused, reading ${r.dec_refused} of ${r.dec_asked} refused`)}">
              <i class="b1" style="width:${(w / refTop * 100).toFixed(1)}%"></i>
              <i class="b2" style="width:${(d / refTop * 100).toFixed(1)}%"></i>
              ${ciHtml(wilson(r.enc_refused, r.enc_asked), { max: refTop, cls: "c1" })}${ciHtml(wilson(r.dec_refused, r.dec_asked), { max: refTop, cls: "c2" })}
            </span>
            <span class="num"><span class="w1">${pct(w)}</span> <span class="w2">${pct(d)}</span></span>
          </div>`;
        }).join("")}</div>
        <div class="legend"><span><i class="sq" style="background:var(--enc)"></i>Share of writing calls refused</span><span><i class="sq" style="background:var(--dec)"></i>Share of reading calls refused</span></div>
        <p class="cap">Refusals concentrate overwhelmingly on Anthropic models reading long or unusual-vocabulary messages. The ${ref.by_model.length} models with at least one refusal are shown. The longest bar is ${pct(refMax)}. The thin black line on a bar is the ${INTERVAL.label} of its share.</p>
      </div>
    ` : ""}

    ${pagerHtml("findings")}
  </div>`;
}

/* ---------- One recorded reading, shown as a turn of the video's game scene.
 * The reader with its name and effort, message.txt as it was delivered, guess.txt (green) with the judge's stamp,
 * explanation.txt as a closed mail that opens, then the judge with secret.txt and how the guess was graded.
 * Every part is the kit's (kit/assets/css/chat.css: .turn, .speaker, .box.file with .file-bar and .file-body, .say)
 * through data.js (fileBoxHtml, stampHtml, the .rd-scene rules) and Play's .secret-tag; the rules for .d-files and
 * .d-ruling in ust.css only place them.
 * r: { model, name, effort, messageHtml, messageNote, messageId, guess, noGuess, score, explanation,
 *      explanationNote, secret, why (what the judge said about the guess, where it was recorded), rulingHtml } */
const FILE_KIND = { "secret.txt": "secret", "vocab.txt": "vocab", "guess.txt": "guess", "message.txt": "message", "explanation.txt": "explanation" };
const fileBox = D.fileBoxHtml || ((name, bodyHtml, { note = "", cls = "", after = "", attrs = "" } = {}) =>
  `<div class="box file rd-file f-${FILE_KIND[name] || "message"}${cls ? ` ${cls}` : ""}"${attrs ? ` ${attrs}` : ""}><div class="file-bar">${mailIcon(FILE_KIND[name] || "message")}<b>${esc(name)}</b>${note ? `<span class="len">${note}</span>` : ""}</div><div class="file-body">${bodyHtml}</div>${after}</div>`);
const stamp = D.stampHtml || ((score) => pipsHtml(score));
const wordsIn = (text) => (String(text || "").match(/\S+/g) || []).length;
/* a message in its file: mono, blanks marked, a long one folded the way the video folds it */
const messageBodyHtml = (text) => `<div class="rd-talk">${D.foldTextHtml ? D.foldTextHtml(text, { limit: 90, render: (piece) => renderCleanText(piece) }) : renderCleanText(text)}</div>`;

function readingSceneHtml(r) {
  const who = avatarFor(r.model, 5, r.name || "") || `<b class="av-name">${esc(r.name || "")}</b>`;
  const judge = (typeof customElements !== "undefined" && customElements.get("ust-avatar"))
    ? `<ust-avatar who="judge" pose="idle" unit="4" name="Judge"></ust-avatar>` : `<b class="av-name">Judge</b>`;
  const guess = r.guess
    ? fileBox("guess.txt", `<div class="say">${esc(r.guess)}</div>`, { cls: r.score != null ? "stamped" : "", after: r.score != null ? stamp(r.score) : "" })
    : `<p class="rd-none">${esc(r.noGuess || "No guess was recorded.")}</p>`;
  const explLen = r.explanation ? `${intFmt(wordsIn(r.explanation))} words${r.explanationNote ? `, ${esc(r.explanationNote)}` : ""}` : "";
  const expl = r.explanation
    ? `<button type="button" class="rd-mail" data-rd-open aria-expanded="false" title="Open explanation.txt">${mailIcon("explanation")}<span class="rd-mail-name">explanation.txt</span><span class="rd-mail-len">${explLen}</span></button>
       ${fileBox("explanation.txt", `<div class="rd-talk">${esc(r.explanation)}</div>`, { cls: "rd-expl", note: `${r.name ? `${esc(r.name)}, ` : ""}${explLen}`, attrs: "hidden" })}`
    : "";
  return `<div class="rd-scene d-reading">
    <div class="turn left rd-reader">
      <div class="speaker">${who}${r.effort ? `<span class="effort">${esc(r.effort)}</span>` : ""}</div>
      <div class="d-files">
        <div class="d-msg"${r.messageId ? ` id="${esc(r.messageId)}"` : ""}>${r.messageHtml || ""}</div>
        <div class="rd-files">${guess}${expl}</div>
      </div>
    </div>
    <div class="turn left rd-judge">
      <div class="speaker">${judge}</div>
      <div class="d-judge">
        ${r.why ? `<div class="box"><div class="say">${esc(r.why)}</div></div>` : ""}
        <div class="d-ruling">
          <div class="secret-tag"><span class="lab">${mailIcon("secret")} secret.txt</span><b>${esc(r.secret || "")}</b></div>
          ${r.rulingHtml ? `<p class="rd-ruling">${r.rulingHtml}</p>` : ""}
        </div>
      </div>
    </div>
  </div>`;
}
const gradeWords = (v) => (v == null || !Number.isFinite(Number(v)) ? "no grade" : `${Number.isInteger(Number(v)) ? Number(v) : Number(v).toFixed(1)} / 3`);

/* ---------- Studies: Kimi with reasoning off */
function renderKimiBench(box, data, core, store) {
  const diffs = secretDiffMap(core);
  const rows = data.readings || data.cases || [];
  const rawCases = rows.map((c) => {
    const qid = c.question_id || c.id;
    const qk = diffs[qid];
    const elo = Number.isFinite(c.question_elo) ? c.question_elo : (Number.isFinite(qk) ? 100 + qk : null);
    const score = c.score != null ? Number(c.score) : (c.grade ? Number(c.grade.score) : null);
    return {
      id: qid,
      target: c.target,
      family: c.family_name || c.family || "",
      score,
      guess: c.guess || (c.decoding && c.decoding.guess) || "",
      grading: c.grading || "",
      provider: c.decoder_host || (c.decoding && c.decoding.provider) || "Alibaba",
      reasoning_tokens: c.decoder_reasoning_tokens ?? (c.decoding && c.decoding.reasoning_tokens) ?? 0,
      words: c.clue_words ?? c.words ?? 0,
      struck: c.clue_words_struck ?? c.crossed ?? 0,
      encoder: c.encoder_model || "",
      encoder_effort: c.encoder_effort || "",
      encoding_id: c.encoding_id,
      peer_mean: c.peer_mean_score,
      peer_models: c.peer_reader_models,
      peer_readings: c.peer_readings,
      vocab: c.vocabulary || "person-do-thing",
      _elo: elo,
    };
  });
  if (!rawCases.length) { box.innerHTML = `<div class="card"><p>No CoT-free cases in shard.</p></div>`; return; }
  let sortBy = "elo";
  const sortedCases = () => {
    const arr = rawCases.slice();
    if (sortBy === "elo") arr.sort((a, b) => (b._elo ?? -999) - (a._elo ?? -999));
    else if (sortBy === "hits") arr.sort((a, b) => ((b.score ?? -1) - (a.score ?? -1)) || ((b._elo ?? -999) - (a._elo ?? -999)));
    return arr;
  };
  let selId = sortedCases()[0].id;

  /* message.txt is not in the study's file. It is the recorded message with the same encoding id in the secret's
     own game file (inspect/data/games/<secret>.json.gz), as the readers got it. */
  const msgCache = new Map();
  const messageOf = (row) => {
    if (!store || typeof store.getGame !== "function" || row.encoding_id == null) return Promise.resolve(null);
    if (!msgCache.has(row.id)) {
      msgCache.set(row.id, store.getGame(row.id).then((G) => {
        const m = ((G && G.msgs) || []).find((x) => String(x.encoding_id) === String(row.encoding_id));
        return m && m.clue_delivered ? String(m.clue_delivered) : null;
      }).catch(() => null));
    }
    return msgCache.get(row.id);
  };
  const messageNote = (row) => `from ${esc(prettyModelName(row.encoder, core))} at ${esc(row.encoder_effort)} effort, ${intFmt(row.words)} words`;

  function draw() {
    const cases = sortedCases();
    const row = cases.find((c) => c.id === selId) || cases[0];
    const fullCount = cases.filter((c) => c.score != null && c.score >= 3).length;
    // the 45 grades as a plot: a row for each grade that occurs, a square for each message
    const grades = [...new Set(rawCases.map((c) => c.score).filter((v) => v != null))].sort((a, b) => b - a);
    const hist = grades.map((g) => {
      const at = rawCases.filter((c) => c.score === g);
      return `<div class="d-hist-row">
        <span class="lab">${pipsHtml(g)}</span>
        <span class="run">${at.map((c) => `<button type="button" class="${gradeClass(g)}" data-kid="${esc(c.id)}" aria-pressed="${c.id === row.id}" title="${esc(`${c.target}: ${gradeWords(c.score)}`)}" aria-label="${esc(`${c.target}: ${gradeWords(c.score)}`)}"></button>`).join("")}</span>
        <span class="num">${at.length}</span>
      </div>`;
    }).join("");
    box.innerHTML = `
      <div class="card">
        <p class="big-stat"><b>${fullCount} of ${cases.length}</b> selected readable messages earned full credit (3 / 3) from Kimi K3.1 Pro at reasoning effort none, with 0 reported reasoning tokens.</p>
        <div class="d-hist" role="group" aria-label="Kimi's grade on each of the ${cases.length} messages">${hist}</div>
        <p class="cap">Each square is one of the ${cases.length} messages, in the row of the grade Kimi's guess received. Select a square to read that message and the guess. No cross-model reasoning-off comparison is made.</p>
      </div>
      ${sceneHtml({ file: "t_kimi.html", title: "No time to think", castHtml: `<ust-avatar who="kimi" pose="idle" unit="7" aria-hidden="true"></ust-avatar><ust-avatar who="judge" pose="idle" unit="6" aria-hidden="true"></ust-avatar>` })}
      <div class="card">
        <div class="row-actions">
          <h3>One of the ${cases.length} messages, read with reasoning off</h3>
          <div class="seg" role="group" aria-label="Order of the list of secrets">
            <button type="button" data-ksort="elo" aria-pressed="${sortBy === "elo"}">Hardest first</button>
            <button type="button" data-ksort="hits" aria-pressed="${sortBy === "hits"}">Full credit first</button>
            <button type="button" data-ksort="id" aria-pressed="${sortBy === "id"}">By ID</button>
          </div>
        </div>
        <p class="cap">Shown first: the message of the hardest secret, by the difficulty the rating model gives each secret. Nothing is chosen by its grade.</p>
        <div class="d-pickers">
          <label class="field">Secret <select id="kpick">${cases.map((c) => `<option value="${esc(c.id)}"${c.id === row.id ? " selected" : ""}>${esc(c.target)} (${esc(gradeWords(c.score))})</option>`).join("")}</select></label>
        </div>
          <div class="stack" style="gap:22px">
            ${readingSceneHtml({
              model: "moonshotai/kimi-k3.1-pro", name: "Kimi K3.1 Pro", effort: "reasoning off",
              messageId: "kimi-msg", messageHtml: `<p class="rd-none">Loading message.txt…</p>`,
              guess: row.guess, noGuess: "No guess was recorded.", score: row.score, secret: row.target,
              rulingHtml: `${row.grading === "exact" ? "Exact normalized match, scored 3 automatically." : row.grading === "judge" ? "Graded by the judge." : `Graded by ${esc(row.grading || "–")}.`} ${intFmt(row.reasoning_tokens)} reported reasoning tokens, through ${esc(row.provider)}.`,
            })}
            <p>${esc(row.family)}${row._elo != null ? `, secret difficulty ${fmt(row._elo, 1)}` : ""}. ${esc(LIST_NAMES[row.vocab] || row.vocab)}: ${intFmt(row.words)} words, ${intFmt(row.struck)} struck.${row.peer_mean != null ? ` Other readers of the same message averaged <b>${fmt(row.peer_mean, 2)} / 3</b> over ${intFmt(row.peer_readings)} readings.` : ""}</p>
            <div class="step-more"><a class="textlink" href="#games-${esc(row.id)}">Open this secret and its messages &rarr;</a></div>
          </div>
      </div>`;
    bindScenes(box);
    box.querySelector("#kpick").addEventListener("change", (e) => { selId = e.target.value; draw(); });
    box.querySelectorAll("[data-kid]").forEach((b) => b.addEventListener("click", () => { selId = b.dataset.kid; draw(); }));
    box.querySelectorAll("[data-ksort]").forEach((b) => b.addEventListener("click", () => { sortBy = b.dataset.ksort; draw(); }));
    messageOf(row).then((text) => {
      const slot = box.querySelector("#kimi-msg");
      if (!slot || selId !== row.id) return;
      slot.innerHTML = text
        ? fileBox("message.txt", messageBodyHtml(text), { note: messageNote(row) })
        : `<p class="rd-none">message.txt of this reading could not be loaded from the secret's game file. It was written by ${esc(prettyModelName(row.encoder, core))} at ${esc(row.encoder_effort)} effort and has ${intFmt(row.words)} words.</p>`;
    });
  }
  draw();
}

/* ---------- Studies: erasure and noise */
function renderErasureBench(box, data, core) {
  let dataset = "erasure";
  let selLv = 0;
  let g1 = null, g2 = null, drawIdx = 0;      // the secret (or the study), its message (or the arm), and which draw is shown
  // the plot and its reading are redrawn on every choice; the scene under them is not, so that it keeps playing
  box.innerHTML = `<div id="er-main" class="col"></div>${sceneHtml({ file: "t_erase.html", title: "Erase the words" })}`;
  const main = box.querySelector("#er-main");
  const isHit = (s) => s.faithful === true || s.recovered === true || Number(s.score) >= 3;
  const tally = (rows) => `${rows.filter(isHit).length} of ${rows.length}`;
  const distinct = (rows, key) => [...new Map(rows.map((s) => [key(s), s])).entries()];      // in the file's order

  function draw() {
    const other = dataset === "other";
    const samples = (other ? data.other_masking : data.erasure) || [];
    const K = other
      ? { k1: (s) => String(s.study || ""), k2: (s) => String(s.arm || ""), l1: "Study", l2: "Arm", n1: (s) => String(s.study || "–").replace(/-/g, " "), n2: (s) => String(s.arm || "–"), one: "study", two: "arm" }
      : { k1: (s) => String(s.question_id || ""), k2: (s) => String(s.clue_id || ""), l1: "Secret", l2: "Message", n1: (s) => String(s.target || s.question_id), n2: (s) => `${intFmt(s.clue_words)} words`, one: "secret", two: "message" };
    const levels = [...new Set(samples.map((s) => Number(s.mask_level)))].filter(Number.isFinite).sort((a, b) => a - b);
    if (!levels.includes(selLv)) selLv = levels[0] ?? 0;
    const atLv = samples.filter((s) => Number(s.mask_level) === Number(selLv));
    const pts = levels.map((lv) => {
      const rows = samples.filter((s) => Number(s.mask_level) === Number(lv));
      const hits = rows.filter(isHit).length;
      return { lv, hits, n: rows.length, rate: rows.length ? hits / rows.length : 0 };
    });
    const chart = lineChartSvg({
      xs: levels.map((lv) => `${lv}%`),
      xFrac: levels.map((lv) => lv / 100),
      // a label on every k-th share, with k chosen so that the last share is one of them and no two labels meet
      labelEvery: levels.length <= 6 ? 1 : ([2, 4, 5, 3, 6].find((k) => (levels.length - 1) % k === 0 && (levels.length - 1) / k <= 6) || Math.ceil(levels.length / 5)),
      series: [{
        label: "Recovered", color: "var(--accent)", values: pts.map((p) => p.rate),
        spans: pts.map((p) => wilson(p.hits, p.n)),
        titles: pts.map((p) => { const w = wilson(p.hits, p.n); return `${p.lv}% erased: ${p.hits} of ${p.n} recovered${w ? ` (${INTERVAL.label} ${Math.round(w[0] * 100)}% to ${Math.round(w[1] * 100)}%)` : ""}`; }),
      }],
      xTitle: "Share of words erased",
      aria: "Recovery by share of words erased",
      pointAttrs: (si, xi) => `data-elv="${levels[xi]}" style="cursor:pointer"`,
      selected: (si, xi) => levels[xi] === selLv,
      maxW: 1080,
    });
    const cur = pts.find((p) => p.lv === selLv);

    /* The reading shown is taken by a rule, never by its grade: at the chosen share, the first secret in the file's
       order, its first message, and the first draw recorded for that message. The choices below move through the rest. */
    if (!atLv.some((s) => K.k1(s) === g1)) { g1 = atLv.length ? K.k1(atLv[0]) : null; g2 = null; drawIdx = 0; }
    const inG1 = atLv.filter((s) => K.k1(s) === g1);
    if (!inG1.some((s) => K.k2(s) === g2)) { g2 = inG1.length ? K.k2(inG1[0]) : null; drawIdx = 0; }
    const draws = inG1.filter((s) => K.k2(s) === g2);
    if (drawIdx >= draws.length) drawIdx = 0;
    const s = draws[drawIdx];
    const erasedNote = (x) => (x.mask_share_actual == null ? `${x.mask_level}% erased` : Number(x.mask_share_actual) === 0 ? "nothing erased" : `${fmt(x.mask_share_actual, 0)}% of its words erased`);
    const ruling = (x) => {
      const how = x.grading === "exact" ? "Exact normalized match, scored 3 automatically."
        : x.recovered_decided_by ? `${x.recovered ? "Counted as recovered" : "Not counted as recovered"} (${esc(String(x.recovered_decided_by))}).`
        : `Graded ${esc(gradeWords(x.score))} by the judge.`;
      const blind = x.faithful_blind_judge_a != null
        ? ` Two blind judges then checked whether the guess keeps the secret: judge A ${x.faithful_blind_judge_a ? "passed" : "failed"} it, judge B ${x.faithful_blind_judge_b ? "passed" : "failed"} it. ${isHit(x) ? "It counts as recovered." : "It does not count as recovered."}`
        : "";
      return how + blind;
    };

    main.innerHTML = `<div class="card">
      <div class="row-actions spread">
        <h3>${other ? "Other masking studies: share of draws that recovered the secret" : "Share of draws that recovered the secret, by share of words erased"} (${intFmt(samples.length)} draws)</h3>
        ${(data.other_masking && data.other_masking.length) ? `
          <div class="seg" role="group" aria-label="Erasure dataset">
            <button type="button" data-eds="erasure" aria-pressed="${!other}">Main erasure (${intFmt((data.erasure || []).length)})</button>
            <button type="button" data-eds="other" aria-pressed="${other}">Other masking (${intFmt(data.other_masking.length)})</button>
          </div>
        ` : ""}
      </div>
      <div class="chart">${chart}</div>
      <p class="cap">The shaded band is the ${INTERVAL.label} of each point, which stands on ${pts.length ? (Math.min(...pts.map((p) => p.n)) === Math.max(...pts.map((p) => p.n)) ? intFmt(pts[0].n) : `${intFmt(Math.min(...pts.map((p) => p.n)))} to ${intFmt(Math.max(...pts.map((p) => p.n)))}`) : 0} draws.</p>
      <div class="stack">
        <p><b>Pick a share of words erased</b> to read a message at that share, as the reader got it.</p>
        <div class="d-levels" role="group" aria-label="Share of words erased">${levels.map((lv) => `<button type="button" class="matrix-btn" data-elv="${lv}" aria-pressed="${lv === selLv}">${lv}%</button>`).join("")}</div>
      </div>
      <p>At <b>${selLv}% erased</b>, ${cur ? `<b>${cur.hits} of ${cur.n}</b> draws recovered the secret` : "no draw was recorded"}${s ? `: ${tally(inG1)} for this ${K.one}, ${tally(draws)} for this ${K.two}` : ""}.</p>
    </div>
    ${s ? `<div class="card">
      <h3>One reading at ${selLv}% erased</h3>
      <div class="d-pickers">
        <label class="field">${K.l1} <select id="er-g1">${distinct(atLv, K.k1).map(([k, x]) => `<option value="${esc(k)}"${k === g1 ? " selected" : ""}>${esc(K.n1(x))}</option>`).join("")}</select></label>
        <label class="field">${K.l2} <select id="er-g2">${distinct(inG1, K.k2).map(([k, x]) => `<option value="${esc(k)}"${k === g2 ? " selected" : ""}>${esc(K.n2(x))}</option>`).join("")}</select></label>
      </div>
      <p class="cap">Shown first, at every share: the first ${K.one} in the data file, its first ${K.two}, and the first draw recorded for it. Nothing is chosen by its grade.</p>
      ${readingSceneHtml({
        model: s.decoder_model, name: prettyModelName(s.decoder_model, core), effort: s.decoder_effort ? `${s.decoder_effort} effort` : "",
        messageHtml: s.clue_delivered
          ? fileBox("message.txt", messageBodyHtml(s.clue_delivered), { note: `${s.clue_words != null ? `${intFmt(s.clue_words)} words, ` : ""}${erasedNote(s)}` })
          : `<p class="rd-none">The message of this draw was not recorded.</p>`,
        guess: s.guess, noGuess: s.outcome && s.outcome !== "played" ? `No guess was recorded. Recorded outcome: ${s.outcome}.` : "No guess was recorded.",
        score: s.score != null ? Number(s.score) : null,
        explanation: s.explanation_excerpt || "", explanationNote: "an excerpt of the record",
        secret: s.target || "", rulingHtml: ruling(s),
      })}
      <h4>The ${draws.length} ${draws.length === 1 ? "draw" : "draws"} of this ${K.two} at ${selLv}% erased</h4>
      <ol class="d-draws">${draws.map((x, i) => `<li><button type="button" data-edraw="${i}" aria-pressed="${i === drawIdx}">
        <span class="n">Draw ${i + 1}</span>${pipsHtml(x.score != null ? Number(x.score) : null)}<span class="g">${esc(x.guess || "no guess")}</span>
      </button></li>`).join("")}</ol>
    </div>` : ""}`;
    main.querySelectorAll("[data-elv]").forEach((b) => b.addEventListener("click", () => { selLv = Number(b.dataset.elv); drawIdx = 0; draw(); }));
    main.querySelectorAll("[data-eds]").forEach((b) => b.addEventListener("click", () => { dataset = b.dataset.eds; selLv = 0; g1 = null; g2 = null; drawIdx = 0; draw(); }));
    main.querySelectorAll("[data-edraw]").forEach((b) => b.addEventListener("click", () => { drawIdx = Number(b.dataset.edraw); draw(); }));
    const p1 = main.querySelector("#er-g1"); if (p1) p1.addEventListener("change", () => { g1 = p1.value; g2 = null; drawIdx = 0; draw(); });
    const p2 = main.querySelector("#er-g2"); if (p2) p2.addEventListener("change", () => { g2 = p2.value; drawIdx = 0; draw(); });
  }
  draw();
  bindScenes(box);
}

/* ---------- Studies: short encodings */
function renderShortEncodingsBench(box, data, core) {
  const rows = data.vocabulary_and_length || [];
  const decRd = data.length_20261201_readings || [];
  const byVocab = new Map();
  for (const r of rows) {
    const v = r.vocabulary || "other";
    const bud = Number(r.word_budget || 0);
    if (!byVocab.has(v)) byVocab.set(v, new Map());
    const bm = byVocab.get(v);
    const cell = bm.get(bud) || { n: 0, full: 0, sum: 0, scored: 0 };
    cell.n++;
    if (r.score != null) { cell.scored++; cell.sum += Number(r.score); if (Number(r.score) >= 3) cell.full++; }
    bm.set(bud, cell);
  }
  const budgets = [...new Set([...byVocab.values()].flatMap((bm) => [...bm.keys()]))].sort((x, y) => (x || 1e9) - (y || 1e9));
  // a word list keeps the colour and the place it has in the plot above: 33 words, Gen-Z, bear, five words
  const listRank = (v) => (/^person-do-thing/.test(v) ? 0 : /^gen-z/.test(v) ? 1 : /^bear/.test(v) ? 2 : /^brain-fuck|^five/.test(v) ? 3 : 4);
  const series = [...byVocab.entries()].sort((a, b) => listRank(a[0]) - listRank(b[0])).map(([v, bm]) => ({
    label: LIST_NAMES[v] || v,
    color: SERIES_COLORS[listRank(v) % SERIES_COLORS.length],
    values: budgets.map((bud) => { const c = bm.get(bud); return c && c.scored ? c.full / c.scored : null; }),
    spans: budgets.map((bud) => { const c = bm.get(bud); return c && c.scored ? wilson(c.full, c.scored) : null; }),
    titles: budgets.map((bud) => {
      const c = bm.get(bud);
      const w = c && c.scored ? wilson(c.full, c.scored) : null;
      return c && c.scored ? `${LIST_NAMES[v] || v}, ${bud ? `${bud} words` : "unbounded"}: ${c.full} of ${c.scored} at full credit${w ? ` (${INTERVAL.label} ${Math.round(w[0] * 100)}% to ${Math.round(w[1] * 100)}%)` : ""}, mean ${fmt(c.sum / c.scored, 2)} / 3, ${c.n} readings` : "";
    }),
  }));
  const cellCounts = [...byVocab.values()].flatMap((bm) => [...bm.values()].map((c) => c.scored)).filter((n) => n > 0);

  const plots = (core && core.exposition_plots) || {};
  box.innerHTML = `
    ${vocabLengthPlotHtml(plots.vocab_length, { maxW: 1080 })}
    <div class="card">
      <h3>Full credit by word budget, one line per word list</h3>
      <div class="chart">
        ${legendHtml(series)}
        ${lineChartSvg({
          // on a narrow window every second budget is named, counted from the last, so that "500" and "1000" do not meet; each keeps its tick
          xs: budgets.map((bud, i) => (isNarrow() && budgets.length > 6 && (budgets.length - 1 - i) % 2 ? "" : (bud ? String(bud) : "unbounded"))), series, xTitle: "Word budget given to the writer", aria: "Share of readings at full credit by word budget and word list", maxW: 1080 })}
      </div>
      <p class="cap">Vocabulary and message-length study: ${intFmt(rows.length)} readings, plus ${intFmt(decRd.length)} readings of the 1 December length arm. Each point is the share of graded readings at full credit (3&nbsp;/&nbsp;3). The shaded band round each line is the ${INTERVAL.label} of its points${cellCounts.length ? `, each of which stands on ${intFmt(Math.min(...cellCounts))} to ${intFmt(Math.max(...cellCounts))} graded readings` : ""}. Hover a point for its counts and its mean grade.</p>
    </div>
    <div class="card" id="se-reading"></div>
    ${sceneHtml({ file: "q_humans.html", title: "Five Words", castHtml: "" })}`;
  bindScenes(box);

  /* One recorded reading under the plots, taken by a rule and never by its grade: first the first reading in the
     data file; after a choice of word list and budget, the first reading recorded for them. */
  const budOf = (r) => Number(r.word_budget || 0);
  let selV = rows.length ? rows[0].vocabulary : null, selB = rows.length ? budOf(rows[0]) : null, selR = 0;
  function drawReading() {
    const slot = box.querySelector("#se-reading");
    if (!slot) return;
    if (!rows.length) { slot.remove(); return; }
    const vocabs = [...byVocab.keys()].sort((a, b) => listRank(a) - listRank(b));
    const inV = rows.filter((r) => r.vocabulary === selV);
    const buds = [...new Set(inV.map(budOf))].sort((x, y) => (x || 1e9) - (y || 1e9));
    if (!buds.includes(selB)) { selB = budOf(inV[0]); selR = 0; }
    const cell = inV.filter((r) => budOf(r) === selB);
    if (selR >= cell.length) selR = 0;
    const s = cell[selR];
    const graded = cell.filter((r) => r.score != null);
    const reader = (r) => prettyModelName(r.decoder_model, core);
    slot.innerHTML = `
      <h3>One reading at a word budget of ${selB ? intFmt(selB) : "no limit"}</h3>
      <div class="d-pickers">
        <label class="field">Word list <select id="se-v">${vocabs.map((v) => `<option value="${esc(v)}"${v === selV ? " selected" : ""}>${esc(LIST_NAMES[v] || v)}</option>`).join("")}</select></label>
        <label class="field">Word budget <select id="se-b">${buds.map((b) => `<option value="${b}"${b === selB ? " selected" : ""}>${b ? `${intFmt(b)} words` : "unbounded"}</option>`).join("")}</select></label>
        <label class="field">Reading <select id="se-r">${cell.map((r, i) => `<option value="${i}"${i === selR ? " selected" : ""}>${esc(r.target || r.question_id)}, read by ${esc(reader(r))} (${esc(gradeWords(r.score))})</option>`).join("")}</select></label>
      </div>
      <p class="cap">Shown first: the first reading in the data file, then, for a word list and a budget, the first reading recorded for them. Nothing is chosen by its grade. Of the ${intFmt(cell.length)} readings of this word list at this budget, ${intFmt(graded.filter((r) => Number(r.score) >= 3).length)} of the ${intFmt(graded.length)} graded ones earned full credit.</p>
      ${readingSceneHtml({
        model: s.decoder_model, name: reader(s), effort: s.decoder_effort ? `${s.decoder_effort} effort` : "",
        messageHtml: s.clue_delivered
          ? fileBox("message.txt", messageBodyHtml(s.clue_delivered), { note: `from ${esc(prettyModelName(s.encoder_model, core))}${s.encoder_effort ? ` at ${esc(s.encoder_effort)} effort` : ""}, ${intFmt(s.clue_words)} words` })
          : `<p class="rd-none">The message of this reading was not recorded.</p>`,
        guess: s.guess, noGuess: D.outcomeText ? D.outcomeText(s.outcome) : "No guess was recorded.",
        score: s.score != null ? Number(s.score) : null,
        explanation: s.explanation_excerpt || "", explanationNote: "an excerpt of the record",
        secret: s.target || "", why: s.grading === "exact" ? "" : (s.judge_reason || ""),
        rulingHtml: s.grading === "exact" ? "Exact normalized match, scored 3 automatically." : (s.score != null && !s.judge_reason ? "The judge's reason was not recorded for this reading." : ""),
      })}
      <div class="step-more"><a class="textlink" href="#lists">Read every short message and its guesses &rarr;</a></div>`;
    slot.querySelector("#se-v").addEventListener("change", (e) => { selV = e.target.value; selB = null; selR = 0; drawReading(); });
    slot.querySelector("#se-b").addEventListener("change", (e) => { selB = Number(e.target.value); selR = 0; drawReading(); });
    slot.querySelector("#se-r").addEventListener("change", (e) => { selR = Number(e.target.value); drawReading(); });
  }
  drawReading();
}

export async function renderStudies(root, { core, store, route, openZoom }) {
  const activeId = route.study || STUDIES[0].id;
  const active = STUDIES.find((s) => s.id === activeId) || STUDIES[0];

  root.innerHTML = `<div class="view d-view">
    ${pageHead("Studies", active.title, esc(typeof active.summary === "function" ? active.summary(core) : active.summary))}
    <nav class="subtabs" aria-label="Side studies">
      ${STUDIES.map((s) => `<a href="#studies-${s.id}" aria-current="${s.id === active.id ? "page" : "false"}">${esc(s.tab)}</a>`).join("")}
    </nav>
    <div class="col" id="study-body"><p>Loading study data…</p></div>
    ${pagerHtml("studies")}
  </div>`;

  const box = root.querySelector("#study-body");
  try {
    if (active.id === "svg-reconstructions") {
      const [mmData, svgData] = await Promise.all([
        store.getStudy(active.file).catch(() => null),
        store.getStormSvgs().catch(() => null),
      ]);
      const sessions = (mmData && mmData.sessions) || [];
      const transcripts = new Map(((mmData && mmData.transcripts) || []).map((t) => [t.session_id, t]));
      const svgs = (svgData && svgData.svgs) || [];
      const logLbl = `${intFmt(sessions.length)} scrubbed ${sessions.length === 1 ? "log" : "logs"}`;
      // the records separate the parts of a title and of a caption with a middle dot; the page writes commas
      const commas = (t) => String(t || "").replace(/\s*·\s*/g, ", ");
      const splitTile = (t, i) => {
        const parts = String(t || `Drawing ${i + 1}`).split("·").map((s) => s.trim()).filter(Boolean);
        if (parts.length >= 3) return { sub: `${parts[0]}, ${parts[parts.length - 1]}`, main: parts.slice(1, -1).join(", ") };
        return { sub: "Storm SVG", main: t || `Drawing ${i + 1}` };
      };
      box.innerHTML = `
        <section class="banner-red">
          <h3>Exploratory and uncleaned: read the provenance carefully</h3>
          <ul>
            <li><b>Storm SVG reconstructions (clean of A8-F07):</b> ran without the strict word cleaner and without blind quantitative scoring against the AI-generated source image (Audits A2-F04, A8-F04).</li>
            <li><b>Audio &amp; video Codex sessions (${logLbl}):</b> ${esc((mmData && mmData.warning) || "Ran unsandboxed on third-party or unidentified sources (A8-F07). Zero copyrighted binaries are shipped.")}</li>
          </ul>
        </section>
        ${svgs.length ? `
          <div class="card lead">
            <h3>Storm SVG reconstructions (${svgs.length} drawings)</h3>
            <p>Select a drawing to see it large.</p>
            <div class="svg-grid">
              ${svgs.map((item, idx) => {
                const raw = String(item.svg || "");
                const src = raw.startsWith("<") ? `data:image/svg+xml;charset=utf-8,${encodeURIComponent(raw.includes("xmlns=") ? raw : raw.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"'))}` : item.src || "";
                const { sub, main } = splitTile(item.title, idx);
                return `<button type="button" class="svg-tile" data-svg-idx="${idx}">
                  ${src ? `<img src="${src}" alt="${esc(commas(item.title) || "SVG drawing")}" loading="lazy">` : ""}
                  <b>${esc(main)}</b>
                  <span>${esc(sub)}</span>
                  <span>${esc(commas(item.caption))}</span>
                </button>`;
              }).join("")}
            </div>
          </div>
        ` : ""}
        ${sessions.length ? `
          <div class="card lead">
            <h3>Scrubbed exploratory audio/video Codex sessions (${intFmt(sessions.length)})</h3>
            <p>Every row is marked <code>exploratory_uncontrolled</code>. Zero third-party audio/video binaries are distributed. Open a session to read its scrubbed record.</p>
            <div class="stack">
              ${sessions.map((s) => {
                const tr = transcripts.get(s.session_id);
                return `<details class="more">
                  <summary>${esc(s.subject || "No subject recorded")}${s.medium ? `, ${esc(s.medium)}` : ""}, ${esc(s.model ? prettyModelName(s.model, core) : "model not recorded")}</summary>
                  <div class="body">
                    <p>Session <code>${esc(s.session_id)}</code>, ${intFmt(s.tool_calls || 0)} tool calls, dated ${esc(s.rollout_date || "–")}. Sandbox: <code>${esc(s.sandbox_policy || "–")}</code>. Rights: <code>${esc(s.rights_status || "–")}</code>.</p>
                    ${s.evidence_flags ? `<p><b>Evidence flags:</b> ${esc(s.evidence_flags)}</p>` : ""}
                    ${tr && tr.tool_names && tr.tool_names.length ? `<p><b>Tools called:</b> ${esc(tr.tool_names.join(", "))}</p>` : ""}
                    ${tr && tr.user_turns && tr.user_turns.length ? `<details class="more"><summary>Scrubbed user turns (${tr.user_turns.length})</summary><div class="body">${tr.user_turns.map((turn, ti) => `<div class="d-turn"><h4>Turn ${ti + 1} of ${tr.user_turns.length}</h4><div class="trace-pre">${D.foldTextHtml ? D.foldTextHtml(turn, { limit: 120 }) : esc(turn)}</div></div>`).join("")}</div></details>` : ""}
                  </div>
                </details>`;
              }).join("")}
            </div>
          </div>
        ` : ""}
      `;
      box.querySelectorAll("[data-svg-idx]").forEach((btn) => btn.addEventListener("click", () => {
        const item = svgs[Number(btn.dataset.svgIdx)];
        if (item && typeof openZoom === "function") {
          const raw = String(item.svg || "");
          const src = raw.startsWith("<") ? `data:image/svg+xml;charset=utf-8,${encodeURIComponent(raw.includes("xmlns=") ? raw : raw.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"'))}` : item.src || "";
          openZoom(commas(item.title) || "Storm SVG", `<img src="${src}" style="width:100%;max-height:70vh;object-fit:contain;background:#fff;border:1px solid var(--line)" alt=""><p>${esc(commas(item.caption))}</p>`);
        }
      }));
      return;
    }

    const data = await store.getStudy(active.file);
    if (active.id === "cot-free") { renderKimiBench(box, data, core, store); return; }
    if (active.id === "encoding-robustness") { renderErasureBench(box, data, core); return; }
    renderShortEncodingsBench(box, data, core);
  } catch (err) {
    box.innerHTML = `<div class="card"><p>Study shard <code>inspect/data/studies/${esc(active.file)}.json.gz</code> not loaded (${esc(err.message)}).</p></div>`;
  }
}

/* ---------- Method */
export function renderMethod(root, { core }) {
  const eqMean = renderMath(
    String.raw`\log_{10}\!\left(\frac{\mu_r}{1 - \mu_r}\right) = \frac{W(i,a,k) + R(j,b,k) - 200 - q_k - v_l}{40}`,
    true,
    "log10(mu / (1 - mu)) = (W(i,a,k) + R(j,b,k) - 200 - q_k - v_l) / 40"
  );
  const eqW = renderMath(
    String.raw`W(i,a,k) = 100 + e_i + \alpha_a + u_{i,a} + s_{i,k}`,
    true,
    "W(i,a,k) = 100 + e_i + alpha_a + u_(i,a) + s_(i,k)"
  );
  const eqR = renderMath(
    String.raw`R(j,b,k) = 100 + d_j + \beta_b + w_{j,b} + t_{j,k}`,
    true,
    "R(j,b,k) = 100 + d_j + beta_b + w_(j,b) + t_(j,k)"
  );
  const eqDecode = renderMath(
    String.raw`D_{\text{decode}}(g) = 200 + q_k + v_l - W(i,a,k)`,
    true,
    "D_decode(g) = 200 + q_k + v_l - W(i,a,k)"
  );

  const broken = core && core.effort && core.effort.broken_effort;
  const limits = (core && core.ratings && core.ratings.limits) || [];
  root.innerHTML = `<div class="view d-view">
    ${pageHead("Method", "How it is measured", "The judge, the rating model, its known limits, and why the November effort chart is marked broken.")}

    <section class="card lead">
      <h3>1. Judge &amp; exact-match shortcut</h3>
      <p>Every guess is first normalized (lowercased, outer punctuation and leading articles stripped). Matches against the secret or its 3-point rubric examples receive <b>3 / 3</b> automatically. All other guesses are scored by <b>Claude Opus 5.5</b> (high effort) on the scale 0, 0.5, 1, 1.5, 2, 2.5, 3 using fixed anchor examples; the reader's written explanation is <b>not</b> passed to the judge.</p>
    </section>

    <section class="card lead">
      <h3>2. Robust one-scale ELO estimator</h3>
      <p>Let ${renderMath(String.raw`y_r = \text{grade} / 3`, false, "y_r = grade / 3")} for reading <i>r</i> of message <i>g</i> written by model <i>i</i> at effort <i>a</i> on secret <i>k</i> in word list <i>l</i>, decoded by model <i>j</i> at effort <i>b</i>:</p>
      <div class="math-eq">${eqMean}</div>
      <div class="math-eq">${eqW}${eqR}</div>
      <p>A message-level random effect absorbs repeated readings of the same clue so heavily re-read messages cannot dominate the fit. Uncertainty intervals come from 100 bootstrap refits resampling secrets (widened where output-limit cuts occur). For Play mode, a clue's decoding difficulty ELO is:</p>
      <div class="math-eq">${eqDecode}</div>
    </section>

    ${limits.length ? `
      <section class="card lead">
        <h3>3. Known limits of the rating model</h3>
        <ul>${limits.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
      </section>
    ` : ""}

    ${broken ? `
      <section class="banner-red">
        <h3><span class="broken-mark">${esc(broken.status || "Broken")}:</span> ${esc(String(broken.label || "November effort comparison").replace(/\s*\(Broken\)\s*$/, ""))}</h3>
        <p>${esc(broken.summary || "")}</p>
      </section>
    ` : ""}

    ${pagerHtml("method")}
  </div>`;
}

/* How often a blind judge's grade matched the original: a square per pair of grades, its area the count. */
function agreementSvg(regrades, key, yTitle) {
  const grades = [0, 0.5, 1, 1.5, 2, 2.5, 3];
  const counts = new Map();
  let max = 1;
  for (const r of regrades) {
    if (r.score == null || r[key] == null) continue;
    const k = `${Number(r.score)}|${Number(r[key])}`;
    const n = (counts.get(k) || 0) + 1;
    counts.set(k, n);
    if (n > max) max = n;
  }
  // two plots stand side by side when the column (beside the list of records on a wide window) has room for both
  const avail = chartW(1080, 316);
  const W = Math.round(Math.min(440, avail >= 634 ? (avail - 34) / 2 : avail));
  const fs = 15;
  const l = 46, r = 8, t = 30, b = 54;
  const cell = (W - l - r) / grades.length;
  const H = Math.round(t + cell * grades.length + b);
  const X = (g) => l + (grades.indexOf(g) + 0.5) * cell;
  const Y = (g) => t + (grades.length - 1 - grades.indexOf(g) + 0.5) * cell;
  let svg = `<text x="${l}" y="${t - 12}" font-size="${fs}" font-weight="600">${esc(yTitle)}</text>`;
  svg += `<line x1="${l}" y1="${t + cell * grades.length}" x2="${l + cell * grades.length}" y2="${t}" stroke="var(--grid)" stroke-width="${(cell * 0.9).toFixed(1)}" stroke-linecap="butt" opacity=".55"/>`;
  for (const g of grades) {
    svg += `<text x="${X(g).toFixed(1)}" y="${t + cell * grades.length + 22}" text-anchor="middle" font-size="${fs}">${g}</text>`;
    svg += `<text x="${l - 10}" y="${(Y(g) + fs * 0.35).toFixed(1)}" text-anchor="end" font-size="${fs}">${g}</text>`;
  }
  svg += `<text x="${l + (cell * grades.length) / 2}" y="${H - 8}" text-anchor="middle" font-size="${fs}" font-weight="600">Original grade</text>`;
  for (const [k, n] of counts) {
    const [x, y] = k.split("|").map(Number);
    if (!grades.includes(x) || !grades.includes(y)) continue;
    const side = Math.max(4, Math.sqrt(n / max) * cell * 0.9);
    const same = x === y;
    svg += `<rect x="${(X(x) - side / 2).toFixed(1)}" y="${(Y(y) - side / 2).toFixed(1)}" width="${side.toFixed(1)}" height="${side.toFixed(1)}" fill="${same ? "var(--accent)" : "var(--part)"}"><title>Original ${x}, this judge ${y}: ${n} guesses</title></rect>`;
  }
  return `<svg viewBox="0 0 ${W} ${H}" style="max-width:${W}px" role="img" aria-label="${esc(`${yTitle} against the original grade`)}">${svg}</svg>`;
}

/* ---------- Limits, with the audit records behind them */
export async function renderAudit(root, { core, store, route }) {
  const nAudits = core && core.facts && core.facts.audit_counts && core.facts.audit_counts.audits;
  root.innerHTML = `<div class="view d-view">
    ${pageHead("Limits", "What this benchmark cannot show", `Before release, ${nAudits ? intFmt(nAudits) : "the"} red-team audits went through the prompts, the reasoning, the scoring and the claims. This page keeps every weakness they found: what was fixed, what was withdrawn, and what remains stated as a limit.`)}
    <div class="col" id="audit-body"><p>Loading audit records…</p></div>
    ${pagerHtml("audit")}
  </div>`;

  const box = root.querySelector("#audit-body");
  try {
    const [A, limNums] = await Promise.all([store.getAudit(), store.getLimitNumbers()]);
    const expandMacros = (txt) => String(txt || "").replace(/\{\{(\w+)\}\}/g, (m, k) => (limNums && limNums[k] != null ? limNums[k] : m));
    const findings = A.findings || [];
    const limits = A.limits || [];
    const summaries = A.reasoning_summaries || [];
    const regrades = A.judge_regrades || [];

    const byAud = new Map();
    for (const f of findings) {
      const k = f.audit || "other";
      if (!byAud.has(k)) byAud.set(k, []);
      byAud.get(k).push(f);
    }
    const audits = [...byAud.entries()].sort((a, b) => a[0].localeCompare(b[0])).map(([dir, items]) => {
      const num = dir.slice(0, 2);
      const label = dir.slice(3).replace(/-/g, " ").replace(/^gpt62\b/i, "GPT-6.2").replace(/^\w/, (c) => c.toUpperCase());
      return { num, dir, label, items };
    });

    const cur = route.audit || "00";
    const pickOpts = [
      `<option value="00"${cur === "00" ? " selected" : ""}>What the data cannot show (${limits.length} limits)</option>`,
      `<option value="regrades"${cur === "regrades" ? " selected" : ""}>Blind judge re-grades (${intFmt(regrades.length)})</option>`,
      `<option value="summaries"${cur === "summaries" ? " selected" : ""}>Reasoning trace summaries (${intFmt(summaries.length)})</option>`,
      ...audits.map((a) => `<option value="${esc(a.num)}"${cur === a.num ? " selected" : ""}>Audit ${esc(a.num)}: ${esc(a.label)} (${a.items.length})</option>`),
    ].join("");

    const navHtml = `
      <h4>Summary and evidence</h4>
      <a class="item plain" href="#audit-00" aria-current="${cur === "00" ? "true" : "false"}"><span>What the data cannot show</span><span class="v">${limits.length}</span></a>
      <a class="item plain" href="#audit-regrades" aria-current="${cur === "regrades" ? "true" : "false"}"><span>Blind judge re-grades</span><span class="v">${regrades.length}</span></a>
      <a class="item plain" href="#audit-summaries" aria-current="${cur === "summaries" ? "true" : "false"}"><span>Reasoning summaries</span><span class="v">${summaries.length}</span></a>
      <h4>${audits.length} audits, ${findings.length} findings</h4>
      ${audits.map((a) => `<a class="item plain" href="#audit-${esc(a.num)}" aria-current="${cur === a.num ? "true" : "false"}"><span>${esc(a.label)}</span><span class="v">${a.items.length}</span></a>`).join("")}
    `;

    let rightHtml = "";
    if (cur === "00") {
      rightHtml = `<div class="card lead">
        <h3>What the data cannot show (${limits.length} limits)</h3>
        <div class="stack" style="gap:0">${limits.map((L, i) => `
          <div class="stack" style="border-top:${i ? "1px solid var(--line)" : "0"};padding:${i ? "20px" : "0"} 0 20px;gap:8px">
            <h4>${i + 1}. ${esc(expandMacros(L.title))}</h4>
            <p>${esc(expandMacros(L.text))}</p>
            ${(L.findings || []).length || L.see ? `<details class="more">
              <summary>Where this comes from (${(L.findings || []).length} audit findings)</summary>
              <div class="body">
                ${L.see ? `<p>In the repository: <code>${esc(L.see)}</code></p>` : ""}
                ${(L.findings || []).length ? `<p>Audit findings: ${L.findings.map((fid) => `<a href="#audit-${String((/^A(\d+)/.exec(fid) || [0, "01"])[1]).padStart(2, "0")}-${esc(fid)}">${esc(fid)}</a>`).join(", ")}</p>` : ""}
              </div>
            </details>` : ""}
          </div>
        `).join("")}</div>
      </div>`;
    } else if (cur === "regrades") {
      const exactA = regrades.filter((r) => r.regrade_a != null && Number(r.regrade_a) === Number(r.score)).length;
      const exactB = regrades.filter((r) => r.regrade_b != null && Number(r.regrade_b) === Number(r.score)).length;
      const nA = regrades.filter((r) => r.regrade_a != null && r.score != null).length;
      const nB = regrades.filter((r) => r.regrade_b != null && r.score != null).length;
      rightHtml = `<div class="card">
        <h3>Two blind judges re-graded ${intFmt(regrades.length)} guesses</h3>
        <div class="agree-pair" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:26px 34px">
          <div class="chart">${agreementSvg(regrades, "regrade_a", "Judge A's grade")}<p class="cap">Judge A gave the original grade to ${intFmt(exactA)} of ${intFmt(nA)} guesses.</p></div>
          <div class="chart">${agreementSvg(regrades, "regrade_b", "Judge B's grade")}<p class="cap">Judge B gave the original grade to ${intFmt(exactB)} of ${intFmt(nB)} guesses.</p></div>
        </div>
        <p class="cap">Each square is a count of guesses: across, the original grade from Claude Opus 5.5, and up, the blind judge's grade. Squares on the diagonal are agreements. Hover a square for its count.</p>
        <details class="more">
          <summary>Read ${Math.min(80, regrades.length)} of the re-graded guesses</summary>
          <div class="body">
            <div class="legend"><span><i class="tick" style="background:var(--ink)"></i>Original grade</span><span><i class="sq" style="background:var(--enc)"></i>Judge A</span><span><i class="dia" style="background:var(--lab-anthropic)"></i>Judge B</span></div>
            ${markRowsHtml(regrades.slice(0, 80).map((r) => ({
              labelHtml: `<b>${esc(r.guess || "no guess")}</b><span class="sub-sans">Secret ${esc(r.question_id)}: ${esc(r.target || "")}</span>`,
              marks: [
                { v: r.score, cls: "o", title: `Original grade: ${r.score ?? "–"}` },
                { v: r.regrade_a, cls: "a", title: `Judge A: ${r.regrade_a ?? "–"}` },
                { v: r.regrade_b, cls: "b", title: `Judge B: ${r.regrade_b ?? "–"}` },
              ],
            })), { min: 0, max: 3, cls: "text-lab", ticks: [0, 1, 2, 3], tickFmt: (v) => `${v} / 3` })}
          </div>
        </details>
      </div>`;
    } else if (cur === "summaries") {
      rightHtml = `<div class="card lead">
        <h3>Audited reasoning trace summaries (${intFmt(summaries.length)})</h3>
        <div class="stack">${summaries.slice(0, 50).map((s) => `<details class="more">
          <summary>${esc(s.target || "")}, ${esc(prettyModelName(s.model, core))} (${esc(s.role || "")}, ${esc(s.effort || "")}), grade ${esc(gradeWords(s.score))}</summary>
          <div class="body">
            <p>${esc(s.summary || "")}</p>
            ${s.deciding_cue ? `<p><b>Deciding cue:</b> ${esc(s.deciding_cue)}</p>` : ""}
            ${s.key_quote ? `<blockquote style="margin:0;padding-left:14px;border-left:3px solid var(--accent)">${esc(s.key_quote)}</blockquote>` : ""}
            <div class="step-more"><a class="textlink" href="#games-${esc(s.question_id)}">Open secret ${esc(s.question_id)} and its messages &rarr;</a></div>
          </div>
        </details>`).join("")}</div>
      </div>`;
    } else {
      const a = audits.find((x) => x.num === cur) || audits[0];
      rightHtml = `<div class="card lead">
        <h3>Audit ${esc(a.num)}: ${esc(a.label)} (${a.items.length} findings)</h3>
        <div class="stack">${a.items.map((f) => {
          const hit = route.finding && f.id === route.finding;
          const sevCls = f.severity === "critical" || f.severity === "major" ? "none" : f.severity === "clean" ? "full" : "part";
          return `<details class="more" id="f-${esc(f.id)}"${hit ? " open" : ""}>
            <summary><span class="chip sev ${sevCls}">${esc(f.severity)}</span> ${esc(f.id)}: ${esc(f.title)}</summary>
            <div class="body">
              <p>${esc(f.what)}</p>
              ${f.action ? `<p><b>Disposition (${esc(f.status || "")}):</b> ${esc(f.action)}</p>` : (f.status ? `<p><b>Status:</b> ${esc(f.status)}</p>` : "")}
            </div>
          </details>`;
        }).join("")}</div>
      </div>`;
    }

    box.innerHTML = `<div class="split-bench">
      <div class="bench-list">
        <div class="pick"><select id="audit-pick" aria-label="Choose a record">${pickOpts}</select></div>
        <div class="groups">${navHtml}</div>
        <span class="rail-divider" data-rail="bench"></span>
      </div>
      <div class="col">${rightHtml}</div>
    </div>`;

    box.querySelector("#audit-pick").addEventListener("change", (e) => { location.hash = `#audit-${e.target.value}`; });
    if (route.finding) {
      const el = box.querySelector(`#f-${CSS.escape(route.finding)}`);
      if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  } catch (err) {
    box.innerHTML = `<div class="card"><p>Audit shard not loaded (${esc(err.message)}).</p></div>`;
  }
}
