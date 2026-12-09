// Golden tests for reply parsing (pst.parse.parse_reply), the exact matcher (pst.score.shortcut,
// _normalise) and grade rounding (pst.run.to_scale), on recorded data.
import test from "node:test";
import assert from "node:assert/strict";
import { fixture, benchmark } from "./helpers.mjs";
import { parseReply, ENCODER_KEYS, DECODER_KEYS, EVALUATOR_KEYS } from "../js/harness/parse.js";
import { shortcut, normalise, toScale } from "../js/harness/score.js";

const KEYS = { encoder: ENCODER_KEYS, decoder: DECODER_KEYS, evaluator: EVALUATOR_KEYS };
const pf = fixture("parse_golden.json");
const sf = fixture("score_golden.json");
const Q = benchmark();

test("parse_reply: JS equals Python on recorded raw replies (objects and failure reasons)", () => {
  const bad = [];
  for (const c of pf.cases) {
    const [obj, problem] = parseReply(c.raw, KEYS[c.stage]);
    const got = obj ? Object.fromEntries(Object.keys(KEYS[c.stage]).map((k) => [k, obj[k]])) : null;
    if (JSON.stringify(got) !== JSON.stringify(c.expect) || problem !== c.problem) {
      bad.push({ source: c.source, got, problem, want: c.expect, wantProblem: c.problem });
    }
  }
  assert.equal(bad.length, 0, JSON.stringify(bad.slice(0, 3), null, 1));
  assert.ok(pf.cases.some((c) => c.problem), "fixture has no unreadable replies");
});

test("shortcut: JS equals Python on recorded exact and judged guesses", () => {
  const bad = [];
  for (const c of sf.shortcut) {
    const got = shortcut(Q.get(c.question_id), c.guess);
    if (JSON.stringify(got) !== JSON.stringify(c.python)) bad.push({ c, got });
  }
  assert.deepEqual(bad, []);
  assert.ok(sf.shortcut.filter((c) => c.recorded_method === "exact").every((c) => c.python[1] === "exact"));
});

test("normalise: JS equals Python on tricky strings", () => {
  for (const c of sf.normalise) assert.equal(normalise(c.input), c.python, JSON.stringify(c.input));
});

test("to_scale: recorded raw judge scores round to the recorded grades", () => {
  for (const c of sf.to_scale) {
    assert.equal(toScale(c.score_raw), c.python);
    assert.equal(toScale(c.score_raw), c.recorded_score);
  }
  assert.equal(toScale(2.25), 2.5); // a tie goes up
  assert.equal(toScale(-1), 0);
  assert.equal(toScale(7), 3);
  assert.equal(toScale(1.74), 1.5);
});
