// The cleaning step between the encoder and the decoder: a port of pst/clean.py,
// which is itself a port of the JavaScript `clean` in setup_page/template.html.
// Golden tests (tests/clean.golden.test.mjs) require this to reproduce the Python
// output exactly on recorded encoder replies from all five vocabularies.
import { gameWords, isEntryGame } from "./games.js";

export const MAX_WORDS = 1000;

// Exactly JavaScript's \s (the Python port spells the same set out by hand).
const WHITESPACE_RUN = /[\t\n\v\f\r \u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]+/g;
const NOT_ALLOWED = /[^a-z.,!?;:'"()\-]/;
const LETTER = /[a-z]/;
const LETTERS_OR_MARKS = /[a-z]+|[^a-z]+/g;
const LETTER_OR_UNDERSCORE = /[a-z_]/;
export const ENTRY_PUNCTUATION = `.,!?;:'"()`;

function normalise(text) {
  // text.lower(), whitespace runs to one space, then strip(" ")
  return text.toLowerCase().replace(WHITESPACE_RUN, " ").replace(/^ +| +$/g, "");
}

/** Clean for a game: entry-based for Gen-Z v2, word-based for every other vocabulary (pst.clean.clean_for_game). */
export function cleanForGame(text, game) {
  if (isEntryGame(game)) return cleanEntries(text, new Set(gameWords(game)));
  return clean(text, gameWords(game));
}

function lstripChars(s, chars) {
  let i = 0;
  while (i < s.length && chars.includes(s[i])) i++;
  return s.slice(i);
}

function rstripChars(s, chars) {
  let j = s.length;
  while (j > 0 && chars.includes(s[j - 1])) j--;
  return s.slice(0, j);
}

/** Count each space-separated vocabulary entry once, including a compound, numeral or emoji (pst.clean._clean_entries). */
export function cleanEntries(text, allowed) {
  const normalized = normalise(text);
  const out = [];
  let words = 0, struck = 0, dropped = 0, cut = 0;
  for (const chunk of normalized ? normalized.split(" ") : []) {
    const afterLeading = lstripChars(chunk, ENTRY_PUNCTUATION);
    const entry = rstripChars(afterLeading, ENTRY_PUNCTUATION);
    if (!entry) { dropped++; continue; }
    if (words === MAX_WORDS) { cut++; continue; }
    words++;
    if (allowed.has(entry)) {
      out.push(chunk);
    } else {
      struck++;
      const leading = chunk.slice(0, chunk.length - afterLeading.length);
      const trailing = afterLeading.slice(entry.length);
      out.push(leading + "___" + trailing);
    }
  }
  return { text: out.join(" "), words, struck, dropped, cut };
}

/**
 * Strike out what the game does not allow, and count it (pst.clean.clean).
 * Returns {text, words, struck, dropped, cut}: text is what the decoder sees (lower case, one line);
 * words counted (not including the ones cut); struck replaced by ___; dropped chunks of marks with no
 * word in them; cut words past the 1000th.
 */
export function clean(text, allowedWords) {
  if (typeof allowedWords === "string") throw new TypeError("allowedWords must be a collection of words, not one string");
  const allowed = allowedWords instanceof Set ? allowedWords : new Set(allowedWords);
  const s = normalise(text);
  const out = [];
  let nWords = 0, struck = 0, dropped = 0, cut = 0;
  for (const chunk of s ? s.split(" ") : []) {
    if (NOT_ALLOWED.test(chunk)) {
      // A digit, a symbol, an emoji or a non-English letter: one word, struck whole.
      nWords++;
      if (nWords > MAX_WORDS) { cut++; continue; }
      struck++;
      out.push("___");
      continue;
    }
    if (!LETTER.test(chunk)) { dropped++; continue; }
    let piece = "";
    for (const part of chunk.match(LETTERS_OR_MARKS)) {
      if (!LETTER.test(part[0])) { piece += part; continue; } // a run of marks stays as it is
      nWords++;
      if (nWords > MAX_WORDS) { cut++; continue; }
      if (allowed.has(part)) piece += part;
      else { piece += "___"; struck++; }
    }
    if (LETTER_OR_UNDERSCORE.test(piece)) out.push(piece);
  }
  return { text: out.join(" "), words: nWords - cut, struck, dropped, cut };
}

/**
 * For the encode editor: the cleaned text plus, per input chunk, what the cleaner did with it,
 * so the page can show struck words live. Uses clean()/cleanEntries() for the totals, so the
 * preview can never disagree with what is sent.
 */
export function explainClean(text, game) {
  const result = cleanForGame(text, game);
  const tokens = [];
  const entryGame = isEntryGame(game);
  const allowed = new Set(gameWords(game));
  const s = normalise(text);
  let counted = 0;
  for (const chunk of s ? s.split(" ") : []) {
    if (entryGame) {
      const afterLeading = lstripChars(chunk, ENTRY_PUNCTUATION);
      const entry = rstripChars(afterLeading, ENTRY_PUNCTUATION);
      if (!entry) { tokens.push({ chunk, status: "dropped", shown: "" }); continue; }
      if (counted === MAX_WORDS) { tokens.push({ chunk, status: "cut", shown: "" }); continue; }
      counted++;
      if (allowed.has(entry)) tokens.push({ chunk, status: "ok", shown: chunk });
      else {
        const leading = chunk.slice(0, chunk.length - afterLeading.length);
        const trailing = afterLeading.slice(entry.length);
        tokens.push({ chunk, status: "struck", shown: leading + "___" + trailing, why: entryWhy(entry, allowed) });
      }
      continue;
    }
    if (NOT_ALLOWED.test(chunk)) {
      counted++;
      tokens.push({ chunk, status: counted > MAX_WORDS ? "cut" : "struck", shown: counted > MAX_WORDS ? "" : "___",
        why: "contains a digit, symbol, emoji or non-English letter" });
      continue;
    }
    if (!LETTER.test(chunk)) { tokens.push({ chunk, status: "dropped", shown: "", why: "marks with no word are dropped" }); continue; }
    let piece = "";
    let any = false, bad = [];
    for (const part of chunk.match(LETTERS_OR_MARKS)) {
      if (!LETTER.test(part[0])) { piece += part; continue; }
      counted++;
      if (counted > MAX_WORDS) continue;
      if (allowed.has(part)) piece += part;
      else { piece += "___"; any = true; bad.push(part); }
    }
    tokens.push({ chunk, status: any ? "struck" : (counted > MAX_WORDS ? "cut" : "ok"), shown: LETTER_OR_UNDERSCORE.test(piece) ? piece : "",
      why: any ? `not on the list: ${bad.join(", ")}` : undefined });
  }
  return { result, tokens };
}

function entryWhy(entry, allowed) {
  for (const word of allowed) {
    if (word.includes("-") && word.replace(/-/g, "") === entry.replace(/-/g, "")) return `write it as listed: ${word}`;
  }
  if (/[.,!?;:'"()]/.test(entry)) return "punctuation may only sit at either end of an entry";
  return "not an entry on the list";
}
