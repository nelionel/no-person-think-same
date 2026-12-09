// Wire formats of the four providers: build a request (without the key) and normalise a reply.
// Pure functions, unit-tested against recorded/handwritten bodies and exercised end to end
// against tests/mock/server.mjs. NOT tested against the real services with a real key.
//
// Sources read 2026-11-30 (see README "Provider facts"):
//   OpenRouter  https://openrouter.ai/docs/api/api-reference/chat/create-a-chat-completion.md
//   Anthropic   https://platform.claude.com/docs/en/api/messages/create.md, .../manage-claude/authentication.md
//   OpenAI      https://developers.openai.com/api/reference/resources/responses/methods/create.md
//   Google      https://aistudio.google.com/api-reference/generate-content

export const PROVIDERS = {
  openrouter: { label: "OpenRouter", base: "https://openrouter.ai", keyHint: "sk-or-...", keyPage: "https://openrouter.ai/settings/keys" },
  anthropic: { label: "Anthropic", base: "https://api.anthropic.com", keyHint: "sk-ant-...", keyPage: "https://platform.claude.com/settings/keys" },
  openai: { label: "OpenAI", base: "https://api.openai.com", keyHint: "sk-...", keyPage: "https://platform.openai.com/api-keys" },
  google: { label: "Google Gemini", base: "https://generativelanguage.googleapis.com", keyHint: "AIza... or an AI Studio key", keyPage: "https://aistudio.google.com/apikey" },
};

/** The only hosts a key is ever sent to; the page's Content-Security-Policy lists the same. */
export const API_HOSTS = Object.values(PROVIDERS).map((p) => new URL(p.base).host);

export const ANTHROPIC_VERSION = "2026-10-21";

/** The request a call sends, without the key. `base` lets the end-to-end test point at the mock server. */
export function buildRequest(provider, { model, prompt, effort, maxTokens, json = true }, base = PROVIDERS[provider].base) {
  const b = base.replace(/\/+$/, "");
  if (provider === "openrouter") {
    // The harness's own request body (runs/*/encodings.jsonl "request"): one user message, max_tokens,
    // reasoning.effort and response_format json_object.
    const body = { model, messages: [{ role: "user", content: prompt }], max_tokens: maxTokens };
    if (effort) body.reasoning = { effort };
    if (json) body.response_format = { type: "json_object" };
    return { url: `${b}/api/v1/chat/completions`, headers: { "Content-Type": "application/json",
      "X-OpenRouter-Title": "Universal Semantic Tunneling: play" }, body };
  }
  if (provider === "anthropic") {
    // No JSON mode exists on the Messages API (only a JSON schema), so none is sent: the prompt asks for JSON
    // and the harness's parser reads it. thinking "adaptive" + output_config.effort is the documented effort control.
    const body = { model, max_tokens: maxTokens, messages: [{ role: "user", content: prompt }] };
    if (effort) { body.thinking = { type: "adaptive" }; body.output_config = { effort }; }
    return { url: `${b}/v1/messages`, headers: { "content-type": "application/json", "anthropic-version": ANTHROPIC_VERSION,
      "anthropic-dangerous-direct-browser-access": "true" }, body };
  }
  if (provider === "openai") {
    const body = { model, input: prompt, max_output_tokens: maxTokens };
    if (effort) body.reasoning = { effort };
    if (json) body.text = { format: { type: "json_object" } };
    return { url: `${b}/v1/responses`, headers: { "Content-Type": "application/json" }, body };
  }
  if (provider === "google") {
    const generationConfig = { maxOutputTokens: maxTokens };
    if (json) generationConfig.responseMimeType = "application/json";
    if (effort) generationConfig.thinkingConfig = { thinkingLevel: effort };
    return { url: `${b}/v1beta/models/${encodeURIComponent(model)}:generateContent`, headers: { "Content-Type": "application/json" },
      body: { contents: [{ role: "user", parts: [{ text: prompt }] }], generationConfig } };
  }
  throw new Error(`unknown provider ${provider}`);
}

/** The header that carries the key. Kept apart so that nothing else ever touches the key. */
export function authHeaders(provider, key) {
  if (!key) throw new Error("no key");
  if (provider === "anthropic") return { "x-api-key": key };
  if (provider === "google") return { "x-goog-api-key": key };
  return { Authorization: `Bearer ${key}` };
}

const num = (x) => (typeof x === "number" && Number.isFinite(x) ? x : null);

function blank(status) {
  return { ok: false, status, text: null, finish: null, nativeFinish: null, refusal: null,
    usage: { prompt: null, completion: null, reasoning: null, costUsd: null }, model: null, id: null, error: null };
}

/** Classify an HTTP error of any provider into one kind the page can explain. */
export function errorKind(provider, status, body) {
  const e = (body && body.error) || {};
  const type = String(e.type || e.status || (e.metadata && e.metadata.error_type) || "").toLowerCase();
  const code = String(e.code || "").toLowerCase();
  const msg = String(e.message || "").toLowerCase();
  if (status === 401) return "auth";
  if (provider === "google" && status === 400 && /api[_ ]?key/.test(msg + JSON.stringify(e.details || ""))) return "auth";
  if (status === 403) {
    if (provider === "openrouter" && (e.metadata && (e.metadata.reasons || e.metadata.flagged_input))) return "refusal";
    return provider === "google" || provider === "openai" ? "auth" : "forbidden";
  }
  if (status === 402 || type.includes("billing") || type === "insufficient_quota" || code.includes("insufficient_quota") ||
      code.includes("credit") || code.includes("spend_limit")) return "credits";
  if (status === 429) return provider === "google" && /prepay|credit/.test(msg) ? "credits" : "rate_limit";
  if (status === 404) return "not_found";
  if (status === 408 || status === 504 || status === 524 || type.includes("timeout")) return "timeout";
  if (status === 529 || status === 503 || status === 502 || type.includes("overloaded")) return "overloaded";
  if (status === 400 || status === 413 || status === 422) return "bad_request";
  if (status >= 500) return "server";
  return "unknown";
}

function retryAfterSeconds(headers) {
  const h = headers || {};
  const v = h["retry-after"] ?? h["Retry-After"];
  if (v == null) return null;
  const s = Number(v);
  if (Number.isFinite(s)) return Math.max(0, s);
  const t = Date.parse(v);
  return Number.isFinite(t) ? Math.max(0, Math.round((t - Date.now()) / 1000)) : null;
}

/**
 * Normalise a provider reply. `headers` is a plain object with lower-case names.
 * Returns {ok, status, text, finish, nativeFinish, refusal, usage{prompt,completion,reasoning,costUsd}, model, id, error}.
 * finish is one of "stop" | "length" | "content_filter" | "error" | "other" | null (as OpenRouter normalises it).
 * error is null or {kind, status, message, retryAfterS}.
 */
export function parseResponse(provider, status, headers, bodyText) {
  const out = blank(status);
  let body = null;
  try { body = bodyText ? JSON.parse(bodyText) : null; } catch { body = null; }
  if (status < 200 || status >= 300) {
    const kind = body ? errorKind(provider, status, body) : (status === 429 ? "rate_limit" : status >= 500 ? "server" : status === 401 ? "auth" : "malformed");
    const message = body && body.error ? String(body.error.message || body.error.type || JSON.stringify(body.error)) : `HTTP ${status}`;
    out.error = { kind, status, message, retryAfterS: retryAfterSeconds(headers) };
    return out;
  }
  if (!body || typeof body !== "object") {
    out.error = { kind: "malformed", status, message: "the reply was not JSON", retryAfterS: null };
    return out;
  }
  if (provider === "openrouter") return parseOpenRouter(out, body, headers);
  if (provider === "anthropic") return parseAnthropic(out, body);
  if (provider === "openai") return parseOpenAI(out, body);
  if (provider === "google") return parseGoogle(out, body);
  throw new Error(`unknown provider ${provider}`);
}

function textOf(content) {
  if (typeof content === "string") return content;
  if (Array.isArray(content)) return content.map((p) => (typeof p === "string" ? p : p && typeof p.text === "string" ? p.text : "")).join("");
  return null;
}

function parseOpenRouter(out, body, headers) {
  out.id = body.id ?? null;
  out.model = body.model ?? null;
  const u = body.usage || {};
  out.usage = { prompt: num(u.prompt_tokens), completion: num(u.completion_tokens),
    reasoning: num(u.completion_tokens_details && u.completion_tokens_details.reasoning_tokens) ?? num(u.reasoning_tokens),
    costUsd: num(u.cost) };
  const choice = (body.choices || [])[0];
  if (body.error && (!choice || choice.finish_reason === "error" || !choice.message)) {
    // OpenRouter can report an error inside an HTTP 200 body.
    const status = num(body.error.code) || 200;
    out.error = { kind: errorKind("openrouter", status, body), status, message: String(body.error.message || "error"), retryAfterS: retryAfterSeconds(headers) };
    return out;
  }
  if (!choice) {
    out.error = { kind: "malformed", status: out.status, message: "the reply had no choices", retryAfterS: null };
    return out;
  }
  const msg = choice.message || {};
  out.text = textOf(msg.content);
  out.refusal = typeof msg.refusal === "string" && msg.refusal ? msg.refusal : null;
  out.finish = choice.finish_reason ?? null;
  out.nativeFinish = choice.native_finish_reason ?? null;
  if (choice.error) out.error = { kind: "server", status: num(choice.error.code) || 200, message: String(choice.error.message || "error"), retryAfterS: null };
  if (out.refusal && !out.finish) out.finish = "content_filter";
  out.ok = !out.error;
  return out;
}

function parseAnthropic(out, body) {
  if (body.type === "error") {
    out.error = { kind: errorKind("anthropic", 500, body), status: out.status, message: String(body.error && body.error.message), retryAfterS: null };
    return out;
  }
  out.id = body.id ?? null;
  out.model = body.model ?? null;
  const blocks = Array.isArray(body.content) ? body.content : [];
  out.text = blocks.filter((b) => b && b.type === "text").map((b) => b.text || "").join("");
  const u = body.usage || {};
  out.usage = { prompt: num(u.input_tokens), completion: num(u.output_tokens),
    reasoning: num(u.output_tokens_details && u.output_tokens_details.thinking_tokens), costUsd: null };
  out.nativeFinish = body.stop_reason ?? null;
  out.finish = { end_turn: "stop", stop_sequence: "stop", max_tokens: "length", model_context_window_exceeded: "length",
    refusal: "content_filter", pause_turn: "other", tool_use: "other" }[body.stop_reason] ?? (body.stop_reason ? "other" : null);
  if (body.stop_reason === "refusal") {
    const d = body.stop_details || {};
    out.refusal = d.explanation || (d.category ? `refused (${d.category})` : "the model refused");
  }
  out.ok = true;
  return out;
}

function parseOpenAI(out, body) {
  out.id = body.id ?? null;
  out.model = body.model ?? null;
  const u = body.usage || {};
  out.usage = { prompt: num(u.input_tokens), completion: num(u.output_tokens),
    reasoning: num(u.output_tokens_details && u.output_tokens_details.reasoning_tokens), costUsd: null };
  if (body.status === "failed" || (body.error && body.status !== "completed")) {
    out.error = { kind: "server", status: out.status, message: String((body.error && body.error.message) || "the response failed"), retryAfterS: null };
    return out;
  }
  let text = "", refusal = null;
  for (const item of Array.isArray(body.output) ? body.output : []) {
    if (!item || item.type !== "message") continue;
    for (const c of item.content || []) {
      if (c.type === "output_text" && typeof c.text === "string") text += c.text;
      else if (c.type === "refusal") refusal = c.refusal || "the model refused";
    }
  }
  out.text = text || (typeof body.output_text === "string" ? body.output_text : text);
  out.refusal = refusal;
  const reason = body.incomplete_details && body.incomplete_details.reason;
  out.nativeFinish = body.status === "incomplete" ? `incomplete:${reason}` : body.status ?? null;
  if (refusal) out.finish = "content_filter";
  else if (body.status === "completed") out.finish = "stop";
  else if (body.status === "incomplete") out.finish = reason === "max_output_tokens" ? "length" : reason === "content_filter" ? "content_filter" : "other";
  else out.finish = "other";
  out.ok = true;
  return out;
}

const GOOGLE_BLOCKED = new Set(["SAFETY", "RECITATION", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII", "IMAGE_SAFETY", "LANGUAGE"]);

function parseGoogle(out, body) {
  out.model = body.modelVersion ?? null;
  out.id = body.responseId ?? null;
  const u = body.usageMetadata || {};
  const cand = num(u.candidatesTokenCount), thoughts = num(u.thoughtsTokenCount);
  out.usage = { prompt: num(u.promptTokenCount), completion: cand == null && thoughts == null ? null : (cand || 0) + (thoughts || 0),
    reasoning: thoughts, costUsd: null };
  const block = body.promptFeedback && body.promptFeedback.blockReason;
  const c = (body.candidates || [])[0];
  if (!c) {
    if (block) {
      out.finish = "content_filter"; out.nativeFinish = `prompt:${block}`; out.refusal = `the prompt was blocked (${block})`; out.text = "";
      out.ok = true;
      return out;
    }
    out.error = { kind: "malformed", status: out.status, message: "the reply had no candidates", retryAfterS: null };
    return out;
  }
  const parts = (c.content && c.content.parts) || [];
  out.text = parts.filter((p) => p && !p.thought && typeof p.text === "string").map((p) => p.text).join("");
  out.nativeFinish = c.finishReason ?? null;
  out.finish = c.finishReason === "STOP" ? "stop" : c.finishReason === "MAX_TOKENS" ? "length" :
    GOOGLE_BLOCKED.has(c.finishReason) ? "content_filter" : c.finishReason ? "other" : null;
  if (out.finish === "content_filter") out.refusal = c.finishMessage || `blocked (${c.finishReason})`;
  out.ok = true;
  return out;
}

/** True for a reply worth asking for again when it cannot be read (pst.run.ended_normally). */
export function endedNormally(result) {
  return result.finish === "stop" || (result.finish == null && Boolean((result.text || "").trim()));
}

/** The cost of a call in US dollars: the provider's own figure when given, else tokens x listed prices. */
export function costOf(result, prices) {
  if (result.usage.costUsd != null) return { usd: result.usage.costUsd, estimated: false };
  if (!prices) return { usd: null, estimated: true };
  const p = result.usage.prompt || 0, c = result.usage.completion || 0;
  return { usd: (p * prices.usd_per_m_in + c * prices.usd_per_m_out) / 1e6, estimated: true };
}
