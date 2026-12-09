// Golden test (a): the JS cleaner must reproduce pst.clean.clean_for_game exactly on recorded
// encoder explanations from all five vocabularies (fixtures made by tools/make_fixtures.py).
import test from "node:test";
import assert from "node:assert/strict";
import { fixture } from "./helpers.mjs";
import { cleanForGame, clean } from "../js/harness/clean.js";
import { getGame, OFFERED } from "../js/harness/games.js";

const fx = fixture("clean_golden.json");

test("fixture covers all five vocabularies with at least 300 recorded replies", () => {
  const recorded = fx.cases.filter((c) => c.source !== "synthetic");
  assert.ok(recorded.length >= 300, `only ${recorded.length} recorded cases`);
  for (const v of OFFERED) assert.ok(recorded.some((c) => c.vocabulary === v), `no case for ${v}`);
  assert.equal(fx.meta.python_differs_from_recorded, 0);
});

test("JS cleaner reproduces Python on every golden case (text and all four counts)", () => {
  const failures = [];
  for (const c of fx.cases) {
    const got = cleanForGame(c.explanation, getGame(c.vocabulary));
    try {
      assert.deepEqual(got, c.python);
    } catch {
      failures.push({ source: c.source, vocabulary: c.vocabulary, got, want: c.python });
    }
  }
  assert.equal(failures.length, 0, JSON.stringify(failures.slice(0, 3), null, 1));
});

test("the golden check can fail: a deliberately broken cleaner is caught", () => {
  // Broken variant: keeps the word "things" (a plural) instead of striking it.
  const broken = (text, game) => {
    const out = cleanForGame(text, game);
    return { ...out, text: out.text.replace(/___/g, "things") };
  };
  const caught = fx.cases.filter((c) => c.python.struck > 0)
    .filter((c) => JSON.stringify(broken(c.explanation, getGame(c.vocabulary))) !== JSON.stringify(c.python)).length;
  assert.ok(caught > 0, "a broken cleaner passed the golden cases");
});

test("format_v0.md section 2 examples", () => {
  const words = getGame("person-do-thing");
  const rows = [
    ["Big hot place. No person.", "big hot place. no person.", 0],
    ["big hot places", "big hot ___", 1],
    ["person have 2 thing", "person have ___ thing", 1],
    ["persona grande", "___ ___", 2],
    ["thing ... ..- -. thing", "thing thing", 0],
    ["The Eiffel Tower is in Rome", "___ ___ ___ ___ in ___", 5],
  ];
  for (const [input, text, struck] of rows) {
    const out = cleanForGame(input, words);
    assert.equal(out.text, text);
    assert.equal(out.struck, struck);
  }
  assert.equal(cleanForGame("thing ... ..- -. thing", words).dropped, 3);
  assert.throws(() => clean("abc", "thing"));
});
