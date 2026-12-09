// base64 wrapping of data files that contain answers, so they are not readable at a glance in
// view-source or the network panel. This is NOT secrecy: anyone can decode it.
export const WRAP_FORMAT = "ust-play-b64-v1";

export function unwrap(obj) {
  if (!obj || obj.format !== WRAP_FORMAT || typeof obj.data !== "string") throw new Error("not a wrapped data file");
  return JSON.parse(b64ToText(obj.data));
}

export function wrap(value) {
  return { format: WRAP_FORMAT, note: "base64 of UTF-8 JSON; not encryption", data: textToB64(JSON.stringify(value)) };
}

export function b64ToText(b64) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new TextDecoder().decode(bytes);
}

export function textToB64(text) {
  const bytes = new TextEncoder().encode(text);
  let bin = "";
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}

/** URL-safe base64 without padding (for challenge links). */
export function toB64Url(text) {
  return textToB64(text).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function fromB64Url(s) {
  let b = s.replace(/-/g, "+").replace(/_/g, "/");
  while (b.length % 4) b += "=";
  return b64ToText(b);
}
