// Read a model's reply as the one JSON object it was asked for: a port of pst/parse.py.
import { loads, rawDecode, PyDict, PyRecursionError, pyTypeName, pyStr, pyFloatRepr, toPlain } from "./pyjson.js";

// Python's str.isspace() set: what str.strip() removes and what re's \s matches in parse.py / score.py.
export const PY_WS = "\t\n\u000b\u000c\r\u001c\u001d\u001e\u001f \u0085\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000";
const PY_WS_CLASS = "\\t\\n\\u000b\\u000c\\r\\u001c-\\u001f \\u0085\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";

export function pyStrip(s) {
  let i = 0, j = s.length;
  while (i < j && PY_WS.includes(s[i])) i++;
  while (j > i && PY_WS.includes(s[j - 1])) j--;
  return s.slice(i, j);
}

// ```json ... ``` or ``` ... ```; the language tag is optional (re.DOTALL; \s is Python's whitespace).
const FENCED_BLOCK = new RegExp("```[A-Za-z0-9_-]*[" + PY_WS_CLASS + "]*([\\s\\S]*?)```", "g");

function loadsObject(text) {
  try {
    const value = loads(pyStrip(text));
    return value instanceof PyDict ? value : null;
  } catch (e) {
    return null; // ValueError or RecursionError
  }
}

function findObject(text) {
  const whole = loadsObject(text);
  if (whole) return whole;
  FENCED_BLOCK.lastIndex = 0;
  for (const m of text.matchAll(FENCED_BLOCK)) {
    const fenced = loadsObject(m[1]);
    if (fenced) return fenced;
  }
  let start = text.indexOf("{");
  while (start !== -1) {
    let value = null;
    try {
      value = rawDecode(text, start)[0];
    } catch (e) {
      if (e instanceof PyRecursionError) return null; // nested far too deep to be a reply
      value = null;
    }
    if (value instanceof PyDict) return value;
    start = text.indexOf("{", start + 1);
  }
  return null;
}

function asType(value, wanted) {
  const got = pyTypeName(value);
  if (wanted === "float") {
    if (typeof value === "boolean" || !(typeof value === "bigint" || typeof value === "number")) {
      return [null, `should be a number, got ${got}`];
    }
    const number = Number(value);
    if (!Number.isFinite(number)) return [null, "is not a finite number"];
    return [number, null];
  }
  if (wanted === "str" && !(typeof value === "string" || typeof value === "boolean")) {
    // A guess given as a JSON number or as a list of plain values is read as its text.
    if (typeof value === "bigint") return [value.toString(), null];
    if (typeof value === "number" && Number.isFinite(value)) {
      return [Number.isInteger(value) ? BigInt(value).toString() : pyFloatRepr(value), null];
    }
    if (Array.isArray(value) && value.length && value.every((item) =>
      typeof item === "string" || typeof item === "bigint" || typeof item === "number")) {
      return [value.map(pyStr).join(", "), null];
    }
  }
  if (typeof value === "boolean") return [null, `should be ${wanted}, got ${got}`];
  if (wanted === "str" && typeof value !== "string") return [null, `should be str, got ${got}`];
  return [value, null];
}

function pyRepr(key) {
  // repr() of the simple key names used here
  return key.includes("'") && !key.includes('"') ? `"${key}"` : `'${key.replace(/\\/g, "\\\\").replace(/'/g, "\\'")}'`;
}

/**
 * parse_reply(text, required): [obj, null] when the reply holds the wanted JSON object, else [null, reason].
 * `required` maps each key to "str" or "float". The object is looked for in the whole reply, then in a
 * fenced code block, then at the first "{" from which a complete JSON object can be read.
 * The returned object is plain JS: required keys have JS strings/numbers; other keys are converted for display.
 */
export function parseReply(text, required) {
  if (typeof text !== "string") return [null, "the reply is not text"];
  if (!pyStrip(text)) return [null, "the reply is empty"];
  const obj = findObject(text);
  if (!obj) return [null, "no JSON object found in the reply"];
  const out = toPlain(obj);
  for (const [key, wanted] of Object.entries(required)) {
    if (!obj.has(key)) return [null, `the key ${pyRepr(key)} is missing`];
    const [value, problem] = asType(obj.get(key), wanted);
    if (problem) return [null, `the key ${pyRepr(key)} ${problem}`];
    out[key] = value;
  }
  return [out, null];
}

export const ENCODER_KEYS = { explanation: "str" };
export const DECODER_KEYS = { guess: "str", reasoning: "str" };
export const EVALUATOR_KEYS = { score: "float", why: "str" };
