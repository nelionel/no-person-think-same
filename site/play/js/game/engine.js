// The benchmark game, stage by stage, with the harness's rules (pst/run.py):
//   encode   parse {"explanation": str}; clean; a clue with no word left gives the decoders nothing (no call)
//   decode   parse {"guess": str, "reasoning": str}; the guess must not be empty; reasoning cut at 1000 words
//   judge    exact/alias matcher first; otherwise the evaluator prompt with the target's anchors,
//            parse {"score": float, "why": str}, clamp to 0..3 and round to the nearest half
//   retry    a reply that ended normally but cannot be read is asked for once more; a reply cut short by a
//            filter or by max_tokens is not
import { getGame } from "../harness/games.js";
import { cleanForGame } from "../harness/clean.js";
import { encoderPrompt, encoderPromptForBudget, decoderPrompt, evaluatorPrompt, LATEST_LENGTH_PROTOCOL, SCORES } from "../harness/prompts.js";
import { parseReply, ENCODER_KEYS, DECODER_KEYS, EVALUATOR_KEYS } from "../harness/parse.js";
import { shortcut, toScale, cutWords } from "../harness/score.js";
import { callModel } from "../providers/client.js";
import { endedNormally, costOf, PROVIDERS } from "../providers/wire.js";
import { worstCaseUsd, BudgetError } from "../providers/budget.js";
import { findModel, maxTokensFor } from "../providers/catalog.js";

export const REASONING_MAX_WORDS = 1000;
export const JUDGE_MAX_TOKENS = 6000;

/** The prompt an encoder model gets: the benchmark's (1000 words, "longer is better") or a word budget (v5 rule). */
export function encoderPromptFor(vocabulary, target, budgetWords) {
  const game = getGame(vocabulary);
  return budgetWords ? encoderPromptForBudget(game, target, budgetWords, LATEST_LENGTH_PROTOCOL) : encoderPrompt(game, target);
}

/** What a decoder may know about the target: its kind and, for a list, how many items. Never the secret. */
export function decoderView(target) {
  const v = { kind: target.kind };
  if (target.kind === "list") v.items = new Array((target.items || []).length).fill("?");
  return v;
}

export function decoderPromptFor(vocabulary, target, clue) {
  return decoderPrompt(getGame(vocabulary), decoderView(target), clue);
}

/** The text of the anchor-writing call for a target that has no prewritten examples (see README). */
export function anchorPrompt(target) {
  const shape = target.kind === "list" ? `a list of ${target.items.length} things in a fixed order` :
    target.kind === "statement" ? "a statement that may be false or odd" : target.kind === "string" ? "a string of characters" : "a word or a name";
  return [
    "You are writing the scoring examples for one secret in a guessing game, before anyone has guessed.",
    "",
    `The secret is ${shape}. A player will try to name it from a description; a judge will later score each guess from 0 to 3 by comparing it with your examples.`,
    "",
    "THE SCALE",
    "",
    "3    basically a perfect match",
    "2    a moderately good match",
    "1    related; on a good track",
    "0    completely unrelated",
    "",
    "Half points (2.5, 1.5, 0.5) are allowed for guesses between two levels.",
    "",
    "WHAT TO WRITE",
    "",
    "Example guesses for the scores 3, 2, 1 and 0, and for 2.5, 1.5 or 0.5 where a telling case exists. Follow this pattern:",
    "3    the secret itself, another form of it, or words that mean exactly the same (every example here will be accepted automatically, so put nothing merely close here)",
    "2.5  the secret described and not named, or right but for one small slip",
    "2    a near neighbour; for a statement, one part wrong",
    "1.5  for a false statement, the true fact in its place",
    "1    the right area only: the topic, the person, the kind of thing",
    "0    something with nothing in common",
    target.kind === "list" ? "For a list, a score is about 3 times the share of positions that are right; a near neighbour counts half; right items in the wrong order lose half a point." : "",
    "",
    "Reply with one JSON object and nothing else, mapping each score to a list of example guesses:",
    "",
    '{"3": ["..."], "2.5": ["..."], "2": ["..."], "1.5": ["..."], "1": ["..."], "0.5": ["..."], "0": ["..."]}',
    "",
    `SECRET: ${target.secret}`,
  ].filter((line, i, all) => !(line === "" && all[i - 1] === "")).join("\n");
}

/** Validate anchors written by a model; the secret itself is always a 3. */
export function acceptAnchors(obj, target) {
  const anchors = {};
  for (const s of SCORES) {
    const v = obj && obj[s];
    if (Array.isArray(v)) {
      const items = v.filter((x) => typeof x === "string" && x.trim()).map((x) => x.trim()).slice(0, 8);
      if (items.length) anchors[s] = items;
    }
  }
  if (!anchors["0"] || !anchors["1"] || !anchors["2"]) return [null, "the anchors need examples for 2, 1 and 0"];
  anchors["3"] = [target.secret, ...(anchors["3"] || []).filter((x) => x !== target.secret)];
  return [anchors, null];
}

/**
 * A player: {provider, model, effort, maxTokens?} plus context {key, budget, prices}. The session supplies
 * the key getter and budget, and receives a record of every call for the call log.
 */
export class GameSession {
  constructor({ getKey, budget, onCall = () => {}, fetchImpl, timeouts = {} }) {
    this.getKey = getKey;
    this.budget = budget;
    this.onCall = onCall;
    this.fetchImpl = fetchImpl;
    this.timeouts = { player: 15 * 60 * 1000, judge: 4 * 60 * 1000, ...timeouts };
    this.calls = [];
  }

  prices(player) {
    const m = findModel(player.provider, player.model);
    return m ? { usd_per_m_in: m.usd_per_m_in, usd_per_m_out: m.usd_per_m_out } : null;
  }

  worstCase(player, prompt, maxTokens) {
    const p = this.prices(player);
    return p ? worstCaseUsd(p, prompt.length, maxTokens) : null;
  }

  /** One call with the harness's single retry for an unreadable reply. Returns a stage record. */
  async ask(stage, player, prompt, required, read, { maxTokens, signal, label } = {}) {
    const key = this.getKey(player.provider);
    if (!key) throw new Error(`no ${PROVIDERS[player.provider].label} key: paste one first`);
    const mt = maxTokens || player.maxTokens || (stage === "judge" || stage === "anchors" ? JUDGE_MAX_TOKENS : maxTokensFor(player.effort));
    const record = { stage, label: label || stage, player: { ...player }, prompt, maxTokens: mt, attempts: [], status: "pending",
      value: null, problem: null, costUsd: 0, costEstimated: false };
    this.calls.push(record);
    this.onCall(record);
    const prices = this.prices(player);
    for (let n = 1; n <= 2; n++) {
      const worst = prices ? worstCaseUsd(prices, prompt.length, mt) : null;
      let reservation = null;
      if (this.budget) {
        if (worst == null) {
          record.status = "error";
          record.problem = "no listed price for this model, so the spending cap cannot be enforced; choose a listed model";
          this.onCall(record);
          return record;
        }
        try { reservation = this.budget.reserve(worst, `${record.label} (${player.model})`); } catch (e) {
          if (e instanceof BudgetError) { record.status = "blocked"; record.problem = e.message; this.onCall(record); return record; }
          throw e;
        }
      }
      record.status = "running";
      record.startedAt = Date.now();
      this.onCall(record);
      const { request, result, rawBody, elapsedMs } = await callModel({ provider: player.provider, key, model: player.model,
        prompt, effort: player.effort, maxTokens: mt, json: true, signal, fetchImpl: this.fetchImpl,
        timeoutMs: stage === "judge" || stage === "anchors" ? this.timeouts.judge : this.timeouts.player });
      const cost = costOf(result, prices);
      // No reply at all: a network or browser error costs nothing; a timeout may have cost anything up to the worst case.
      if (this.budget) this.budget.settle(reservation, result.error && !result.status ? (result.error.kind === "timeout" ? null : 0) : cost.usd);
      record.costUsd += cost.usd || 0;
      record.costEstimated = record.costEstimated || cost.estimated;
      record.attempts.push({ n, request, rawBody, result, elapsedMs, costUsd: cost.usd });
      if (result.error) {
        record.status = result.error.kind === "cancelled" ? "cancelled" : "error";
        record.problem = result.error.message;
        record.error = result.error;
        this.onCall(record);
        return record;
      }
      if (result.finish === "content_filter" || result.refusal) {
        record.status = "refused";
        record.problem = result.refusal || `blocked (${result.nativeFinish || result.finish})`;
        this.onCall(record);
        return record;
      }
      const [obj, problem] = parseReply(result.text, required);
      const [value, readProblem] = obj ? read(obj) : [null, problem];
      if (!readProblem) {
        record.status = "ok";
        record.value = value;
        this.onCall(record);
        return record;
      }
      record.problem = readProblem;
      if (result.finish === "length") { record.status = "length"; this.onCall(record); return record; }
      if (!endedNormally(result) || n === 2) { record.status = "unreadable"; this.onCall(record); return record; }
      // ended normally but unreadable: one more try, as the harness does
    }
    return record;
  }

  async encode(player, { vocabulary, target, budgetWords, signal }) {
    const prompt = encoderPromptFor(vocabulary, target, budgetWords);
    const game = getGame(vocabulary);
    return this.ask("encode", player, prompt, ENCODER_KEYS, (obj) => {
      const clean = cleanForGame(obj.explanation, game);
      return [{ explanation: obj.explanation, clean }, null];
    }, { signal, label: "encoder" });
  }

  async decode(player, { vocabulary, target, clue, signal, label }) {
    const prompt = decoderPromptFor(vocabulary, target, clue);
    return this.ask("decode", player, prompt, DECODER_KEYS, (obj) => {
      if (!obj.guess.trim()) return [null, "the guess is empty"];
      const [reasoning, cut] = cutWords(obj.reasoning, REASONING_MAX_WORDS);
      return [{ guess: obj.guess, reasoning, reasoningWordsCut: cut }, null];
    }, { signal, label: label || "decoder" });
  }

  /** Score a guess: exact matcher, else the judge model with the real evaluator prompt. */
  async judge(judgePlayer, { target, guess, signal, label }) {
    const [score, method] = shortcut(target, guess);
    if (score != null) return { stage: "judge", status: "ok", value: { score, method, why: "Exact or alias match: scored by the program, as in the benchmark.", raw: null }, attempts: [] };
    if (!judgePlayer) return { stage: "judge", status: "skipped", value: { score: null, method: "needs-judge" }, attempts: [] };
    const prompt = evaluatorPrompt(target, guess);
    return this.ask("judge", judgePlayer, prompt, EVALUATOR_KEYS,
      (obj) => [{ score: toScale(obj.score), raw: obj.score, method: "evaluator", why: obj.why }, null],
      { signal, label: label || "judge" });
  }

  async writeAnchors(judgePlayer, target, { signal } = {}) {
    const prompt = anchorPrompt(target);
    return this.ask("anchors", judgePlayer, prompt, {}, (obj) => acceptAnchors(obj, target), { signal, label: "anchor writer" });
  }
}
