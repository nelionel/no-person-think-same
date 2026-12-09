// One model call from the browser: fetch to the chosen provider's API host only, with a timeout,
// and a normalised result. The key goes into exactly one request header and nowhere else: never into
// a URL, a log, an error message, the page, or exported data.
import { PROVIDERS, buildRequest, authHeaders, parseResponse } from "./wire.js";

/** Where calls go. Real hosts, unless the page runs on localhost with ?mock (the end-to-end test). */
export function baseFor(provider, env = globalThis.location) {
  if (isMockMode(env)) return `${env.origin}/mock/${provider}`;
  return PROVIDERS[provider].base;
}

export function isMockMode(env = globalThis.location) {
  if (!env || !env.hostname) return false;
  const local = env.hostname === "localhost" || env.hostname === "127.0.0.1" || env.hostname === "[::1]";
  return local && new URLSearchParams(env.search || "").has("mock");
}

/** Remove the key from any text that could reach the screen. */
export function scrub(text, key) {
  if (text == null) return text;
  let s = String(text);
  if (key && key.length >= 4) s = s.split(key).join("[your key]");
  return s.replace(/(sk-[A-Za-z0-9_-]{6})[A-Za-z0-9_-]{10,}/g, "$1\u2026").replace(/(AIza[A-Za-z0-9_-]{4})[A-Za-z0-9_-]{20,}/g, "$1\u2026");
}

/**
 * callModel({provider, key, model, prompt, effort, maxTokens, json, timeoutMs, signal, fetchImpl, base})
 * -> {request (without key), result (normalised), rawBody, elapsedMs}
 */
export async function callModel(opts) {
  const { provider, key, model, prompt, effort, maxTokens, json = true, timeoutMs = 15 * 60 * 1000, signal,
    fetchImpl = globalThis.fetch.bind(globalThis), base = baseFor(provider) } = opts;
  const req = buildRequest(provider, { model, prompt, effort, maxTokens, json }, base);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(new DOMException("timeout", "TimeoutError")), timeoutMs);
  const onAbort = () => controller.abort(signal.reason);
  if (signal) { if (signal.aborted) controller.abort(signal.reason); else signal.addEventListener("abort", onAbort, { once: true }); }
  const started = Date.now();
  let res, rawBody = "";
  try {
    res = await fetchImpl(req.url, {
      method: "POST",
      headers: { ...req.headers, ...authHeaders(provider, key) },
      body: JSON.stringify(req.body),
      signal: controller.signal,
      credentials: "omit",
      referrerPolicy: "no-referrer",
      cache: "no-store",
      mode: "cors",
    });
    rawBody = await res.text();
  } catch (e) {
    clearTimeout(timer);
    if (signal) signal.removeEventListener("abort", onAbort);
    const timedOut = controller.signal.reason && controller.signal.reason.name === "TimeoutError";
    const cancelled = !timedOut && controller.signal.aborted;
    return { request: req, rawBody: "", elapsedMs: Date.now() - started, result: {
      ok: false, status: 0, text: null, finish: null, nativeFinish: null, refusal: null,
      usage: { prompt: null, completion: null, reasoning: null, costUsd: null }, model: null, id: null,
      error: { kind: timedOut ? "timeout" : cancelled ? "cancelled" : "network", status: 0, retryAfterS: null,
        message: timedOut ? `no reply within ${Math.round(timeoutMs / 1000)} s` : cancelled ? "cancelled" :
          scrub(`the request did not reach ${new URL(req.url).host} (network error or blocked by the browser): ${e && e.message}`, key) } } };
  }
  clearTimeout(timer);
  if (signal) signal.removeEventListener("abort", onAbort);
  const headers = {};
  res.headers.forEach((v, k) => { headers[k.toLowerCase()] = v; });
  const result = parseResponse(provider, res.status, headers, rawBody);
  if (result.error) result.error.message = scrub(result.error.message, key);
  return { request: req, result, rawBody: scrub(rawBody, key), elapsedMs: Date.now() - started };
}

/** Plain-language explanation of an error kind, for the page. */
export function explainError(err, providerLabel) {
  const p = providerLabel || "the provider";
  switch (err.kind) {
    case "auth": return `${p} did not accept the key (HTTP ${err.status}). Check that you pasted the whole key and that it is for ${p}.`;
    case "credits": return `${p} says the account or key has no credit left (HTTP ${err.status}).`;
    case "rate_limit": return `${p} is rate-limiting this key (HTTP 429)${err.retryAfterS != null ? `; it asks to wait ${err.retryAfterS} s` : ""}. Wait, then retry this call.`;
    case "refusal": return `${p} blocked the request (moderation or a guardrail).`;
    case "forbidden": return `${p} refused the request (HTTP 403): the key may lack permission for this model.`;
    case "not_found": return `${p} does not know this model id (HTTP 404).`;
    case "overloaded": return `${p} or its upstream model is overloaded (HTTP ${err.status}). Retry in a moment.`;
    case "timeout": return `The call timed out: ${err.message}.`;
    case "cancelled": return "You cancelled this call.";
    case "network": return `${err.message}. If you use an ad blocker or a strict privacy extension, it may block calls to ${p}.`;
    case "bad_request": return `${p} rejected the request (HTTP ${err.status}): ${err.message}`;
    case "malformed": return `${p} sent a reply that is not valid JSON (HTTP ${err.status}).`;
    default: return `${p} returned an error (HTTP ${err.status}): ${err.message}`;
  }
}
