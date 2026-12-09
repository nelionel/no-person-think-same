// Golden test (b): rebuild recorded encoder, decoder and judge prompts from their inputs and require
// the sha256 of the recorded prompt file (runs keep prompts/<sha256>.txt; studies keep prompts/ and
// evaluator-prompts/). Inputs and hashes come from tools/make_fixtures.py.
import test from "node:test";
import assert from "node:assert/strict";
import { fixture, benchmark, sha256 } from "./helpers.mjs";
import { encoderPrompt, encoderPromptForBudget, decoderPrompt, evaluatorPrompt } from "../js/harness/prompts.js";
import { getGame } from "../js/harness/games.js";

const fx = fixture("prompt_golden.json");
const Q = benchmark();

function rebuild(c) {
  const i = c.inputs;
  if (c.stage === "encoder") {
    const g = getGame(i.vocabulary), q = Q.get(i.question_id);
    return i.word_cap ? encoderPromptForBudget(g, q, i.word_cap, i.length_protocol) : encoderPrompt(g, q);
  }
  if (c.stage === "decoder") return decoderPrompt(getGame(i.vocabulary), Q.get(i.question_id), i.clue);
  return evaluatorPrompt(i.question || Q.get(i.question_id), i.guess);
}

test("fixture has at least 60 decoder, 30 encoder and 30 judge prompts", () => {
  const n = (s) => fx.cases.filter((c) => c.stage === s).length;
  assert.ok(n("decoder") >= 60, `decoder ${n("decoder")}`);
  assert.ok(n("encoder") >= 30, `encoder ${n("encoder")}`);
  assert.ok(n("evaluator") >= 30, `evaluator ${n("evaluator")}`);
});

for (const stage of ["encoder", "decoder", "evaluator"]) {
  test(`every recorded ${stage} prompt is rebuilt byte for byte (sha256)`, () => {
    const bad = [];
    for (const c of fx.cases.filter((x) => x.stage === stage)) {
      if (sha256(rebuild(c)) !== c.sha256) bad.push(c.prompt_file);
    }
    assert.deepEqual(bad, []);
  });
}

test("negative control: prompts from the older prompt sets are NOT rebuilt (the check can fail)", () => {
  assert.ok(fx.not_reproducible.length > 0);
  for (const c of fx.not_reproducible) {
    if (c.stage !== "encoder" || !c.inputs.question_id) continue;
    assert.notEqual(sha256(rebuild(c)), c.sha256, `${c.prompt_file} unexpectedly matches (${c.reason})`);
  }
});

test("a one-character change to an input changes the hash", () => {
  const c = fx.cases.find((x) => x.stage === "decoder");
  const changed = { ...c, inputs: { ...c.inputs, clue: c.inputs.clue + " " } };
  assert.notEqual(sha256(rebuild(changed)), c.sha256);
});
