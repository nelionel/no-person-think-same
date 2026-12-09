// A JSON reader that behaves like CPython's json module with strict=False, which
// pst/parse.py relies on: raw control characters are allowed inside strings,
// NaN / Infinity / -Infinity are accepted, integers stay exact (BigInt), floats are
// JS numbers, duplicate keys keep the last value, and raw_decode(text, i) reads one
// value starting exactly at i and reports where it ended.
//
// Values: dict -> PyDict (a Map subclass), list -> Array, str -> string,
// int -> bigint, float -> number, true/false -> boolean, null -> null.

export class PyDict extends Map {}

export class PyJSONError extends Error {
  constructor(msg, pos) { super(`${msg}: char ${pos}`); this.pos = pos; }
}

export class PyRecursionError extends Error {}

const WS = new Set([" ", "\t", "\n", "\r"]);
// CPython raises RecursionError near its recursion limit (1000 frames); the exact
// depth depends on the caller's stack. Replies are never nested this deep.
const MAX_DEPTH = 990;
const NUMBER = /-?(?:0|[1-9][0-9]*)(\.[0-9]+)?([eE][-+]?[0-9]+)?/y;

function skipWs(s, i) {
  while (i < s.length && WS.has(s[i])) i++;
  return i;
}

function scanString(s, end) {
  // `end` is just after the opening quote.
  const begin = end - 1;
  let out = "";
  for (;;) {
    let j = end;
    while (j < s.length && s[j] !== '"' && s[j] !== "\\") j++;
    if (j >= s.length) throw new PyJSONError("Unterminated string starting at", begin);
    out += s.slice(end, j); // strict=False: control characters are kept as they are
    if (s[j] === '"') return [out, j + 1];
    // backslash escape
    const esc = s[j + 1];
    if (esc === undefined) throw new PyJSONError("Unterminated string starting at", begin);
    if (esc !== "u") {
      const map = { '"': '"', "\\": "\\", "/": "/", b: "\b", f: "\f", n: "\n", r: "\r", t: "\t" };
      if (!(esc in map)) throw new PyJSONError(`Invalid \\escape: ${JSON.stringify(esc)}`, j);
      out += map[esc];
      end = j + 2;
      continue;
    }
    const hex = s.slice(j + 2, j + 6);
    if (!/^[0-9a-fA-F]{4}$/.test(hex)) throw new PyJSONError("Invalid \\uXXXX escape", j + 1);
    let code = parseInt(hex, 16);
    end = j + 6;
    // A high surrogate followed by an escaped low surrogate becomes one code point in Python;
    // in UTF-16 that is the same two code units, so appending both is identical.
    out += String.fromCharCode(code);
  }
}

function scanOnce(s, i, depth) {
  if (i >= s.length) throw new PyJSONError("Expecting value", i);
  const c = s[i];
  if (c === '"') return scanString(s, i + 1);
  if (c === "{") return parseObject(s, i + 1, depth + 1);
  if (c === "[") return parseArray(s, i + 1, depth + 1);
  if (c === "n" && s.startsWith("null", i)) return [null, i + 4];
  if (c === "t" && s.startsWith("true", i)) return [true, i + 4];
  if (c === "f" && s.startsWith("false", i)) return [false, i + 5];
  NUMBER.lastIndex = i;
  const m = NUMBER.exec(s);
  if (m && m.index === i) {
    const text = m[0];
    if (m[1] !== undefined || m[2] !== undefined) return [Number(text), i + text.length];
    return [BigInt(text), i + text.length];
  }
  if (c === "N" && s.startsWith("NaN", i)) return [NaN, i + 3];
  if (c === "I" && s.startsWith("Infinity", i)) return [Infinity, i + 8];
  if (c === "-" && s.startsWith("-Infinity", i)) return [-Infinity, i + 9];
  throw new PyJSONError("Expecting value", i);
}

function parseObject(s, end, depth) {
  if (depth > MAX_DEPTH) throw new PyRecursionError("maximum recursion depth exceeded");
  const obj = new PyDict();
  end = skipWs(s, end);
  if (s[end] !== '"') {
    if (s[end] === "}") return [obj, end + 1];
    throw new PyJSONError("Expecting property name enclosed in double quotes", end);
  }
  end += 1;
  for (;;) {
    let key;
    [key, end] = scanString(s, end);
    end = skipWs(s, end);
    if (s[end] !== ":") throw new PyJSONError("Expecting ':' delimiter", end);
    end = skipWs(s, end + 1);
    let value;
    [value, end] = scanOnce(s, end, depth);
    obj.set(key, value);
    end = skipWs(s, end);
    const next = s[end];
    end += 1;
    if (next === "}") return [obj, end];
    if (next !== ",") throw new PyJSONError("Expecting ',' delimiter", end - 1);
    end = skipWs(s, end);
    if (s[end] !== '"') throw new PyJSONError("Expecting property name enclosed in double quotes", end);
    end += 1;
  }
}

function parseArray(s, end, depth) {
  if (depth > MAX_DEPTH) throw new PyRecursionError("maximum recursion depth exceeded");
  const arr = [];
  end = skipWs(s, end);
  if (s[end] === "]") return [arr, end + 1];
  for (;;) {
    let value;
    [value, end] = scanOnce(s, end, depth);
    arr.push(value);
    end = skipWs(s, end);
    const next = s[end];
    end += 1;
    if (next === "]") return [arr, end];
    if (next !== ",") throw new PyJSONError("Expecting ',' delimiter", end - 1);
    end = skipWs(s, end);
    if (s[end] === "]") throw new PyJSONError("Illegal trailing comma before end of array", end);
  }
}

/** json.JSONDecoder(strict=False).raw_decode(s, idx): [value, end]. */
export function rawDecode(s, idx = 0) {
  return scanOnce(s, idx, 0);
}

/** json.loads(s, strict=False). */
export function loads(s) {
  let i = skipWs(s, 0);
  const [value, end] = scanOnce(s, i, 0);
  const after = skipWs(s, end);
  if (after !== s.length) throw new PyJSONError("Extra data", after);
  return value;
}

export function isDict(v) { return v instanceof PyDict; }

/** Python's type(v).__name__ for a value produced by this reader. */
export function pyTypeName(v) {
  if (v === null) return "NoneType";
  if (typeof v === "boolean") return "bool";
  if (typeof v === "bigint") return "int";
  if (typeof v === "number") return "float";
  if (typeof v === "string") return "str";
  if (Array.isArray(v)) return "list";
  if (v instanceof PyDict) return "dict";
  return typeof v;
}

/** repr(float) / str(float) in Python 3 (shortest round-trip digits, Python's exponent style). */
export function pyFloatRepr(x) {
  if (Number.isNaN(x)) return "nan";
  if (x === Infinity) return "inf";
  if (x === -Infinity) return "-inf";
  if (x === 0) return Object.is(x, -0) ? "-0.0" : "0.0";
  // Shortest round-trip digits and decimal exponent from JS's own algorithm.
  const exp = x.toExponential(); // e.g. "1.5e-5", "-1.2345e+17"
  const m = /^(-?)(\d)(?:\.(\d+))?e([+-]\d+)$/.exec(exp);
  const sign = m[1];
  const digits = m[2] + (m[3] || "");
  const e = parseInt(m[4], 10); // value = 0.d1d2... * 10^(e+1)
  const decpt = e + 1;
  if (-4 < decpt && decpt <= 16) {
    // fixed notation, like float_repr_style 'short' with repr rules
    let s;
    if (decpt <= 0) s = "0." + "0".repeat(-decpt) + digits;
    else if (decpt >= digits.length) s = digits + "0".repeat(decpt - digits.length) + ".0";
    else s = digits.slice(0, decpt) + "." + digits.slice(decpt);
    return sign + s;
  }
  const mant = digits.length > 1 ? digits[0] + "." + digits.slice(1) : digits[0];
  const ee = decpt - 1;
  return sign + mant + "e" + (ee < 0 ? "-" : "+") + String(Math.abs(ee)).padStart(2, "0");
}

/** Python's str() of a scalar produced by this reader (used where parse.py calls str(item)). */
export function pyStr(v) {
  if (typeof v === "string") return v;
  if (typeof v === "bigint") return v.toString();
  if (typeof v === "number") return pyFloatRepr(v);
  if (typeof v === "boolean") return v ? "True" : "False";
  if (v === null) return "None";
  throw new Error("pyStr: unsupported value");
}

/** Convert a PyDict tree to plain JS (ints become numbers when safe, else strings). For display only. */
export function toPlain(v) {
  if (v instanceof PyDict) {
    const o = {};
    for (const [k, val] of v) o[k] = toPlain(val);
    return o;
  }
  if (Array.isArray(v)) return v.map(toPlain);
  if (typeof v === "bigint") {
    const n = Number(v);
    return Number.isSafeInteger(n) ? n : v.toString();
  }
  return v;
}
