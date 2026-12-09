// The three prompts, filled from the templates in evals/: a port of pst/prompts.py.
// Golden tests rebuild recorded prompts from their inputs and require the same sha256.
import { PROTOCOL } from "./protocol-data.js";
import { gameWords, wordListText, wordTableText, isEntryGame } from "./games.js";

export const SCORES = PROTOCOL.scores.slice(); // ["3", "2.5", "2", "1.5", "1", "0.5", "0"]
const PLACEHOLDER = /\{([a-z_]+)\}/g;
const SCORE_COLUMN_WIDTH = 5;

export const LENGTH_PROTOCOLS = ["cap-encouragement-v0", "full-budget-aim-v1", "aim-range-25-v2",
  "match-target-range-v3", "explanation-word-range-v4", "count-target-range-v5"];
/** The writer budget rule of the latest recorded study (results/short-encodings-gen-z-20261121). */
export const LATEST_LENGTH_PROTOCOL = "count-target-range-v5";

export function parts() {
  return PROTOCOL.parts;
}

/** Put the values into the template in one pass; inserted text is never scanned again (pst.prompts.fill). */
export function fill(template, values) {
  return template.replace(PLACEHOLDER, (_m, name) => {
    if (!Object.prototype.hasOwnProperty.call(values, name)) {
      throw new Error(`the prompt template has a placeholder with no value: {${name}}`);
    }
    return values[name];
  });
}

/** The wording for the question's kind; a list has its first N replaced by the number of items. */
export function kindText(wordingByKind, question) {
  let text = wordingByKind[question.kind];
  if (text === undefined) throw new Error(`no wording for kind ${JSON.stringify(question.kind)}`);
  if (question.kind === "list") text = text.replace("N", String(question.items.length));
  return text;
}

export function ruleText(wording, question) {
  return Object.prototype.hasOwnProperty.call(wording, question.kind) ? wording[question.kind] : wording.default;
}

/** One line per score that has examples, highest first: the score padded to 5, then the examples joined by " | ". */
export function anchorsText(question) {
  const anchors = question.anchors || {};
  return SCORES.filter((s) => anchors[s] && anchors[s].length)
    .map((s) => s.padEnd(SCORE_COLUMN_WIDTH) + anchors[s].join(" | "))
    .join("\n");
}

function gameValues(game) {
  return {
    game_name: game.prompt_name || game.name,
    word_count: String(gameWords(game).length),
    word_list: wordListText(game),
    word_table: wordTableText(game),
  };
}

export function encoderPrompt(game, question) {
  const p = parts();
  const values = {
    ...gameValues(game),
    max_words: String(p.max_words),
    meaning_rule: ruleText(p.meaning_rule, question),
    kind: kindText(p.encoder_kind, question),
    phrase: question.secret,
  };
  let template = PROTOCOL.templates.encoder;
  if (isEntryGame(game)) {
    const start = template.indexOf("\n2. ");
    const end = template.indexOf("\n4. ", start);
    if (start < 0 || end < 0) throw new Error("encoder template: rules 2 and 4 not found");
    template = template.slice(0, start) + "\n" + PROTOCOL.entry_rules + "\n" + template.slice(end);
  }
  return fill(template, values);
}

/** A budget-specific writer prompt (pst.prompts.encoder_prompt_for_budget). */
export function encoderPromptForBudget(game, question, wordCap, lengthProtocol = LATEST_LENGTH_PROTOCOL) {
  if (!Number.isInteger(wordCap) || wordCap < 1 || wordCap > 1000) {
    throw new Error("The game word budget must be an integer between 1 and 1000");
  }
  const original = encoderPrompt(game, question);
  const oldCap = parts().max_words;
  const oldRule = `4. At most ${oldCap} words. Longer explanations are better: say as much as you can within the limit.`;
  if (original.split(oldRule).length - 1 !== 1) throw new Error("The archived encoder length rule is missing or ambiguous");
  let rule;
  if (lengthProtocol === "cap-encouragement-v0") {
    rule = oldRule.replace(`At most ${oldCap} words.`, `At most ${wordCap} words.`);
  } else if (lengthProtocol === "full-budget-aim-v1") {
    rule = fill(PROTOCOL.length_rules[lengthProtocol], { max_words: String(wordCap) });
  } else if (["aim-range-25-v2", "match-target-range-v3", "explanation-word-range-v4", "count-target-range-v5"].includes(lengthProtocol)) {
    const minimum = Math.floor((3 * wordCap + 3) / 4);
    if ((lengthProtocol === "explanation-word-range-v4" || lengthProtocol === "count-target-range-v5") && minimum === wordCap) {
      rule = `4. Generate an explanation that uses exactly ${wordCap} ${wordCap === 1 ? "word" : "words"}.`;
    } else {
      rule = fill(PROTOCOL.length_rules[lengthProtocol], { min_words: String(minimum), max_words: String(wordCap) });
    }
  } else {
    throw new Error(`Unknown writer length protocol ${JSON.stringify(lengthProtocol)}`);
  }
  // Python's str.replace replaces every occurrence; the count check above guarantees exactly one.
  return original.split(oldRule).join(rule);
}

export function decoderPrompt(game, question, cleanedExplanation) {
  const p = parts();
  const values = {
    ...gameValues(game),
    kind_hint: kindText(p.decoder_kind, question),
    reading_rule: ruleText(p.reading_rule, question),
    explanation: cleanedExplanation,
  };
  let template = PROTOCOL.templates.decoder;
  if (isEntryGame(game)) {
    template = template.replace("\nSo the explanation", "\nEach listed entry counts as one game word.\n\nSo the explanation");
  }
  return fill(template, values);
}

export function evaluatorPrompt(question, guess) {
  const p = parts();
  return fill(PROTOCOL.templates.evaluator, {
    kind_note: kindText(p.evaluator_kind_note, question),
    secret: question.secret,
    anchors: anchorsText(question),
    guess,
  });
}

/** The answer-type hint exactly as the decoder sees it ("The secret is ___."). */
export function decoderKindHint(question) {
  return kindText(parts().decoder_kind, question);
}

/** Header/clue split of a decoder prompt: everything before "\nEXPLANATION: " and the clue after it. */
export function splitDecoderPrompt(prompt) {
  const i = prompt.lastIndexOf("\nEXPLANATION: ");
  return i < 0 ? null : { header: prompt.slice(0, i), clue: prompt.slice(i + "\nEXPLANATION: ".length) };
}
