/* The round a visitor plays (#play), set as one scene of the launch video (site/kit): the writer on one side with
 * the two files it holds, message.txt in the middle, the judge on the other side with the secret, covered.
 * Guess a secret: the writer's character types message.txt, the visitor reads it and asks for the reveal. Then the
 * judge strikes once, the ink comes off the secret, and the recorded readings that earned full credit stand in the
 * scene with their stamps (at most three, the models with the highest rating first). Each of them hands out its
 * explanation.txt as a closed envelope: a click opens the file out of the envelope, a second click closes it. Every
 * other guess is in one drawer. The word list, the length and the difficulty sit in a fold.
 * Play draws only messages that at least MIN_FULL recorded readings named with full credit.
 * No key is needed and no model is called in "Guess a secret".
 * The visitor's own typed guess is switched off (TYPED_GUESS, just below the imports).
 * The writer's two held envelopes are buttons: the purple one drops secret.txt down (under ink until the reveal), the
 * brown one vocab.txt, at the top of the message's column (toggleHeld).
 * A few of the kit's sounds (typing, a mail opened, the knock, and a mail sent only when the visitor sends one), each
 * started by the visitor's own click. No whoosh when a message comes in or is opened (the owner, 8 December 2026).
 * Write a message: a secret from a separate practice pool, the live cleaner, a link to challenge a
 * friend (#m=), and live readers with the visitor's own key (site/play/js/ GameSession).
 * A file is drawn by data.js (fileBoxHtml: the kit's .box.file with its bar), the judge's stamp by data.js
 * (stampHtml), so that a reading looks the same here and on a game's own page.
 * Uses core.ratings.play_difficulty, core.ratings.reader_ladder and core.ratings.models[*].top.
 */
import {
  esc, fmt, intFmt, LIST_NAMES, mailIcon,
  clueDecodeElo, matchingDecodingModel, estimateHumanDecodeElo,
  prettyModelName, renderCleanText, readingsHtml, fitReadingLists,
} from "./data.js";
import * as shared from "./data.js";
import { gameDeepLink } from "./router.js";
import { getGame, gameWords } from "../../play/js/harness/games.js";
import { cleanForGame } from "../../play/js/harness/clean.js";
import { shortcut } from "../../play/js/harness/score.js";
import { loadWrapped } from "../../play/js/harness/questions.js";
import { b64ToText } from "../../play/js/harness/b64.js";
import { GameSession } from "../../play/js/game/engine.js";
import { Budget } from "../../play/js/providers/budget.js";
import { loadCatalog, modelsFor } from "../../play/js/providers/catalog.js";
import { getKey } from "../../play/js/providers/keystore.js";

/* THE SWITCH FOR THE VISITOR'S OWN TYPED GUESS in "Guess a secret" (the owner, 8 December: "don't have a write your own guess").
 * false: no input, no "Send it to the judge", no "You" turn. The visitor opens the message, then one button shows
 *        the secret and the recorded guesses.
 * true:  the visitor types one guess in guess.txt and sends it to the judge. It is graded in this browser and no model
 *        is called: an exact match with the secret or one of its aliases scores 3 (shortcut, play/js/harness/score.js),
 *        and for anything else the visitor grades the guess with the 0 to 3 buttons. All of that code is still below. */
const TYPED_GUESS = false;

/* Play draws only messages that got full credit (3 of 3) from at least this many recorded readings (the owner,
 * 8 December 2026: "select for messages here that got at least 2 3/3 decodings."). A friend's message (#m=) is shown
 * whatever it is. */
const MIN_FULL = 2;

const OFFERED_VOCABS = [
  "person-do-thing",
  "thing-do-thing",
  "bear-eat-fish-v1",
  "gen-z-v2",
  "brain-fuck-v1",
];

const LENGTH_BINS = [
  { id: "short", label: "Short (≤ 40 words)", word: "short", min: 1, max: 40 },
  { id: "medium", label: "Medium (41–120 words)", word: "medium-length", min: 41, max: 120 },
  { id: "long", label: "Long (121+ words)", word: "long", min: 121, max: 99999 },
  { id: "any", label: "Any length", word: "", min: 1, max: 99999 },
];

const LIVE_READERS = [
  "anthropic/claude-fable-5.2",
  "google/gemini-4-neon",
  "openai/gpt-6.2-astra",
];

const PROVIDER_LAB = { anthropic: "anthropic", openai: "openai", google: "google" };

/* The kit's sound effects (site/kit/assets/audio/sfx), at the kit's own loudness. A sound is only ever asked for
 * from inside a click of the visitor, and the visitor can turn them off. */
const sound = (() => {
  let on = true;
  try { on = localStorage.getItem("ust.sound") !== "off"; } catch { /* ignore */ }
  const base = {};
  return {
    isOn: () => on,
    toggle() {
      on = !on;
      try { localStorage.setItem("ust.sound", on ? "on" : "off"); } catch { /* ignore */ }
      return on;
    },
    play(name, gain = 1) {
      if (!on || typeof Audio === "undefined") return;
      try {
        const a = (base[name] || (base[name] = new Audio(`kit/assets/audio/sfx/${name}.wav`))).cloneNode();
        a.volume = Math.max(0, Math.min(1, gain));
        const p = a.play();
        if (p && p.catch) p.catch(() => {});
      } catch { /* the round never depends on a sound */ }
    },
  };
})();
const TYPE_KEYS = ["type_a", "type_c", "type_b", "type_a", "type_b", "type_c", "type_b"];
const TYPE_LOUD = [0.34, 0.27, 0.31, 0.24, 0.33, 0.28, 0.3];
/* No whoosh (the kit's send.wav) when a new message comes in or is opened. The owner, 8 December 2026, first: "when
 * seeing a new message, "see new message" there's a ~hoosh sound." (a complaint, misread that day as a request, so a
 * whoosh was added on the click), then: "there still a hush sound when I pen a message, not desirable". */

const labOf = (modelId) => String(modelId || "").split("/")[0];
const listShort = (vocabId) => String(LIST_NAMES[vocabId] || vocabId).replace(/\s*\([^)]*\)\s*$/, "");
const wordsText = (n) => `${intFmt(n)} ${Number(n) === 1 ? "word" : "words"}`;

/* A file and the judge's stamp are data.js's (the kit's .box.file with its bar; three squares, the score and the word
 * of the judge's scale). The copies here draw the same markup and are used only if data.js stops exporting them. */
const FILE_KIND = { "secret.txt": "secret", "vocab.txt": "vocab", "guess.txt": "guess", "message.txt": "message", "explanation.txt": "explanation" };
const fileBox = typeof shared.fileBoxHtml === "function" ? shared.fileBoxHtml
  : (name, bodyHtml, { note = "", cls = "", after = "", attrs = "" } = {}) => {
    const kind = FILE_KIND[name] || "message";
    return `<div class="box file rd-file f-${kind}${cls ? ` ${cls}` : ""}"${attrs ? ` ${attrs}` : ""}><div class="file-bar">${mailIcon(kind)}<b>${esc(name)}</b>${note ? `<span class="len">${note}</span>` : ""}</div><div class="file-body">${bodyHtml}</div>${after}</div>`;
  };
const MATCH_WORDS = ["no match", "weak match", "strong match", "perfect match"];      // kit/data/narration.js MATCH
const stamp = typeof shared.stampHtml === "function" ? shared.stampHtml
  : (score) => {
    if (score == null || !Number.isFinite(Number(score))) return "";
    const n = Number(score);
    const text = Number.isInteger(n) ? String(n) : n.toFixed(1);
    return `<span class="rd-stamp" title="${text} of 3">${[1, 2, 3].map((k) => `<i class="${n >= k ? "on" : n >= k - 0.5 ? "half" : ""}"></i>`).join("")}<b>${text}/3</b><em>${MATCH_WORDS[Math.max(0, Math.min(3, Math.floor(n)))]}</em></span>`;
  };
const countWords = typeof shared.wordCount === "function" ? shared.wordCount : (text) => (String(text || "").match(/\S+/g) || []).length;

/* The readings of a message that count: those with an answer. Full credit is a grade of 3 (grades are recorded as text). */
const answeredOf = (clue) => ((clue && clue.readings) || []).filter((r) => r.state === "answered" || r.guess != null);
const isFull = (r) => r && r.grade != null && Number(r.grade) === 3;

/* A model's rating: the top-setting rating on the one scale (core.json ratings.models[*].top.both). */
function ratingOf(modelId, core) {
  const models = (core && core.ratings && core.ratings.models) || [];
  const s = String(modelId || "");
  const hit = models.find((m) => m.id === s || m.id.endsWith(`/${s}`));
  const v = hit && hit.top && Array.isArray(hit.top.both) ? Number(hit.top.both[0]) : NaN;
  return Number.isFinite(v) ? v : -1;
}

/* The readings that stand in the scene (the owner, 8 December 2026: "can you please show the best results only? the
 * best model decodings?"): only full credit, at most three. Where more than three earned it, the models with the
 * highest rating come first, and one reading of each model before a second reading of the same model. */
function bestReadings(clue, core) {
  const full = answeredOf(clue).filter(isFull).map((r, i) => ({ r, i, rating: ratingOf(r.reader, core) }))
    .sort((a, b) => (b.rating - a.rating) || (a.i - b.i));
  const first = [];
  const again = [];
  const seen = new Set();
  for (const x of full) {
    if (seen.has(x.r.reader)) again.push(x);
    else { seen.add(x.r.reader); first.push(x); }
  }
  return { all: full.length, shown: first.concat(again).slice(0, 3).map((x) => x.r) };
}

/* A message, word by word, so that it can be typed out as the writer writes it. */
function messageWordsHtml(text) {
  return String(text || "").split(/(\s+)/).map((tok) => (/^\s*$/.test(tok) ? esc(tok) : `<span class="w">${renderCleanText(tok)}</span>`)).join("");
}

function decodeAnswer(clue) {
  if (!clue) return { secret: "", question_id: "", aliases: [] };
  if (clue._answer) return clue._answer;
  if (typeof clue.answer === "string") {
    try {
      clue._answer = JSON.parse(b64ToText(clue.answer));
      return clue._answer;
    } catch { /* ignore */ }
  }
  return clue.answer || { secret: clue.secret || "", question_id: clue.qid || "", aliases: [] };
}

function parseSharedClue(payload) {
  if (!payload) return null;
  try {
    const raw = decodeURIComponent(escape(atob(payload)));
    const obj = JSON.parse(raw);
    if (!obj || !obj.c) return null;
    return {
      id: "friend-shared",
      qid: obj.q || "",
      vocabulary: obj.v || "person-do-thing",
      clue: obj.c,
      kind: obj.k || "word",
      kind_hint: "a friend's challenge",
      writer: { model: "friend", effort: "" },
      _answer: { secret: obj.s || "(hidden)", question_id: obj.q || "", kind: obj.k || "word", aliases: [] },
      _decodeElo: 100,
      _words: String(obj.c).split(/\s+/).filter(Boolean).length,
      readings: [],
      isFriend: true,
    };
  } catch {
    return null;
  }
}

/* vocab.txt as the video shows it (the kit's .vocab-block, kit/assets/js/scenes.js): the brown mail and the file's
   name over ONE TABLE of the words, cells of one width, the rows as even as they go. The words that a text uses (the
   open message, or the visitor's draft) are marked .used, as the video marks them. The owner, 8 December 2026: "THE
   VOCAB SHOULD BE DISPLAYED AS IN THE VIDEO ASSETS", then "this should be displayed like in the video." Before that
   the words stood in four groups (Nouns, Verbs, Adjectives, Helpers), which is the kit's studio list, not the video. */
function usedWords(text, words) {
  const used = new Set();
  if (!text) return used;
  const edge = /^[^\p{L}\p{N}\p{Extended_Pictographic}]+|[^\p{L}\p{N}\p{Extended_Pictographic}]+$/gu;
  const toks = new Set(String(text).toLowerCase().split(/\s+/).map((t) => t.replace(edge, "")));
  for (const w of words) {
    if (toks.has(String(w).toLowerCase()) || (/\p{Extended_Pictographic}/u.test(w) && String(text).includes(w))) used.add(w);
  }
  return used;
}
function vocabHtml(vocabId, words, note = "", usedText = "") {
  const longest = Math.max(1, ...words.map((w) => Array.from(w).length));
  const used = usedWords(usedText, words);
  return `<div class="play-vocab vocab-block">
    <p class="vocab-cap">${mailIcon("vocab")} <span class="vocab-name">vocab.txt</span> <b>${words.length} words</b>${note ? ` <span class="vocab-note">${note}</span>` : ""}</p>
    <div class="vocab-words" data-n="${words.length}" data-longest="${longest}">${words.map((w) => `<span class="lex-word${used.has(w) ? " used" : ""}" data-word="${esc(w)}">${esc(w)}</span>`).join("")}</div>
  </div>`;
}
/* The table's shape is the launch kit's (ust-launch-kit/assets/js/scenes.js, chips): as many columns as fit at full
   size, the rows as even as they go; and a list that would take more than three rows is set in THREE, its words smaller
   so that the longest still fits its cell (the owner, 2 December 2026: "the 3x11 layout may be best, you can scale").
   On the page the words go no smaller than 12 px; where three rows would need less, the words are 14 px in as many
   even rows as that takes. Set again whenever the table's width changes. */
let vocabWatch = null;
function fitVocab(root) {
  const tables = Array.from(root.querySelectorAll(".vocab-words"));
  const FULL = 17, SMALLEST = 12, NARROW = 14, PAD = 10, CH = 0.6;      // IBM Plex Mono: every letter is 0.6 em wide
  const fit = (el) => {
    const w = el.clientWidth, n = Number(el.dataset.n) || el.children.length, longest = Number(el.dataset.longest) || 8;
    if (!w || !n) return;
    const even = (size) => { const most = Math.max(1, Math.min(n, Math.floor(w / (longest * CH * size + PAD)))); return Math.ceil(n / Math.ceil(n / most)); };
    let size = FULL, cols = even(FULL);
    if (Math.ceil(n / cols) > 3) {
      const cols3 = Math.ceil(n / 3), fits = Math.floor(((w / cols3 - PAD) / (longest * CH)) * 2) / 2;
      if (fits >= SMALLEST) { cols = cols3; size = Math.min(FULL, fits); }
      else { size = NARROW; cols = even(NARROW); }
    }
    const want = `repeat(${cols}, minmax(0, 1fr))`;
    if (el.style.gridTemplateColumns !== want) el.style.gridTemplateColumns = want;
    if (el.style.fontSize !== `${size}px`) el.style.fontSize = `${size}px`;
  };
  if (vocabWatch) vocabWatch.disconnect();
  if (typeof ResizeObserver === "function") {
    vocabWatch = new ResizeObserver((entries) => entries.forEach((e) => fit(e.target)));
    tables.forEach((el) => vocabWatch.observe(el));
  }
  tables.forEach(fit);
}
function markVocab(root, text) {
  root.querySelectorAll(".vocab-words").forEach((el) => {
    const cells = Array.from(el.children), used = usedWords(text, cells.map((c) => c.dataset.word || c.textContent));
    cells.forEach((c) => c.classList.toggle("used", used.has(c.dataset.word || c.textContent)));
  });
}
/* a choice among a few, as words in a row */
function pickHtml(label, attr, options, current) {
  return `<div class="pick-row"><span class="pick-lab">${esc(label)}</span>
    <div class="seg" role="group" aria-label="${esc(label)}">
      ${options.map(([id, text]) => `<button type="button" data-${attr}="${esc(id)}" aria-pressed="${id === current}">${esc(text)}</button>`).join("")}
    </div></div>`;
}

function activeProvider() {
  for (const p of ["openrouter", "anthropic", "openai", "google"]) {
    if (getKey(p)) return p;
  }
  return null;
}

/* A round outlives a redraw of the page. app.js draws the whole page again when the window's width crosses 699, 900
 * or 1240 px, and so mounts Play anew; without this the open message, the shown secret and the round's number were
 * lost on a resize. Kept by the page's share payload: a friend's link keeps its own round. */
const KEPT = new Map();

export function mountPlay(root, { core, store, sharePayload = null, openKeyDialog = null, avatar = null }) {
  void avatar;      // the characters are drawn here without a fixed size, so that the scene's own width sets it
  const keptKey = sharePayload || "";
  let state = KEPT.get(keptKey);
  if (!state) {
    const friendClue = parseSharedClue(sharePayload);
    state = {
      mode: "decode",
      vocab: friendClue ? friendClue.vocabulary : "person-do-thing",
      lengthBin: "short",
      targetElo: 82,
      encodeDifficulty: "easy",
      decks: {},            // word list -> the messages Play may draw (at least MIN_FULL readings with full credit)
      totals: {},           // word list -> how many messages were recorded in all
      seenIds: new Set(),
      round: 1,
      history: [],
      currentClue: friendClue,
      revealed: false,
      userGuess: "",
      selfGrade: null,
      whyOpen: new Set(),   // the explanation.txt files that stand open
      poolTargets: null,
      encodeSecret: null,
      encodeDraft: "",
      liveBusy: false,
      liveResults: null,
      liveError: "",
      settingsOpen: false,
      opened: false,        // the first message waits, closed, for the visitor's click
      pending: null,        // "open" or "strike": what the scene plays once it is drawn
      toRound: false,       // a new round was asked for: once drawn, its head is brought into view if above it
      stop: null,           // ends the timers of the mount that drew last
      draw: null,           // draws the round again, in the mount that is on the page
    };
    KEPT.set(keptKey, state);
  }
  if (state.stop) state.stop();
  state.pending = null;

  const timers = [];
  let typingPause = null;
  let seq = 0;
  const later = (ms, fn) => { timers.push(setTimeout(fn, ms)); };
  const clearTimers = () => { timers.splice(0).forEach((t) => clearTimeout(t)); };
  let offPage = () => {};      // takes this mount's listeners off the page (a held file's click-away and Escape)
  state.stop = () => { clearTimers(); clearTimeout(typingPause); offPage(); };
  const stillMotion = () => typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* the kit's characters, at the scene's own size (ust.css sets --av-unit from the box's width) */
  const hasCast = () => typeof customElements !== "undefined" && !!customElements.get("ust-avatar");
  const whoOf = (modelId) => {
    const A = window.UST && window.UST.avatar;
    return (A && A.forLab && A.forLab[labOf(modelId)]) || "gpt";
  };
  const castHtml = (who, { id = "", name = "", react = "" } = {}) => (hasCast()
    ? `<ust-avatar${id ? ` id="${id}"` : ""} who="${esc(who)}" pose="idle"${name ? ` name="${esc(name)}"` : ' aria-hidden="true"'}${react ? ` data-react="${react}"` : ""}></ust-avatar>`
    : name ? `<b class="av-name">${esc(name)}</b>` : "");
  const effortHtml = (e) => (e ? `<span class="effort">${esc(e)} effort</span>` : "");

  const modeSegHtml = () => `<div class="play-switch">
    <div class="seg" role="group" aria-label="What to play">
      <button type="button" data-pmode="decode" aria-pressed="${state.mode !== "encode"}">Guess a secret</button>
      <button type="button" data-pmode="encode" aria-pressed="${state.mode === "encode"}">Write a message</button>
    </div>
    <button type="button" class="btn-quiet" id="play-sound" aria-pressed="${sound.isOn()}">Sound ${sound.isOn() ? "on" : "off"}</button>
  </div>`;

  /* One reading as a turn of the game scene: the reader, guess.txt with the judge's stamp hanging from it, and beside
   * it explanation.txt as a closed envelope that is a button. `key` names the reading for the open files. */
  const readingTurn = ({ key, i = 0, reader, effort = "", guess, score = null, explanation = "", ruling = "", react = "", note = "" }) => {
    const name = prettyModelName(reader, core);
    const expl = String(explanation || "").trim();
    const open = state.whyOpen.has(key);
    const len = wordsText(countWords(expl));
    return `<div class="turn left model${score != null ? " judged" : ""}" style="--i:${i}">
      <div class="speaker">${castHtml(whoOf(reader), { name, react })}${effortHtml(effort)}</div>
      <div class="says">
        <div class="rd-files">
          ${fileBox("guess.txt", `<div class="say">${esc(guess)}</div>`, { cls: score != null ? "stamped" : "", after: score != null ? stamp(score) : "" })}
          ${expl ? `<button type="button" class="rd-mail" data-why="${esc(key)}" aria-expanded="${open}" aria-controls="pl-why-${esc(key)}">${mailIcon("explanation")}<span class="rd-mail-name">explanation.txt</span> <span class="rd-mail-len">${len}</span></button>
          ${fileBox("explanation.txt", `<div class="rd-talk">${esc(expl)}</div>`, { cls: "rd-expl", note: `${esc(name)}, ${len}`, attrs: `id="pl-why-${esc(key)}"${open ? "" : " hidden"}` })}` : ""}
        </div>
        ${ruling ? `<div class="ruling"><b>Judge</b><div class="box"><div class="say">${esc(ruling)}</div></div></div>` : ""}
        ${note ? `<p>${note}</p>` : ""}
      </div>
    </div>`;
  };

  /* explanation.txt opens out of its envelope and closes back into it (the kit's file-open and file-close): --fx, --fy
   * and --fs say where the envelope is, seen from the open file's top left corner, and how small. */
  const fromEnvelope = (file, btn) => {
    const mail = btn.querySelector(".mail") || btn;
    const f = file.getBoundingClientRect();
    const m = mail.getBoundingClientRect();
    if (!f.width) return;
    file.style.setProperty("--fx", `${Math.round(m.left - f.left)}px`);
    file.style.setProperty("--fy", `${Math.round(m.top - f.top)}px`);
    file.style.setProperty("--fs", Math.max(0.05, Math.min(1, m.width / f.width)).toFixed(3));
  };
  /* a file opens out of its envelope or closes back into it; without motion it is only shown or hidden. The end of an
     animation inside the file (the ink of a secret coming off) does not end its closing. */
  const showFile = (file, btn, open) => {
    file.classList.remove("opening", "closing");
    const still = stillMotion();
    if (open) {
      file.hidden = false;
      if (!still) { fromEnvelope(file, btn); file.classList.add("opening"); }
    } else if (still) {
      file.hidden = true;
    } else {
      fromEnvelope(file, btn);
      file.classList.add("closing");
      const done = () => {
        if (!file.classList.contains("closing")) return;
        file.classList.remove("closing");
        file.hidden = true;
      };
      const ended = (e) => {
        if (e.target !== file) return;
        file.removeEventListener("animationend", ended);
        done();
      };
      file.addEventListener("animationend", ended);
      later(450, done);
    }
  };
  const toggleWhy = (btn) => {
    const key = btn.dataset.why;
    const file = document.getElementById(`pl-why-${key}`);
    if (!file || !root.contains(file)) return;
    const open = btn.getAttribute("aria-expanded") !== "true";
    btn.setAttribute("aria-expanded", String(open));
    if (open) state.whyOpen.add(key);
    else state.whyOpen.delete(key);
    showFile(file, btn, open);
  };

  /* The two files the writer holds (the owner, 8 December 2026, of its two envelopes: "if one clicks on one of these,
   * there should be a quick drop down in vocabulary"). The purple envelope drops secret.txt down, under ink until the
   * round is revealed; the brown one vocab.txt, the table under the scene. Each opens out of its envelope, at the top of
   * the message's column (on a phone: across the box, under the writer), so that it never lies over the message. One
   * at a time: the other shuts at once, so that nothing jumps. A second click, Escape, or a click anywhere else closes
   * it. A redraw of the round draws both closed. */
  const heldFileOf = (btn) => {
    const file = document.getElementById(btn.getAttribute("aria-controls") || "");
    return file && root.contains(file) ? file : null;
  };
  const toggleHeld = (btn, want) => {
    const file = heldFileOf(btn);
    if (!file) return;
    const was = btn.getAttribute("aria-expanded") === "true";
    const open = want == null ? !was : !!want;
    if (open === was) return;
    if (open) {
      root.querySelectorAll('[data-held][aria-expanded="true"]').forEach((b) => {
        b.setAttribute("aria-expanded", "false");
        const f = heldFileOf(b);
        if (f) { f.classList.remove("opening", "closing"); f.hidden = true; }
      });
      file.hidden = false;
      if (file.querySelector(".vocab-words")) fitVocab(root);      // the table takes its columns from its own width, known only once it shows
    }
    btn.setAttribute("aria-expanded", String(open));
    showFile(file, btn, open);
  };
  const onPageClick = (e) => {
    if (!root.isConnected) { offPage(); return; }
    root.querySelectorAll('[data-held][aria-expanded="true"]').forEach((b) => {
      const f = heldFileOf(b);
      if (!b.contains(e.target) && !(f && f.contains(e.target))) toggleHeld(b, false);
    });
  };
  const onPageKey = (e) => {
    if (e.key !== "Escape") return;
    if (!root.isConnected) { offPage(); return; }
    root.querySelectorAll('[data-held][aria-expanded="true"]').forEach((b) => {
      const f = heldFileOf(b);
      const back = document.activeElement === b || (f && f.contains(document.activeElement));
      toggleHeld(b, false);
      if (back) b.focus();
    });
  };
  document.addEventListener("click", onPageClick);
  document.addEventListener("keydown", onPageKey);
  offPage = () => {
    document.removeEventListener("click", onPageClick);
    document.removeEventListener("keydown", onPageKey);
  };

  /* The writer types: the message goes from grey to ink word by word, with the kit's key sounds. No send whoosh at the
     end (the owner, 8 December 2026: "there still a hush sound when I pen a message, not desirable"). */
  function playOpening() {
    const body = root.querySelector("#pl-msg");
    const writer = root.querySelector("#pl-writer");
    const words = body ? Array.from(body.querySelectorAll(".w")) : [];
    sound.play("open", 0.35);
    if (!words.length || stillMotion()) return;
    body.classList.add("karaoke");
    if (writer) writer.setAttribute("pose", "talk");
    const total = Math.max(900, Math.min(2600, words.length * 34));
    let t = 0;
    let k = 0;
    while (t < total - 80) {
      const burst = 3 + Math.floor(Math.random() * 5);
      for (let i = 0; i < burst && t < total - 80; i += 1, k += 1) {
        const kk = k;
        later(t, () => sound.play(TYPE_KEYS[kk % TYPE_KEYS.length], TYPE_LOUD[kk % TYPE_LOUD.length]));
        t += 75 + Math.random() * 70;
      }
      t += 90 + Math.random() * 120;
    }
    words.forEach((el, i) => later(Math.round(((i + 1) * total) / words.length), () => el.classList.add("said")));
    later(total + 60, () => {
      body.classList.remove("karaoke");
      if (writer) writer.setAttribute("pose", "idle");
    });
  }

  /* The gavel comes down once, the ink comes off the secret, and the readers that earned full credit jump. */
  function playStrike() {
    const judge = root.querySelector("#pl-judge");
    if (TYPED_GUESS) sound.play("send", 0.275);
    later(350, () => { if (judge) judge.setAttribute("pose", "strike"); });
    later(570, () => sound.play("knock", 1));
    later(650, () => root.querySelectorAll("[data-react]").forEach((el) => el.setAttribute("pose", el.dataset.react)));
    later(3400, () => {
      root.querySelectorAll("[data-react]").forEach((el) => el.setAttribute("pose", "idle"));
      if (judge) judge.setAttribute("pose", "idle");      // at rest again: the kit's strike leaves the gavel down, as idle does
    });
    /* on a phone the secret stands above the message: bring it back into the window if it is not there */
    later(120, () => {
      const tag = root.querySelector(".secret-tag");
      if (!tag || typeof tag.getBoundingClientRect !== "function") return;
      const r = tag.getBoundingClientRect();
      if (r.top < 60 || r.bottom > window.innerHeight) tag.scrollIntoView({ block: "center", behavior: stillMotion() ? "auto" : "smooth" });
    });
  }

  function bindCommon() {
    root.querySelectorAll("[data-pmode]").forEach((b) => b.addEventListener("click", () => {
      if (state.mode === b.dataset.pmode) return;
      state.mode = b.dataset.pmode;
      render();
    }));
    root.querySelectorAll("details[data-open]").forEach((d) => d.addEventListener("toggle", () => {
      state[d.dataset.open] = d.open;
    }));
    root.querySelectorAll("[data-why]").forEach((b) => b.addEventListener("click", () => toggleWhy(b)));
    root.querySelectorAll("[data-held]").forEach((b) => b.addEventListener("click", () => toggleHeld(b)));
    const snd = root.querySelector("#play-sound");
    if (snd) snd.addEventListener("click", () => {
      const on = sound.toggle();
      snd.textContent = `Sound ${on ? "on" : "off"}`;
      snd.setAttribute("aria-pressed", String(on));
      if (on) sound.play("open", 0.35);
    });
  }

  let engineSession = null;
  let modelCatalog = null;

  async function ensureEngine() {
    if (!modelCatalog) modelCatalog = await loadCatalog("play/data/models.json");
    if (!engineSession) engineSession = new GameSession({ getKey, budget: new Budget(3) });
    if (!state.poolTargets) {
      try {
        const pool = await loadWrapped("play/data/pool.json");
        state.poolTargets = (pool.targets || []).filter((t) => t.kind === "word" || t.kind === "statement");
      } catch {
        state.poolTargets = [
          { id: "pool-1", secret: "irony", kind: "word", anchors: { 3: ["irony"] } },
          { id: "pool-2", secret: "lighthouse", kind: "word", anchors: { 3: ["lighthouse"] } },
          { id: "pool-3", secret: "The Moon is made of cheese.", kind: "statement", anchors: { 3: ["The Moon is made of cheese."] } },
        ];
      }
    }
  }

  function vocabWords(id) {
    try {
      return gameWords(getGame(id));
    } catch {
      return [];
    }
  }

  /* The messages of one word list that Play may draw: those with at least MIN_FULL readings of full credit. */
  async function ensureDeck(vocab) {
    if (!state.decks[vocab]) {
      const data = await store.getRecorded(vocab);
      const all = data.clues || [];
      state.totals[vocab] = all.length;
      state.decks[vocab] = all.filter((c) => (c.readings || []).filter(isFull).length >= MIN_FULL).map((c) => {
        const ans = decodeAnswer(c);
        const qid = c.qid || ans.question_id || "";
        return {
          ...c,
          vocabulary: vocab,
          qid,
          _answer: ans,
          _decodeElo: clueDecodeElo({ ...c, qid, vocabulary: vocab }, core),
          _words: (c.counts && c.counts.words) || String(c.clue || "").split(/\s+/).filter(Boolean).length,
        };
      });
    }
    return state.decks[vocab];
  }

  /* the messages of one length. Never a silent fallback: a length with no message gives an empty list. */
  function inLength(clues, binId) {
    const bin = LENGTH_BINS.find((b) => b.id === binId) || LENGTH_BINS[LENGTH_BINS.length - 1];
    return clues.filter((c) => c._words >= bin.min && c._words <= bin.max);
  }

  function pickClosestClue(clues) {
    const pool = inLength(clues, state.lengthBin);
    const unseen = pool.filter((c) => !state.seenIds.has(c.id));
    const list = unseen.length ? unseen : pool;
    if (!list.length) return null;
    return list.slice().sort((a, b) => Math.abs(a._decodeElo - state.targetElo) - Math.abs(b._decodeElo - state.targetElo))[0];
  }

  function eloRange(clues) {
    const pool = inLength(clues, state.lengthBin);
    if (!pool.length) return [50, 145];
    const vals = pool.map((c) => c._decodeElo).filter(Number.isFinite).sort((a, b) => a - b);
    if (!vals.length) return [50, 145];
    const p05 = vals[Math.floor(vals.length * 0.05)];
    const p95 = vals[Math.min(vals.length - 1, Math.ceil(vals.length * 0.95))];
    const lo = Math.max(45, Math.floor(p05 / 5) * 5);
    const hi = Math.min(165, Math.max(lo + 20, Math.ceil(p95 / 5) * 5));
    return [lo, hi];
  }

  /* Where the chosen word list and length hold no message: the nearest setting that holds one. First another length
   * of the same list (the nearest, the shorter one on a tie), then the same length in the nearest other list (in
   * the order of the list of word lists), then any length there. */
  async function nearestOffer(clues) {
    const order = ["short", "medium", "long"];
    const at = order.indexOf(state.lengthBin);
    if (at >= 0 && clues.length) {
      const hit = order.map((id, i) => ({ id, i, n: inLength(clues, id).length })).filter((x) => x.n && x.i !== at)
        .sort((a, b) => (Math.abs(a.i - at) - Math.abs(b.i - at)) || (a.i - b.i))[0];
      if (hit) return { vocab: state.vocab, len: hit.id, n: hit.n };
    }
    const here = OFFERED_VOCABS.indexOf(state.vocab);
    const others = OFFERED_VOCABS.map((v, i) => ({ v, i, d: Math.abs(i - here) })).filter((x) => x.v !== state.vocab)
      .sort((a, b) => (a.d - b.d) || (a.i - b.i));
    for (const want of [state.lengthBin, "any"]) {
      for (const o of others) {
        let deck = [];
        try { deck = await ensureDeck(o.v); } catch { deck = []; }
        const n = inLength(deck, want).length;
        if (n) return { vocab: o.v, len: want, n };
      }
    }
    return null;
  }

  function recordRoundGrade(clue, grade) {
    if (!clue || clue.isFriend) return;
    const existing = state.history.find((h) => h.clueId === clue.id);
    if (existing) existing.grade = grade;
    else state.history.push({ clueId: clue.id, decodeElo: clue._decodeElo, grade });
  }

  /* only with the typed guess: the visitor's own grades of this session */
  function sessionSummaryHtml() {
    if (!state.history.length) return "";
    const est = estimateHumanDecodeElo(state.history);
    const comp = est != null ? matchingDecodingModel(est, core) : null;
    const avg = state.history.reduce((a, h) => a + h.grade, 0) / state.history.length;
    return `<p class="elo-match">
      <span>Your session: ${state.history.length} ${state.history.length === 1 ? "round" : "rounds"}, average <b>${fmt(avg, 2)} / 3</b></span>
      ${est != null ? `<span>Rough decoding ELO <span class="elo-num">~${fmt(est, 0)}</span>${comp ? `, near <b>${esc(comp.name)} ${esc(comp.effort)}</b>` : ""}</span>` : ""}
    </p>`;
  }

  function pickEncodeSecret() {
    const pool = state.poolTargets || [];
    if (!pool.length) return { id: "pool-1", secret: "irony", kind: "word", anchors: { 3: ["irony"] } };
    const wordsOnly = pool.filter((t) => t.kind === "word");
    const stmtsOnly = pool.filter((t) => t.kind === "statement");
    const bucket = state.encodeDifficulty === "easy" ? (wordsOnly.length ? wordsOnly : pool)
      : state.encodeDifficulty === "hard" ? (stmtsOnly.length ? stmtsOnly : pool)
      : pool;
    return bucket[Math.floor(Math.random() * bucket.length)] || pool[0];
  }

  async function renderDecode(my) {
    let clues = [];
    try {
      clues = await ensureDeck(state.vocab);
    } catch {
      if (my !== seq || state.draw !== render) return;
      if (!state.currentClue || !state.currentClue.isFriend) {
        root.innerHTML = `<div class="play-box">
          <div class="play-top"><h3>Round ${state.round}</h3>${modeSegHtml()}</div>
          <div class="stage none"><p class="play-none">The recorded messages for ${esc(listShort(state.vocab))} could not load.</p></div>
        </div>`;
        bindCommon();
        return;
      }
    }
    if (my !== seq || state.draw !== render) return;

    const [lo, hi] = eloRange(clues);
    if (state.targetElo < lo || state.targetElo > hi) {
      state.targetElo = Math.round(lo + (hi - lo) * 0.25);
    }
    const resetRound = () => {
      state.revealed = false;
      state.userGuess = "";
      state.selfGrade = null;
      state.whyOpen = new Set();
    };
    if (!state.currentClue || (!state.currentClue.isFriend && state.currentClue.vocabulary !== state.vocab)) {
      state.currentClue = pickClosestClue(clues);
      resetRound();
    }
    const clue = state.currentClue;
    let offer = null;
    if (!clue) {
      offer = await nearestOffer(clues);
      if (my !== seq || state.draw !== render) return;
    }

    const words = vocabWords(state.vocab);
    const ans = clue ? decodeAnswer(clue) : null;
    const writerId = clue && clue.writer && clue.writer.model && !clue.isFriend ? clue.writer.model : null;
    const writerName = writerId ? prettyModelName(writerId, core) : clue && clue.isFriend ? "A friend" : "A model";
    const writerEffort = writerId && clue.writer.effort ? clue.writer.effort : "";
    const actualElo = clue ? clue._decodeElo : null;
    const match = clue && !clue.isFriend ? matchingDecodingModel(actualElo, core) : null;

    /* the reveal: the secret, and the recorded readings of this same message that earned full credit */
    const answered = clue ? answeredOf(clue) : [];
    /* every recorded reading, also one that gave no guess (8 of the messages Play draws have one, graded 0): the
       count in the heading and the list of all readings are about these, so that no reading is left out of them */
    const recorded = clue ? (clue.readings || []) : [];
    const best = clue && state.revealed ? bestReadings(clue, core) : { all: 0, shown: [] };
    let exact = false;
    if (TYPED_GUESS && state.revealed && clue) {
      const target = {
        secret: ans.secret,
        kind: ans.kind || clue.kind || "word",
        anchors: { 3: [ans.secret].concat(ans.aliases || []) },
      };
      const [exactScore] = shortcut(target, state.userGuess);
      exact = exactScore === 3;
      if (exact && state.selfGrade == null) {
        state.selfGrade = 3;
        recordRoundGrade(clue, 3);
      }
    }
    const deepLink = clue && clue.qid ? gameDeepLink(clue.qid, clue.id || clue.row_id) : "#games";
    const strike = state.pending === "strike";
    const opening = state.pending === "open";
    state.pending = null;

    /* under the open message: one button for the reveal (or, with the typed guess, guess.txt with the field in it) */
    const revealRow = `
      <div class="row-actions">
        <button type="button" class="btn primary big" id="play-reveal">${answered.length ? "Show the secret and the guesses" : "Show the secret"}</button>
        <button type="button" class="btn" id="play-swap">Another message</button>
      </div>`;
    const typedForm = `
      <form class="you-guess" id="guess-form">
        ${fileBox("guess.txt", `<input id="guess-input" class="say" type="text" placeholder="your one guess" aria-label="Your one guess" autocomplete="off" autocapitalize="off" spellcheck="false" value="${esc(state.userGuess)}">`, { cls: "typed" })}
        <div class="row-actions">
          <button type="submit" class="btn primary big">Send it to the judge</button>
          <button type="button" class="btn" id="play-swap">Another message</button>
        </div>
      </form>`;
    const youTurn = !TYPED_GUESS || !state.revealed || !clue ? "" : `
      <div class="turn left you${state.selfGrade != null ? " judged" : ""}">
        <div class="speaker">${castHtml("human", { id: "pl-you", name: "You", react: exact ? "cheer" : "" })}</div>
        <div class="says">
          <div class="rd-files">${fileBox("guess.txt", `<div class="say">${esc(state.userGuess || "(nothing)")}</div>`, { cls: state.selfGrade != null ? "stamped" : "", after: state.selfGrade != null ? stamp(state.selfGrade) : "" })}</div>
          ${!exact && !clue.isFriend ? `
            <div class="row-actions self-grade">
              <b>How close was it? Grade yourself.</b>
              <div class="seg" role="group" aria-label="Grade your own guess">
                ${[0, 1, 2, 3].map((g) => `<button type="button" data-sg="${g}" aria-pressed="${state.selfGrade === g}">${g} / 3</button>`).join("")}
              </div>
            </div>
          ` : ""}
        </div>
      </div>`;

    const modelTurns = best.shown.map((r, i) => readingTurn({
      key: `r${i}`,
      i,
      reader: r.reader,
      effort: r.effort || "",
      guess: r.guess || r.state,
      score: r.grade,
      explanation: r.explanation,
      ruling: String(r.method || "").toLowerCase() === "exact" ? "" : String(r.why || "").trim(),      // an exact match is scored without the judge
      react: "cheer",
    })).join("");
    const countHtml = !clue || !state.revealed || clue.isFriend ? "" : `<h4 class="play-count">${best.all
      ? `${best.all} of the ${recorded.length} recorded readings of this message earned full credit${best.all > best.shown.length ? `. Here are the ${best.shown.length} by the models with the highest rating.` : ""}`
      : "No recorded reading of this message earned full credit"}</h4>`;

    /* The recorded hint of a secret's kind was written for a reader that answers, and after a colon it says how to
       answer ("give them separated by commas"). Without a typed guess only the part before the colon is shown. */
    const hint = clue ? String(clue.kind_hint || "a single word or statement") : "";
    const kindText = TYPED_GUESS ? hint : hint.split(":")[0].trim();
    const pagesHtml = !clue ? "" : state.opened ? `
      ${fileBox("message.txt", `<div class="rd-talk" id="pl-msg">${messageWordsHtml(clue.clue)}</div>`, { note: wordsText(clue._words), cls: `msg${opening ? " opening" : ""}` })}
      <p>Written with a vocabulary of ${words.length} words.${clue.isFriend ? "" : ` The secret is ${esc(kindText)}.`}</p>
      ${state.revealed ? "" : TYPED_GUESS ? typedForm : revealRow}
    ` : `
      <button type="button" class="mail-closed" id="play-open-mail" aria-label="Open message.txt">${mailIcon("message")}<span>message.txt</span></button>
      <p>A message written with a vocabulary of ${words.length} words. ${TYPED_GUESS ? "Read it and name the secret." : "Read it and work out the secret."}</p>
      <button type="button" class="btn primary big" id="play-open">Open the message</button>
    `;

    /* the two files the writer holds, as its envelopes drop them down (toggleHeld): secret.txt as the judge's tag shows it
       (under ink, its words not in the page, until the reveal), and vocab.txt as the table under the scene draws it */
    const heldPairHtml = `<span class="held-pair">
      <button type="button" class="held-mail" data-held="secret" aria-expanded="false" aria-controls="pl-held-secret" aria-label="secret.txt, the secret the writer holds">${mailIcon("secret")}</button>
      <button type="button" class="held-mail" data-held="vocab" aria-expanded="false" aria-controls="pl-held-vocab" aria-label="vocab.txt, the ${words.length} words the writer may use">${mailIcon("vocab")}</button>
    </span>`;
    const heldFilesHtml = !clue ? "" : `
      <div class="held-file" id="pl-held-secret" hidden>
        <div class="secret-tag${state.revealed ? "" : " covered"}">
          <span class="lab">${mailIcon("secret")}<span>secret.txt</span></span>
          ${state.revealed
            ? `<b><span class="ink">${esc(ans.secret)}</span></b>`
            : `<b><span class="bar" role="img" aria-label="covered until you ask for it"></span></b>`}
        </div>
      </div>
      <div class="held-file" id="pl-held-vocab" hidden>${vocabHtml(state.vocab, words, "", state.opened ? clue.clue : "")}</div>`;

    /* the judge keeps the secret under ink until the visitor asks for it; the secret's words are not in the page before */
    const seatHtml = !clue ? "" : `
      <div class="judge-seat">
        <div class="secret-tag${state.revealed ? "" : " covered"}">
          <span class="lab">${mailIcon("secret")}<span>secret.txt</span></span>
          ${state.revealed
            ? `<b><span class="ink">${esc(ans.secret)}</span></b>`
            : `<b><span class="bar" role="img" aria-label="covered until you ask for it"></span></b>`}
        </div>
        ${castHtml("judge", { id: "pl-judge", name: "Judge" })}
      </div>`;

    const afterHtml = !clue || !state.revealed ? "" : `
      <div class="play-after">
        <div class="row-actions">
          <button type="button" class="btn primary big" id="play-next">Next round</button>
          <button type="button" class="btn" id="play-harder">A harder round</button>
        </div>
        ${recorded.length > best.shown.length ? readingsHtml(recorded.map((r) => ({ score: r.grade, model: r.reader, name: prettyModelName(r.reader, core), effort: r.effort || "", guess: r.guess != null ? String(r.guess) : "" })), { drawerOnly: true, noun: recorded.length > answered.length ? "readings" : "guesses" }) : ""}
        ${!clue.isFriend ? `<a class="textlink" href="${deepLink}">Open this game with its prompts and reasoning &rarr;</a>` : ""}
        ${TYPED_GUESS ? sessionSummaryHtml() : ""}
      </div>`;

    /* a word list and a length that hold no message: one plain line, and the nearest setting that holds one */
    const lenWord = (id) => (LENGTH_BINS.find((b) => b.id === id) || {}).word || "";
    const noneHtml = () => {
      const w = lenWord(state.lengthBin);
      const line = `No ${w ? `${w} ` : ""}${esc(listShort(state.vocab))} message got full credit from at least ${MIN_FULL} recorded readings.`;
      if (!offer) return `<p class="play-none">${line}</p>`;
      const ow = lenWord(offer.len);
      const what = offer.vocab === state.vocab ? `${ow} ones` : `${ow ? `${ow} ` : ""}${esc(listShort(offer.vocab))} ones`;
      return `<p class="play-none">${line} <button type="button" class="btn" id="play-offer" data-go-vocab="${esc(offer.vocab)}" data-go-len="${esc(offer.len)}">Show the ${intFmt(offer.n)} ${what}</button></p>`;
    };
    const total = state.totals[state.vocab];
    const poolNote = total == null ? "" : `<p class="pool-note">Play draws only messages that got full credit from at least ${MIN_FULL} recorded readings: ${intFmt(clues.length)} of the ${intFmt(total)} recorded ${esc(listShort(state.vocab))} messages (${["short", "medium", "long"].map((id) => `${intFmt(inLength(clues, id).length)} ${id}`).join(", ")}).</p>`;

    root.innerHTML = `
      <div class="play-box">
        <div class="play-top">
          <h3>${clue && clue.isFriend ? "A friend sent you a message" : `Round ${state.round}`}</h3>
          ${modeSegHtml()}
        </div>

        ${clue ? `
          <div class="stage${state.opened ? " is-open" : ""}${state.revealed ? " revealed" : ""}${strike ? " struck-now" : ""}${state.opened && clue._words > 120 ? " wide-msg" : ""}">
            <div class="sender">
              ${heldPairHtml}
              ${castHtml(clue.isFriend ? "human" : whoOf(writerId), { id: "pl-writer", name: writerName })}
              ${effortHtml(writerEffort)}
            </div>
            <div class="pages">${heldFilesHtml}${pagesHtml}</div>
            ${seatHtml}
            ${countHtml}
            ${youTurn}
            ${modelTurns}
          </div>

          ${vocabHtml(state.vocab, words, "", state.opened ? clue.clue : "")}
          ${afterHtml}
        ` : `
          <div class="stage none">${noneHtml()}</div>

          ${vocabHtml(state.vocab, words, "", "")}
        `}

        <div class="stack play-folds">
          <details class="more" data-open="settingsOpen"${state.settingsOpen ? " open" : ""}>
            <summary>Choose the word list, the length and the difficulty</summary>
            <div class="body play-settings">
              ${pickHtml("Word list", "vocab", OFFERED_VOCABS.map((v) => [v, LIST_NAMES[v] || v]), state.vocab)}
              ${pickHtml("Message length", "len", LENGTH_BINS.map((b) => [b.id, b.label]), state.lengthBin)}
              <div class="pick-row">
                <label class="pick-lab" for="play-elo">Target decoding difficulty</label>
                <div class="slide">
                  <span>Easy (${lo})</span>
                  <input id="play-elo" type="range" min="${lo}" max="${hi}" step="2" value="${Math.round(state.targetElo)}">
                  <span>Hard (${hi})</span>
                  <b id="play-elo-now">${Math.round(state.targetElo)} ELO</b>
                </div>
              </div>
              ${clue && !clue.isFriend ? `<div class="pick-row">
                <span class="pick-lab">This message's decoding difficulty</span>
                <b class="elo-num">${fmt(actualElo, 0)} ELO</b>
              </div>` : ""}
              ${match ? `<div class="pick-row">
                <span class="pick-lab">Comparable reader</span>
                <span class="match"><b>${esc(match.name)}</b> <span class="effort">${esc(match.effort)} effort</span> <b class="elo-num">${fmt(match.elo, 0)} ELO</b></span>
              </div>` : ""}
              ${poolNote}
            </div>
          </details>
        </div>
      </div>
    `;

    fitReadingLists(root);
    fitVocab(root);
    /* A new round replaces the old one, which was much taller once revealed, and the page would keep its scroll: the
       window then showed what lies under the game. So when the new round's head is above the window, it comes back
       under the bar, at once (the owner, 8 December 2026: "When I click "next round", the page bounces in a random,
       wrong direction"). A round whose head is in view does not move. */
    if (state.toRound) {
      state.toRound = false;
      const box = root.querySelector(".play-box");
      const bar = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--bar-h")) || 72;
      const top = box ? box.getBoundingClientRect().top : bar;
      if (top < bar) window.scrollTo({ top: Math.max(0, window.scrollY + top - bar - 18), behavior: "auto" });
    }
    if (opening) playOpening();
    if (strike) playStrike();

    bindCommon();
    /* another message of the chosen settings: the nearest in difficulty that has not been shown yet */
    const draw = ({ count = false, harder = false } = {}) => {
      if (clue && !clue.isFriend) state.seenIds.add(clue.id);
      if (count) state.round += 1;
      if (harder) state.targetElo = Math.min(hi, state.targetElo + 10);
      state.currentClue = pickClosestClue(clues);
      resetRound();
      if (state.opened) state.pending = "open";
      state.toRound = true;
      render();
    };
    const openIt = () => { state.opened = true; state.pending = "open"; render(); };
    root.querySelectorAll("#play-open, #play-open-mail").forEach((b) => b.addEventListener("click", openIt));
    const you = root.querySelector("#pl-you");
    const gi = root.querySelector("#guess-input");
    if (gi) {
      gi.addEventListener("input", () => { state.userGuess = gi.value; });
      if (you) {
        gi.addEventListener("focus", () => you.setAttribute("pose", "think"));
        gi.addEventListener("blur", () => you.setAttribute("pose", "idle"));
      }
    }
    root.querySelectorAll("[data-vocab]").forEach((bt) => bt.addEventListener("click", () => {
      if (bt.dataset.vocab === state.vocab) return;
      state.vocab = bt.dataset.vocab;
      state.currentClue = null;
      resetRound();
      if (state.opened) state.pending = "open";
      render();
    }));
    root.querySelectorAll("[data-len]").forEach((bt) => bt.addEventListener("click", () => {
      if (bt.dataset.len === state.lengthBin) return;
      state.lengthBin = bt.dataset.len;
      state.currentClue = null;
      resetRound();
      if (state.opened) state.pending = "open";
      render();
    }));
    const offerBtn = root.querySelector("#play-offer");
    if (offerBtn) {
      offerBtn.addEventListener("click", () => {
        state.vocab = offerBtn.dataset.goVocab;
        state.lengthBin = offerBtn.dataset.goLen;
        state.currentClue = null;
        resetRound();
        if (state.opened) state.pending = "open";
        render();
      });
    }
    const eloIn = root.querySelector("#play-elo");
    if (eloIn) {
      eloIn.addEventListener("input", () => { root.querySelector("#play-elo-now").textContent = `${eloIn.value} ELO`; });
      eloIn.addEventListener("change", (e) => {
        state.targetElo = Number(e.target.value);
        state.currentClue = pickClosestClue(clues);
        resetRound();
        if (state.opened) state.pending = "open";
        render();
      });
    }
    const revealBtn = root.querySelector("#play-reveal");
    if (revealBtn) {
      revealBtn.addEventListener("click", () => {
        state.revealed = true;
        state.pending = "strike";
        if (clue && !clue.isFriend) state.seenIds.add(clue.id);
        render();
      });
    }
    const form = root.querySelector("#guess-form");
    if (form) {
      form.addEventListener("submit", (e) => {
        e.preventDefault();
        state.userGuess = (root.querySelector("#guess-input").value || "").trim();
        state.revealed = true;
        state.pending = "strike";
        if (clue && !clue.isFriend) state.seenIds.add(clue.id);
        render();
      });
    }
    const swap = root.querySelector("#play-swap");
    if (swap) swap.addEventListener("click", () => draw());
    root.querySelectorAll("[data-sg]").forEach((b) => b.addEventListener("click", () => {
      state.selfGrade = Number(b.dataset.sg);
      recordRoundGrade(clue, state.selfGrade);
      render();
    }));
    const nextBtn = root.querySelector("#play-next");
    if (nextBtn) nextBtn.addEventListener("click", () => draw({ count: true }));
    const harderBtn = root.querySelector("#play-harder");
    if (harderBtn) harderBtn.addEventListener("click", () => draw({ count: true, harder: true }));
  }

  /* Live readers, with the visitor's own key and only after the visitor's click on "Ask live models". This is the one
   * path in Play that calls a model provider. Without a key it opens the key dialog and stops if no key is given. */
  async function runLiveDecode(cleanedText) {
    await ensureEngine();
    let prov = activeProvider();
    if (!prov && typeof openKeyDialog === "function") {
      await openKeyDialog();
      prov = activeProvider();
    }
    if (!prov) return;

    const toPlayer = (id) => {
      if (prov === "openrouter") return { provider: "openrouter", model: id, effort: "low" };
      const m = modelsFor(prov).find((x) => x.openrouter_id === id);
      return m ? { provider: prov, model: m.id, effort: "low" } : null;
    };
    const targets = (prov === "openrouter" ? LIVE_READERS : LIVE_READERS.filter((id) => id.startsWith(`${PROVIDER_LAB[prov]}/`)))
      .map((id) => ({ id, player: toPlayer(id) }))
      .filter((x) => x.player);

    if (!targets.length) {
      state.liveError = `No matching reader models for provider "${prov}".`;
      (state.draw || render)();
      return;
    }

    state.liveBusy = true;
    state.liveError = "";
    state.liveResults = null;
    state.whyOpen = new Set();
    (state.draw || render)();
    try {
      const target = state.encodeSecret;
      const out = await Promise.all(targets.map(async ({ id, player }) => {
        /* the engine's name for the message is `clue` (play/js/game/engine.js decode). It was passed as `clueText`
           before, so the reader's prompt ended in "EXPLANATION: undefined". */
        const res = await engineSession.decode(player, { vocabulary: state.vocab, target, clue: cleanedText });
        if (res.status !== "ok") {
          return { id, guess: `(failed: ${res.problem || "error"})`, score: null, failed: true };
        }
        const [sc] = shortcut(target, res.value.guess);
        return {
          id,
          guess: res.value.guess,
          explanation: res.value.reasoning || "",
          score: sc,
          failed: false,
        };
      }));
      state.liveResults = out;
    } catch (err) {
      state.liveError = String(err && err.message || err);
    } finally {
      state.liveBusy = false;
      (state.draw || render)();
    }
  }

  async function renderEncode(my) {
    await ensureEngine();
    if (my !== seq || state.draw !== render) return;
    if (!state.encodeSecret) state.encodeSecret = pickEncodeSecret();
    const game = getGame(state.vocab);
    const words = vocabWords(state.vocab);
    const cleaned = cleanForGame(state.encodeDraft, game);
    const sec = state.encodeSecret;
    const prov = activeProvider();
    const countsText = (c) => `${wordsText(c.words)} kept, ${intFmt(c.struck)} blanked to ___`;
    const previewHtml = (c) => (c.text ? renderCleanText(c.text) : `<span class="hint">Nothing yet. Start typing.</span>`);

    /* a live reader's guess is only checked for an exact match in this browser: no judge is called */
    const liveTurns = (state.liveResults || []).map((r, i) => readingTurn({
      key: `l${i}`,
      i,
      reader: r.id,
      guess: r.guess,
      score: r.score,
      explanation: r.explanation,
      note: r.failed || r.score === 3 ? "" : "Not an exact match with the secret. No judge is called here: compare the two yourself.",
    })).join("");

    root.innerHTML = `
      <div class="play-box">
        <div class="play-top">
          <h3>Write a message for this secret</h3>
          ${modeSegHtml()}
        </div>

        <div class="stage encode">
          <div class="sender">
            <div class="secret-tag"><span class="lab">${mailIcon("secret")}<span>secret.txt</span></span><b>${esc(sec.secret)}</b></div>
            ${castHtml("human", { id: "pl-writer", name: "You" })}
          </div>
          <div class="pages">
            ${fileBox("message.txt", `<textarea id="enc-draft" rows="3" placeholder="write with the words of vocab.txt" aria-label="Your message">${esc(state.encodeDraft)}</textarea>`, { note: `<span id="enc-counts">${countsText(cleaned)}</span>`, cls: "msg draft" })}
            <p>Describe the secret with a vocabulary of ${words.length} words. Any other word is blanked before a reader sees it. The secret is a ${esc(sec.kind || "word")} from a separate practice pool.</p>
            <div class="stack">
              <h4>What a reader would see</h4>
              <div class="live-preview" id="enc-preview">${previewHtml(cleaned)}</div>
            </div>
          </div>
          ${vocabHtml(state.vocab, words, "Click a word to add it.", state.encodeDraft)}
          ${liveTurns}
        </div>

        <div class="play-after">
          <div class="row-actions">
            <button type="button" class="btn primary big" id="enc-share">Copy a link to challenge a friend</button>
            <button type="button" class="btn" id="enc-live"${state.liveBusy ? " disabled" : ""}>${state.liveBusy ? "Asking models…" : prov ? `Ask live models (${prov})` : "Ask live models with your own key"}</button>
          </div>
          <div class="row-actions">
            <button type="button" class="btn" id="enc-new">New secret</button>
            ${openKeyDialog ? `<button type="button" class="btn" id="enc-key-cfg">${prov ? "Change API key" : "Set API key"}</button>` : ""}
          </div>
          <p id="enc-share-msg" role="status" hidden></p>
          ${state.liveError ? `<p class="err">${esc(state.liveError)}</p>` : ""}
        </div>

        <div class="stack play-folds">
          <details class="more" data-open="settingsOpen"${state.settingsOpen ? " open" : ""}>
            <summary>Choose the word list and the kind of secret</summary>
            <div class="body play-settings">
              ${pickHtml("Word list", "vocab", OFFERED_VOCABS.map((v) => [v, LIST_NAMES[v] || v]), state.vocab)}
              ${pickHtml("Kind of secret", "ediff", [["easy", "Single word or concept"], ["medium", "Mixed (words & statements)"], ["hard", "Whole statement"]], state.encodeDifficulty)}
            </div>
          </details>
        </div>
      </div>
    `;

    bindCommon();
    root.querySelectorAll("[data-vocab]").forEach((bt) => bt.addEventListener("click", () => {
      if (bt.dataset.vocab === state.vocab) return;
      state.vocab = bt.dataset.vocab;
      render();
    }));
    root.querySelectorAll("[data-ediff]").forEach((bt) => bt.addEventListener("click", () => {
      if (bt.dataset.ediff === state.encodeDifficulty) return;
      state.encodeDifficulty = bt.dataset.ediff;
      state.encodeSecret = pickEncodeSecret();
      state.liveResults = null;
      render();
    }));
    root.querySelector("#enc-new").addEventListener("click", () => {
      state.encodeSecret = pickEncodeSecret();
      state.encodeDraft = "";
      state.liveResults = null;
      render();
    });
    const draft = root.querySelector("#enc-draft");
    draft.addEventListener("input", () => {
      state.encodeDraft = draft.value;
      markVocab(root, state.encodeDraft);
      const c = cleanForGame(state.encodeDraft, game);
      root.querySelector("#enc-preview").innerHTML = previewHtml(c);
      root.querySelector("#enc-counts").textContent = countsText(c);
      const me = root.querySelector("#pl-writer");
      if (me) {
        me.setAttribute("pose", "talk");
        clearTimeout(typingPause);
        typingPause = setTimeout(() => me.setAttribute("pose", "idle"), 500);
      }
    });
    const say = (text) => { const el = root.querySelector("#enc-share-msg"); el.textContent = text; el.hidden = false; };
    fitVocab(root);
    root.querySelectorAll(".play-vocab .lex-word").forEach((chip) => chip.addEventListener("click", () => {
      state.encodeDraft = (state.encodeDraft ? `${state.encodeDraft.trimEnd()} ` : "") + (chip.dataset.word || chip.textContent);
      draft.value = state.encodeDraft;
      draft.dispatchEvent(new Event("input"));
      draft.focus();
    }));
    root.querySelector("#enc-share").addEventListener("click", async () => {
      const c = cleanForGame(state.encodeDraft, game);
      if (!c.text.trim()) { say("Write a message first."); return; }
      const payload = btoa(unescape(encodeURIComponent(JSON.stringify({ v: state.vocab, q: sec.id || "", k: sec.kind || "word", s: sec.secret, c: c.text }))));
      const url = `${location.origin}${location.pathname}#m=${encodeURIComponent(payload)}`;
      sound.play("send", 0.275);
      try { await navigator.clipboard.writeText(url); say("Challenge link copied."); }
      catch { say(url); }
    });
    root.querySelector("#enc-live").addEventListener("click", () => {
      const c = cleanForGame(state.encodeDraft, game);
      if (!c.text.trim()) { state.liveError = "Write a message first."; render(); return; }
      runLiveDecode(c.text);
    });
    const cfg = root.querySelector("#enc-key-cfg");
    if (cfg && openKeyDialog) cfg.addEventListener("click", async () => { await openKeyDialog(); (state.draw || render)(); });
  }

  function render() {
    clearTimers();
    clearTimeout(typingPause);
    seq += 1;
    if (state.mode === "encode") renderEncode(seq);
    else renderDecode(seq);
  }

  state.draw = render;
  render();
}
