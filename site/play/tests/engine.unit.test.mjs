// Unit tests for the provider wire formats, budget, key store, challenge links and the game engine,
// using a fake fetch (no network). Also parses every browser module as an ES module.
import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { PLAY, playData, benchmark } from "./helpers.mjs";
import { buildRequest, authHeaders, parseResponse, endedNormally, costOf } from "../js/providers/wire.js";
import { Budget, BudgetError, worstCaseUsd } from "../js/providers/budget.js";
import { setKey, getKey, forgetKey, isRemembered, maskKey } from "../js/providers/keystore.js";
import { setCatalog } from "../js/providers/catalog.js";
import { scrub } from "../js/providers/client.js";
import { GameSession, decoderView, acceptAnchors } from "../js/game/engine.js";
import { unwrap } from "../js/harness/b64.js";

setCatalog(playData("models.json"));
const Q = benchmark();

test("every browser module parses as an ES module", () => {
  const files = [];
  for (const dir of ["js", "js/harness", "js/providers", "js/game"]) {
    for (const f of readdirSync(join(PLAY, dir))) if (f.endsWith(".js")) files.push(join(PLAY, dir, f));
  }
  /* the page itself (site/assets/js) is built on this engine: its modules must parse too */
  for (const f of readdirSync(join(PLAY, "..", "assets", "js"))) if (f.endsWith(".js")) files.push(join(PLAY, "..", "assets", "js", f));
  if (typeof vm.SourceTextModule !== "function") return; // needs --experimental-vm-modules; the e2e test loads them anyway
  for (const f of files) assert.doesNotThrow(() => new vm.SourceTextModule(readFileSync(f, "utf8")), f);
});

test("wire: request bodies per provider, key only in the auth header", () => {
  const args = { model: "m", prompt: "P", effort: "low", maxTokens: 8000 };
  const or = buildRequest("openrouter", args);
  assert.deepEqual(or.body, { model: "m", messages: [{ role: "user", content: "P" }], max_tokens: 8000, reasoning: { effort: "low" }, response_format: { type: "json_object" } });
  assert.equal(or.url, "https://openrouter.ai/api/v1/chat/completions");
  const an = buildRequest("anthropic", args);
  assert.equal(an.headers["anthropic-dangerous-direct-browser-access"], "true");
  assert.deepEqual(an.body.output_config, { effort: "low" });
  assert.equal(buildRequest("openai", args).body.text.format.type, "json_object");
  assert.equal(buildRequest("google", args).body.generationConfig.thinkingConfig.thinkingLevel, "low");
  assert.match(buildRequest("google", args).url, /\/v1beta\/models\/m:generateContent$/);
  for (const p of ["openrouter", "anthropic", "openai", "google"]) {
    const r = buildRequest(p, args);
    assert.ok(!JSON.stringify(r).includes("KEY123"));
    assert.ok(JSON.stringify(authHeaders(p, "KEY123")).includes("KEY123"));
  }
});

test("wire: replies, refusals, truncation and errors are normalised", () => {
  const ok = parseResponse("openrouter", 200, {}, JSON.stringify({ choices: [{ message: { content: "{\"guess\":\"x\"}" }, finish_reason: "stop" }], usage: { prompt_tokens: 10, completion_tokens: 5, cost: 0.001 } }));
  assert.equal(ok.text, "{\"guess\":\"x\"}"); assert.equal(ok.finish, "stop"); assert.equal(costOf(ok, null).usd, 0.001);
  assert.equal(parseResponse("anthropic", 200, {}, JSON.stringify({ content: [{ type: "text", text: "hi" }], stop_reason: "refusal", usage: {} })).finish, "content_filter");
  assert.equal(parseResponse("openai", 200, {}, JSON.stringify({ status: "incomplete", incomplete_details: { reason: "max_output_tokens" }, output: [] })).finish, "length");
  assert.equal(parseResponse("google", 200, {}, JSON.stringify({ promptFeedback: { blockReason: "SAFETY" } })).finish, "content_filter");
  assert.equal(parseResponse("openrouter", 401, {}, '{"error":{"message":"No cookie auth credentials found","code":401}}').error.kind, "auth");
  assert.equal(parseResponse("anthropic", 429, { "retry-after": "7" }, '{"type":"error","error":{"type":"rate_limit_error","message":"x"}}').error.retryAfterS, 7);
  assert.equal(parseResponse("openai", 429, {}, '{"error":{"type":"insufficient_quota","code":"insufficient_quota","message":"q"}}').error.kind, "credits");
  assert.equal(parseResponse("google", 400, {}, '{"error":{"code":400,"message":"API key not valid. Please pass a valid API key.","status":"INVALID_ARGUMENT"}}').error.kind, "auth");
  assert.equal(parseResponse("openrouter", 200, {}, "<html>proxy</html>").error.kind, "malformed");
  assert.equal(parseResponse("openrouter", 200, {}, JSON.stringify({ error: { code: 502, message: "Provider disconnected" }, choices: [{ finish_reason: "error", message: { content: "" } }] })).error.kind, "overloaded");
  assert.equal(endedNormally({ finish: "stop" }), true);
  assert.equal(endedNormally({ finish: "length", text: "x" }), false);
});

test("budget: worst-case reservation blocks a call that could pass the cap", () => {
  const b = new Budget(0.01);
  const prices = { usd_per_m_in: 8, usd_per_m_out: 40 };
  assert.ok(worstCaseUsd(prices, 4000, 8000) > 0.3);
  assert.throws(() => b.reserve(worstCaseUsd(prices, 4000, 8000)), BudgetError);
  const id = b.reserve(0.005); b.settle(id, 0.002);
  assert.equal(b.spent, 0.002);
});

test("keystore: memory by default, localStorage only on opt-in, forget clears both", () => {
  const store = new Map(); const ls = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v), removeItem: (k) => store.delete(k) };
  setKey("openrouter", "sk-or-abcdef123456", { remember: false }, ls);
  assert.equal(getKey("openrouter", ls), "sk-or-abcdef123456"); assert.equal(store.size, 0);
  setKey("openrouter", "sk-or-abcdef123456", { remember: true }, ls); assert.equal(isRemembered("openrouter", ls), true);
  forgetKey("openrouter", ls); assert.equal(getKey("openrouter", ls), null); assert.equal(store.size, 0);
  assert.ok(!maskKey("sk-or-abcdef123456").includes("abcdef123"));
  assert.equal(scrub("bad key sk-or-abcdef123456 here", "sk-or-abcdef123456"), "bad key [your key] here");
});

// A fake OpenRouter that answers by stage.
function fakeFetch(script) {
  const calls = [];
  const f = async (url, init) => {
    const body = JSON.parse(init.body);
    const prompt = body.messages[0].content;
    const stage = prompt.startsWith("You are scoring") ? "judge" : prompt.includes("Another player was given") ? "decode" : prompt.startsWith("You are writing the scoring") ? "anchors" : "encode";
    calls.push({ url, stage, headers: init.headers, body });
    const content = script(stage, calls.filter((c) => c.stage === stage).length, prompt);
    return new Response(JSON.stringify({ id: "g", choices: [{ message: { content }, finish_reason: "stop" }], usage: { prompt_tokens: 100, completion_tokens: 50, cost: 0.0001 } }), { status: 200 });
  };
  f.calls = calls;
  return f;
}

const player = (model = "anthropic/claude-fable-5.2") => ({ provider: "openrouter", model, effort: "low" });

test("engine: encode -> decode -> judge with the harness rules (and the decoder never sees the secret)", async () => {
  const target = Q.get("A6");
  const fetchImpl = fakeFetch((stage, n) => stage === "encode" ? '{"explanation": "Many person see thing go up; no see thing go no. Bias!"}' :
    stage === "decode" ? '{"guess": "selection bias", "reasoning": "I read \\"see thing go up\\"."}' : '{"score": 1.8, "why": "close"}');
  const s = new GameSession({ getKey: () => "sk-test", budget: new Budget(5), fetchImpl });
  const e = await s.encode(player(), { vocabulary: "person-do-thing", target, budgetWords: 25 });
  assert.equal(e.status, "ok");
  assert.equal(e.value.clean.text, "many person see thing go up; no see thing go no. ___!");
  const d = await s.decode(player("google/gemini-4-carbon"), { vocabulary: "person-do-thing", target, clue: e.value.clean.text });
  assert.equal(d.value.guess, "selection bias");
  assert.ok(!fetchImpl.calls.find((c) => c.stage === "decode").body.messages[0].content.includes(target.secret));
  const j = await s.judge(player("anthropic/claude-opus-5.5"), { target, guess: d.value.guess });
  assert.equal(j.value.score, 2); // 1.8 rounds to the nearest half
  const exact = await s.judge(player("anthropic/claude-opus-5.5"), { target, guess: "Survivor bias" });
  assert.deepEqual([exact.value.score, exact.value.method], [3, "exact"]);
  assert.equal(fetchImpl.calls.filter((c) => c.stage === "judge").length, 1); // the exact match made no call
  assert.ok(fetchImpl.calls.every((c) => c.headers.Authorization === "Bearer sk-test" && !c.url.includes("sk-test")));
});

test("engine: an unreadable reply that ended normally is asked for once more; a cap blocks", async () => {
  const fetchImpl = fakeFetch((stage, n) => n === 1 ? "Sure! Here it is in prose." : '{"explanation": "thing"}');
  const s = new GameSession({ getKey: () => "k", budget: new Budget(5), fetchImpl });
  const e = await s.encode(player(), { vocabulary: "thing-do-thing", target: Q.get("B1") });
  assert.equal(e.status, "ok"); assert.equal(e.attempts.length, 2);
  const blocked = await new GameSession({ getKey: () => "k", budget: new Budget(0.00001), fetchImpl }).encode(player(), { vocabulary: "thing-do-thing", target: Q.get("B1") });
  assert.equal(blocked.status, "blocked");
});

test("engine: anchors for a typed secret are validated and keep the secret as a 3", () => {
  const [a, err] = acceptAnchors({ "2": ["near"], "1": ["area"], "0": ["bicycle"], "3": ["same thing"] }, { secret: "lamp" });
  assert.equal(err, null); assert.deepEqual(a["3"], ["lamp", "same thing"]);
  assert.equal(acceptAnchors({ "3": ["x"] }, { secret: "x" })[1], "the anchors need examples for 2, 1 and 0");
  assert.deepEqual(decoderView({ kind: "list", secret: "a, b", items: ["a", "b"] }), { kind: "list", items: ["?", "?"] });
});

test("data: pool, challenge sets and benchmark unwrap and match their shapes", () => {
  const pool = unwrap(playData("pool.json"));
  assert.ok(pool.targets.length >= 200);
  const std = playData("challenge-standard.json"), quick = playData("challenge-quick.json");
  const all = quick.items.concat(std.items), secret = (i) => JSON.parse(Buffer.from(i.answer, "base64").toString("utf8")).question_id;
  assert.equal(quick.items.length, 8); assert.ok(std.items.length >= 8);
  /* one message per secret, none of them a string, none a secret that the page prints as an example in its first plot */
  assert.equal(new Set(all.map((i) => i.clue_id)).size, all.length);
  assert.equal(new Set(all.map(secret)).size, all.length);
  assert.ok(all.every((i) => i.readings.length >= 1 && i.words <= 100 && i.kind !== "string"));
  const printed = new Set(JSON.parse(readFileSync(new URL("../../data/charts.json", import.meta.url), "utf8")).families.rows.map((r) => r.example_id));
  assert.ok(all.every((i) => !printed.has(secret(i))));
  assert.equal(Q.size, 46);
});
