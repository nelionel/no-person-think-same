import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { unwrap } from "../js/harness/b64.js";
import { indexById } from "../js/harness/questions.js";

export const TESTS = dirname(fileURLToPath(import.meta.url));
export const PLAY = join(TESTS, "..");
export const SITE = join(PLAY, "..");

export function fixture(name) {
  return JSON.parse(readFileSync(join(TESTS, "fixtures", name), "utf8"));
}

export function playData(name) {
  return JSON.parse(readFileSync(join(PLAY, "data", name), "utf8"));
}

let bench;
export function benchmark() {
  if (!bench) bench = indexById(unwrap(playData("benchmark.json")).questions);
  return bench;
}

export function sha256(text) {
  return createHash("sha256").update(text, "utf8").digest("hex");
}
