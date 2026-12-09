// Vocabularies: a port of pst/games.py (word lists and their layout inside a prompt).
import { PROTOCOL } from "./protocol-data.js";

export const WORD_KINDS = ["world", "do", "how", "glue"];
const INDENT = "   ";

/** The five vocabularies a visitor can play, in menu order. Bear-Eat-Fish v0 (with its translation key) is not offered. */
export const OFFERED = PROTOCOL.offered.slice();

export function getGame(id) {
  const g = PROTOCOL.vocabularies[id];
  if (!g) throw new Error(`unknown vocabulary ${JSON.stringify(id)}; the vocabularies are ${OFFERED.join(", ")}`);
  return g;
}

/** The vocabulary in the order supplied to both players (pst.games.game_words). */
export function gameWords(game) {
  if (game.words.vocabulary) return game.words.vocabulary.slice();
  return WORD_KINDS.flatMap((kind) => game.words[kind]);
}

/** One indented line for a flat vocabulary, or the four grouped lines (pst.games.word_list_text). */
export function wordListText(game) {
  if (game.words.vocabulary) return INDENT + gameWords(game).join(", ");
  return WORD_KINDS.map((kind) => INDENT + game.words[kind].join(", ")).join(",\n");
}

/** Always "" for the offered games: only the historical Bear-Eat-Fish v0 had a translation table. */
export function wordTableText(_game) {
  return "";
}

export function isEntryGame(game) {
  return game.word_units === "vocabulary-entries";
}

/** Short labels for menus. */
export const VOCAB_LABELS = {
  "person-do-thing": "Person-Do-Thing (33 words)",
  "thing-do-thing": "Thing-Do-Thing (20 words)",
  "bear-eat-fish-v1": "Bear-Eat-Fish (20 words)",
  "gen-z-v2": "Gen-Z (33 entries)",
  "brain-fuck-v1": "Five words (apple, brain, can, fuck, plus)",
};
