// Checks a program makes on a decoder's reply without asking an evaluator: a port of pst/score.py,
// plus to_scale from pst/run.py (how an evaluator's number becomes a grade).
import { PY_WS } from "./parse.js";

const ARTICLES = ["the ", "a ", "an "];
const ASCII_PUNCT = `!"#$%&'()*+,-./:;<=>?@[\\]^_\`{|}~`; // string.punctuation
const PUNCT_CATEGORY = /^\p{P}$/u;

function isOuterMark(ch) {
  return PY_WS.includes(ch) || ASCII_PUNCT.includes(ch) || PUNCT_CATEGORY.test(ch);
}

/** Python's " ".join(text.split()): split on runs of Python whitespace, drop empties. */
function pySplitJoin(text) {
  const parts = [];
  let cur = "";
  for (const ch of text) {
    if (PY_WS.includes(ch)) { if (cur) { parts.push(cur); cur = ""; } }
    else cur += ch;
  }
  if (cur) parts.push(cur);
  return parts.join(" ");
}

/** Lower case, single spaces, no outer punctuation, no leading article (pst.score._normalise). */
export function normalise(text) {
  let t = pySplitJoin(text.toLowerCase());
  const chars = Array.from(t); // code points, as Python indexes them
  let start = 0, end = chars.length;
  while (start < end && isOuterMark(chars[start])) start++;
  while (end > start && isOuterMark(chars[end - 1])) end--;
  t = chars.slice(start, end).join("");
  for (const article of ARTICLES) {
    if (t.startsWith(article)) return t.slice(article.length);
  }
  return t;
}

/**
 * Score a guess that needs no evaluator: [3, "exact"] when it equals the secret or one of its
 * 3-point examples after normalising; [null, null] when the evaluator must score it.
 */
export function shortcut(question, guess) {
  if (typeof guess !== "string") return [null, null];
  const wanted = new Set([normalise(question.secret)]);
  for (const example of (question.anchors && question.anchors["3"]) || []) wanted.add(normalise(example));
  wanted.delete("");
  if (wanted.has(normalise(guess))) return [3.0, "exact"];
  return [null, null];
}

/** The evaluator's number clamped to 0..3 and rounded to the nearest half, a tie going up (pst.run.to_scale). */
export function toScale(score) {
  const s = Math.min(3.0, Math.max(0.0, score));
  return Math.floor(s * 2 + 0.5) / 2;
}

const PY_WS_CLASS = "\\t\\n\\u000b\\u000c\\r\\u001c-\\u001f \\u0085\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";
const W = "[\\p{L}\\p{N}_]"; // Python's Unicode \w (str.isalnum() or underscore), closely
const S = `[^${PY_WS_CLASS}]`;
const QUOTED = new RegExp(
  '"([^"]*)"' +
  "|\u201c([^\u201d]*)\u201d" +
  `|(?<![\\p{L}\\p{N}_'\u2019])'(?=${S})([^\\n]*?)(?<=${S})'(?!${W})` +
  `|(?<![\\p{L}\\p{N}_'\u2019])\u2018(?=${S})([^\\n]*?)(?<=${S})\u2019(?!${W})`,
  "gu");
const SENTENCE_MARKS = ".,;:!?\u2026";

function rstripChars(s, chars) {
  let j = s.length;
  while (j > 0 && chars.includes(s[j - 1])) j--;
  return s.slice(0, j);
}

function isIn(passage, cleaned) {
  if (cleaned.includes(passage)) return true;
  const bare = pyStripLocal(rstripChars(pyStripLocal(passage), SENTENCE_MARKS)).replace(new RegExp(`[${PY_WS_CLASS}]+$`, "u"), "");
  return Boolean(bare) && bare !== passage && cleaned.includes(bare);
}

function pyStripLocal(s) {
  let i = 0, j = s.length;
  while (i < j && PY_WS.includes(s[i])) i++;
  while (j > i && PY_WS.includes(s[j - 1])) j--;
  return s.slice(i, j);
}

/** Look up every quoted passage of the reasoning in the cleaned explanation (pst.score.misquotes). */
export function misquotes(reasoning, cleanedExplanation) {
  let quotes = 0;
  const missing = [];
  for (const m of reasoning.matchAll(QUOTED)) {
    const passage = m.slice(1).find((g) => g !== undefined);
    if (!pyStripLocal(passage)) continue;
    quotes++;
    if (!isIn(passage.toLowerCase(), cleanedExplanation)) missing.push(passage);
  }
  return { quotes, missing };
}

/** Cut the text after its limit-th word (a word is a run of non-whitespace); [text, words cut] (pst.score.cut_words). */
export function cutWords(text, limit = 1000) {
  if (limit < 0) throw new Error("limit cannot be negative");
  const re = new RegExp(`${S}+`, "gu");
  const ends = [];
  for (const m of text.matchAll(re)) ends.push(m.index + m[0].length);
  if (ends.length <= limit) return [text, 0];
  const kept = limit ? text.slice(0, ends[limit - 1]) : "";
  return [kept, ends.length - limit];
}
