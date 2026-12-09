#!/usr/bin/env node
// Mock provider server for the play page: serves the site's static files AND fake versions of the four
// provider APIs on the same origin, so the page (opened at http://127.0.0.1:<port>/play/?mock) can be
// driven end to end with no real key and no spending.
//
//   node site/play/tests/mock/server.mjs [--port 8851] [--root <site dir>]
//
// Endpoints (each in its provider's wire format, as documented 2026-11-30; see js/providers/wire.js):
//   POST /mock/openrouter/api/v1/chat/completions     GET /mock/openrouter/api/v1/models
//   POST /mock/anthropic/v1/messages                  POST /mock/openai/v1/responses
//   POST /mock/google/v1beta/models/<model>:generateContent
//   GET  /mock/_log   every request seen (header names, whether a key was present and where; never the key)
//   POST /mock/_reset clear the log
//
// Scenarios. By key: "bad-key" -> 401, "no-credit" -> out of credit, "rate-limited" -> 429 with Retry-After.
// By model id containing: "refuse" -> refusal, "truncate" -> truncated JSON, "slow" -> 2.5 s delay,
// "malformed" -> non-JSON body, "unreadable-once" -> prose first, JSON on the retry, "length" -> cut by max_tokens,
// "error200" (OpenRouter) -> error inside an HTTP 200, "overload" -> 529/503.
import http from "node:http";
import { readFile, stat } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";

const args = process.argv.slice(2);
const flag = (n, d) => { const i = args.indexOf("--" + n); return i < 0 ? d : args[i + 1]; };
const PORT = Number(flag("port", 8851));
if (!(PORT >= 8850 && PORT <= 8899)) { console.error("use a port in 8850-8899"); process.exit(2); }
const ROOT = path.resolve(flag("root", path.join(path.dirname(fileURLToPath(import.meta.url)), "../../..")));
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png",
  ".jpg": "image/jpeg", ".ico": "image/x-icon", ".txt": "text/plain; charset=utf-8", ".md": "text/plain; charset=utf-8" };

const log = [];
const seenOnce = new Set(); // for "unreadable-once"
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function send(res, status, body, headers = {}) {
  const text = typeof body === "string" ? body : JSON.stringify(body);
  res.writeHead(status, { "content-type": typeof body === "string" ? "text/plain" : "application/json", "cache-control": "no-store", ...headers });
  res.end(text);
}

// ---------------------------------------------------------------- what a fake model says
function hash(s) { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.codePointAt(0), 16777619) >>> 0; return h; }

function stageOf(prompt) {
  if (prompt.startsWith("You are writing the scoring examples")) return "anchors";
  if (prompt.startsWith("You are scoring one guess")) return "judge";
  if (prompt.includes("Another player was given a SECRET")) return "decode";
  if (prompt.includes("You are given a SECRET")) return "encode";
  return "other";
}

function wordList(prompt) {
  const m = prompt.match(/spelled exactly like this:\n\n([\s\S]*?)\n\n/) || prompt.match(/only these \d+ words:\n\n([\s\S]*?)\n\n/);
  if (!m) return ["thing"];
  return m[1].split(/[,\n]/).map((w) => w.trim()).filter(Boolean);
}

function fakeReply(prompt, model) {
  const stage = stageOf(prompt);
  const words = wordList(prompt);
  if (stage === "encode") {
    const secret = (prompt.match(/\nSECRET \([^)]*\): (.*)$/) || [])[1] || "";
    const budget = Number((prompt.match(/Aim for exactly (\d+) game words/) || prompt.match(/uses exactly (\d+) word/) || [])[1]) || 12;
    const h = hash(secret + model);
    const out = [];
    for (let i = 0; i < Math.max(1, budget - 1); i++) out.push(words[(h + i * 7) % words.length]);
    out.push("secretly"); // one off-list word, so the page shows a strike
    const text = out.join(" ");
    return JSON.stringify({ explanation: text[0].toUpperCase() + text.slice(1) + "." });
  }
  if (stage === "decode") {
    const clue = (prompt.match(/\nEXPLANATION: (.*)$/) || [])[1] || "";
    const quote = clue.split(" ").slice(0, 3).join(" ");
    const kind = (prompt.match(/The secret is (a [^.\n]*)/) || [])[1] || "";
    const guess = kind.startsWith("a list") ? "salt, pepper" : kind.startsWith("a statement") ? "The mock statement is true." : "lighthouse";
    return JSON.stringify({ guess, reasoning: `Mock reader (${model}). I read "${quote}" as pointing to ${guess}.` });
  }
  if (stage === "judge") {
    const secret = (prompt.match(/\nSECRET: (.*)\n/) || [])[1] || "";
    const guess = (prompt.match(/\nGUESS: (.*)\n/) || [])[1] || "";
    const overlap = secret.toLowerCase().split(/\W+/).filter((w) => w.length > 3 && guess.toLowerCase().includes(w)).length;
    return JSON.stringify({ score: overlap ? 2 : 0.5, why: overlap ? "Mock judge: shares a key word with the secret." : "Mock judge: barely related." });
  }
  if (stage === "anchors") {
    const secret = (prompt.match(/\nSECRET: (.*)$/) || [])[1] || "x";
    return JSON.stringify({ "3": [secret], "2": [`something close to ${secret}`], "1": ["the same general area"], "0": ["a bicycle"] });
  }
  return JSON.stringify({ note: "mock: unknown prompt" });
}

function scenarioOf(model) {
  for (const s of ["refuse", "truncate", "slow", "malformed", "unreadable-once", "length", "error200", "overload"]) if (model.includes(s)) return s;
  return "normal";
}

function replyText(prompt, model, scenario, onceKey) {
  const good = fakeReply(prompt, model);
  if (scenario === "truncate") return good.slice(0, Math.max(5, Math.floor(good.length / 2)));
  if (scenario === "unreadable-once") {
    if (!seenOnce.has(onceKey)) { seenOnce.add(onceKey); return "Sure! Here is my answer, in words rather than JSON."; }
    return good;
  }
  return good;
}

// ---------------------------------------------------------------- provider wire formats
const usage = (prompt, text) => ({ p: Math.ceil(prompt.length / 4), c: Math.ceil(text.length / 4) + 120, r: 120 });

function keyFrom(provider, req) {
  if (provider === "anthropic") return req.headers["x-api-key"] || null;
  if (provider === "google") return req.headers["x-goog-api-key"] || null;
  const a = req.headers["authorization"] || "";
  return a.startsWith("Bearer ") ? a.slice(7) : null;
}

function authError(provider, kind) {
  // [status, body, headers]
  if (provider === "openrouter") {
    if (kind === "missing") return [401, { error: { message: "No cookie auth credentials found", code: 401 } }];
    if (kind === "bad") return [401, { error: { message: "User not found.", code: 401 } }];
    if (kind === "credit") return [402, { error: { message: "Insufficient credits", code: 402 } }];
    return [429, { error: { message: "Rate limit exceeded", code: 429, metadata: { error_type: "rate_limit_exceeded" } } }, { "retry-after": "7" }];
  }
  if (provider === "anthropic") {
    if (kind === "missing") return [401, { type: "error", error: { type: "authentication_error", message: "x-api-key header is required" }, request_id: "req_mock" }];
    if (kind === "bad") return [401, { type: "error", error: { type: "authentication_error", message: "invalid x-api-key" }, request_id: "req_mock" }];
    if (kind === "credit") return [402, { type: "error", error: { type: "billing_error", message: "Your credit balance is too low" }, request_id: "req_mock" }];
    return [429, { type: "error", error: { type: "rate_limit_error", message: "Number of request tokens has exceeded your rate limit" }, request_id: "req_mock" }, { "retry-after": "7" }];
  }
  if (provider === "openai") {
    if (kind === "missing") return [401, { error: { code: null, message: "Missing bearer or basic authentication in header", param: null, type: "invalid_request_error" } }];
    if (kind === "bad") return [401, { error: { code: "invalid_api_key", message: "Incorrect API key provided", param: null, type: "invalid_request_error" } }];
    if (kind === "credit") return [429, { error: { code: "insufficient_quota", message: "You exceeded your current quota", param: null, type: "insufficient_quota" } }];
    return [429, { error: { code: "rate_limit_exceeded", message: "Rate limit reached for requests", param: null, type: "requests" } }, { "retry-after": "7" }];
  }
  if (kind === "missing") return [403, { error: { code: 403, message: "Permission denied on the service.", status: "PERMISSION_DENIED" } }];
  if (kind === "bad") return [400, { error: { code: 400, message: "API key not valid. Please pass a valid API key.", status: "INVALID_ARGUMENT",
    details: [{ "@type": "type.googleapis.com/google.rpc.ErrorInfo", reason: "API_KEY_INVALID" }] } }];
  if (kind === "credit") return [402, { error: { code: 402, message: "Your prepay credits are depleted.", status: "RESOURCE_EXHAUSTED" } }];
  return [429, { error: { code: 429, message: "Resource has been exhausted (e.g. check quota).", status: "RESOURCE_EXHAUSTED" } }];
}

function wire(provider, { model, prompt, text, scenario, maxTokens }) {
  const u = usage(prompt, text || "");
  const refused = scenario === "refuse", cut = scenario === "length";
  if (provider === "openrouter") {
    if (scenario === "error200") return [200, { id: "gen-mock-err", choices: [{ index: 0, message: { role: "assistant", content: "" }, finish_reason: "error" }],
      error: { code: 502, message: "Provider disconnected unexpectedly" } }];
    if (scenario === "overload") return [503, { error: { code: 503, message: "No available model provider", metadata: { error_type: "provider_overloaded" } } }];
    return [200, { id: `gen-mock-${hash(prompt + model)}`, model, object: "chat.completion",
      choices: [{ index: 0, message: { role: "assistant", content: refused ? "" : cut ? "" : text, refusal: refused ? "I can't help with that." : null,
        reasoning: "(mock reasoning is never shown)" }, finish_reason: refused ? "content_filter" : cut ? "length" : "stop",
        native_finish_reason: refused ? "refusal" : cut ? "max_tokens" : "end_turn" }],
      usage: { prompt_tokens: u.p, completion_tokens: cut ? maxTokens : u.c, total_tokens: u.p + u.c,
        completion_tokens_details: { reasoning_tokens: cut ? maxTokens : u.r }, cost: Number(((u.p * 2 + u.c * 10) / 1e6).toFixed(6)) } }];
  }
  if (provider === "anthropic") {
    if (scenario === "overload") return [529, { type: "error", error: { type: "overloaded_error", message: "Overloaded" }, request_id: "req_mock" }];
    return [200, { id: `msg_mock_${hash(prompt + model)}`, type: "message", role: "assistant", model,
      content: refused || cut ? [{ type: "thinking", thinking: "", signature: "sig" }] : [{ type: "thinking", thinking: "", signature: "sig" }, { type: "text", text }],
      stop_reason: refused ? "refusal" : cut ? "max_tokens" : "end_turn", stop_sequence: null,
      stop_details: refused ? { type: "refusal", category: "general_harms", explanation: "The mock declined." } : null,
      usage: { input_tokens: u.p, output_tokens: cut ? maxTokens : u.c, output_tokens_details: { thinking_tokens: u.r } } }];
  }
  if (provider === "openai") {
    if (scenario === "overload") return [503, { error: { code: "server_is_overloaded", message: "The server is overloaded", param: null, type: "service_unavailable_error" } }];
    const content = refused ? [{ type: "refusal", refusal: "I can't help with that." }] : cut ? [] : [{ type: "output_text", text, annotations: [] }];
    return [200, { id: `resp_mock_${hash(prompt + model)}`, object: "response", model, status: cut ? "incomplete" : "completed",
      incomplete_details: cut ? { reason: "max_output_tokens" } : null,
      output: [{ type: "reasoning", id: "rs_mock", summary: [] }, ...(cut ? [] : [{ type: "message", id: "msg_mock", role: "assistant", content }])],
      usage: { input_tokens: u.p, output_tokens: cut ? maxTokens : u.c, output_tokens_details: { reasoning_tokens: u.r }, total_tokens: u.p + u.c } }];
  }
  // google
  if (scenario === "overload") return [503, { error: { code: 503, message: "The model is overloaded. Please try again later.", status: "UNAVAILABLE" } }];
  if (refused) return [200, { promptFeedback: { blockReason: "PROHIBITED_CONTENT" }, usageMetadata: { promptTokenCount: u.p }, modelVersion: model }];
  return [200, { candidates: [{ content: { role: "model", parts: [{ text: "mock thought summary", thought: true }, ...(cut ? [] : [{ text }])] },
    finishReason: cut ? "MAX_TOKENS" : "STOP" }],
    usageMetadata: { promptTokenCount: u.p, candidatesTokenCount: cut ? 0 : u.c - u.r, thoughtsTokenCount: cut ? maxTokens : u.r, totalTokenCount: u.p + u.c },
    modelVersion: model, responseId: `mock-${hash(prompt + model)}` }];
}

function promptAndModel(provider, body, url) {
  if (provider === "openrouter") return { model: body.model, prompt: body.messages?.[0]?.content || "", maxTokens: body.max_tokens };
  if (provider === "anthropic") return { model: body.model, prompt: body.messages?.[0]?.content || "", maxTokens: body.max_tokens };
  if (provider === "openai") return { model: body.model, prompt: body.input || "", maxTokens: body.max_output_tokens };
  const m = decodeURIComponent((url.match(/models\/([^/:]+):generateContent/) || [])[1] || "");
  return { model: m, prompt: body.contents?.[0]?.parts?.[0]?.text || "", maxTokens: body.generationConfig?.maxOutputTokens };
}

const OR_MODELS = {
  data: [
    { id: "anthropic/claude-fable-5.2", name: "Anthropic: Claude Fable 5.2", pricing: { prompt: "0.000008", completion: "0.00004" }, reasoning: { mandatory: true, supported_efforts: ["max", "xhigh", "high", "medium", "low"] } },
    { id: "anthropic/claude-opus-5.5", name: "Anthropic: Claude Opus 5.5", pricing: { prompt: "0.000004", completion: "0.00002" }, reasoning: { mandatory: true, supported_efforts: ["max", "xhigh", "high", "medium", "low"] } },
    { id: "google/gemini-4-carbon", name: "Google: Gemini 4 Carbon", pricing: { prompt: "0.000002", completion: "0.00001" }, reasoning: { mandatory: true, supported_efforts: ["high", "medium", "low"] } },
    { id: "openai/gpt-6-luna", name: "OpenAI: GPT-6 Luna", pricing: { prompt: "0.0000001", completion: "0.0000005" }, reasoning: { supported_efforts: ["max", "xhigh", "high", "medium", "low", "none"] } },
    { id: "mock/extra-model", name: "Mock: extra model", pricing: { prompt: "0.000001", completion: "0.000002" }, reasoning: null },
    ...["refuse", "truncate", "slow", "malformed", "unreadable-once", "length", "error200", "overload"].map((s) => (
      { id: `mock/${s}`, name: `Mock scenario: ${s}`, pricing: { prompt: "0.000001", completion: "0.000002" }, reasoning: { supported_efforts: ["high", "medium", "low"] } })),
    { id: "openrouter/auto", name: "Auto router", pricing: { prompt: "-1", completion: "-1" } },
  ],
};

async function handleMock(req, res, url) {
  if (url === "/mock/_log" && req.method === "GET") return send(res, 200, log);
  if (url === "/mock/_reset" && req.method === "POST") { log.length = 0; seenOnce.clear(); return send(res, 200, { ok: true }); }
  const provider = url.split("/")[2];
  if (!["openrouter", "anthropic", "openai", "google"].includes(provider)) return send(res, 404, { error: "no such mock" });
  if (provider === "openrouter" && url === "/mock/openrouter/api/v1/models" && req.method === "GET") return send(res, 200, OR_MODELS);
  if (req.method !== "POST") return send(res, 405, { error: "POST only" });
  const chunks = [];
  for await (const c of req) chunks.push(c);
  const raw = Buffer.concat(chunks).toString("utf8");
  let body;
  try { body = JSON.parse(raw); } catch { return send(res, 400, { error: { message: "body is not JSON" } }); }
  const key = keyFrom(provider, req);
  const { model, prompt, maxTokens } = promptAndModel(provider, body, url);
  const entry = { t: new Date().toISOString(), provider, path: url, model, stage: stageOf(prompt),
    headerNames: Object.keys(req.headers).sort(), keyPresent: Boolean(key),
    keyInUrl: Boolean(key && url.includes(key)), keyInBody: Boolean(key && raw.includes(key)),
    browserAccessHeader: req.headers["anthropic-dangerous-direct-browser-access"] || null,
    anthropicVersion: req.headers["anthropic-version"] || null, body: { ...body, messages: undefined, input: undefined, contents: undefined },
    promptChars: prompt.length };
  log.push(entry);
  if (!key) { const [s, b, h] = authError(provider, "missing"); entry.status = s; return send(res, s, b, h); }
  if (key === "bad-key" || key === "no-credit" || key === "rate-limited") {
    const [s, b, h] = authError(provider, key === "bad-key" ? "bad" : key === "no-credit" ? "credit" : "rate");
    entry.status = s;
    return send(res, s, b, h);
  }
  const scenario = scenarioOf(model || "");
  entry.scenario = scenario;
  if (scenario === "slow") await sleep(2500);
  if (scenario === "malformed") { entry.status = 200; return send(res, 200, "<html>upstream proxy error</html>"); }
  const text = replyText(prompt, model, scenario, `${model}|${prompt.length}|${hash(prompt)}`);
  const [status, payload, headers] = wire(provider, { model, prompt, text, scenario, maxTokens });
  entry.status = status;
  return send(res, status, payload, headers || {});
}

async function handleStatic(req, res, url) {
  let p = decodeURIComponent(url.split("?")[0].split("#")[0]);
  if (p.endsWith("/")) p += "index.html";
  const file = path.resolve(ROOT, "." + p);
  if (!file.startsWith(ROOT + path.sep) && file !== ROOT) return send(res, 403, "forbidden");
  try {
    const st = await stat(file);
    if (st.isDirectory()) { res.writeHead(301, { location: url.split("?")[0] + "/" + (url.includes("?") ? "?" + url.split("?")[1] : "") }); return res.end(); }
    const data = await readFile(file);
    res.writeHead(200, { "content-type": TYPES[path.extname(file)] || "application/octet-stream", "cache-control": "no-store" });
    res.end(data);
  } catch { send(res, 404, "not found"); }
}

const server = http.createServer((req, res) => {
  const url = req.url || "/";
  (url.startsWith("/mock/") ? handleMock(req, res, url.split("?")[0]) : handleStatic(req, res, url)).catch((e) => send(res, 500, { error: String(e) }));
});
server.listen(PORT, "127.0.0.1", () => console.log(`mock providers + static ${ROOT} on http://127.0.0.1:${PORT}`));
