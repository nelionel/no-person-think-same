/* Decoded games on the front page ("What gets through").
 *
 * The owner, 8 December 2026, about the bars that stood here: "This is an utterly random ass section. Show
 * remacable encodoigns / decodings. like the big integer, etc." and "AND THE GOOD DECODINGS".
 *
 * The games are chosen by tools/build_site_charts.py (remarkable(), REMARKABLE_RULE) and arrive in
 * core.json as exposition_plots.remarkable: the six hardest secrets, each with one short message that readers
 * from another developer decoded in full, and up to three of those readings. They are chosen successes, and the
 * block says so and prints each secret's own count beside them.
 *
 * Each game is drawn as the video draws a game: secret.txt, the writer with message.txt, then each reader with
 * guess.txt, the judge's stamp and explanation.txt (the shared reading parts of data.js).
 */
import { esc, fmt, intFmt, renderCleanText, fileBoxHtml, avatarFor, foldTextHtml, stampHtml, mailIcon, wordCount } from "./data.js";

/* The owner, 8 December 2026, on this block: "just make sure you add some separators here please". */
const RULE = `<hr class="remark-rule">`;
const plural = (n, one, many) => `${intFmt(n)} ${Number(n) === 1 ? one : many}`;

/* One reader of the message: its character, its guess with the judge's stamp, and beside the guess, on the right, the
 * envelope of its explanation.txt, which opens the file under them. The owner, 8 December 2026: "sorry, explanations
 * should be next to the guess, on the right" and "the judge is not necessary here", so no judge stands under a
 * reader in this block; the stamp carries the grade. */
function readerHtml(r) {
  const who = avatarFor(r.reader_model, 5, r.reader_name) || `<b class="av-name">${esc(r.reader_name)}</b>`;
  const len = `${plural(wordCount(r.explanation), "word", "words")}`;
  const guess = fileBoxHtml("guess.txt", `<div class="say">${esc(r.guess)}</div>`, { cls: "stamped", after: stampHtml(r.score) });
  const mail = r.explanation
    ? `<button type="button" class="rd-mail" data-rd-open aria-expanded="false" title="Open explanation.txt">${mailIcon("explanation")}<span class="rd-mail-name">explanation.txt</span> <span class="rd-mail-len">${len}</span></button>`
    : "";
  const expl = r.explanation
    ? fileBoxHtml("explanation.txt", `<div class="rd-talk">${esc(r.explanation)}</div>`, { cls: "rd-expl", note: `${esc(r.reader_name)}, ${len}`, attrs: "hidden" })
    : "";
  return `<div class="rd-scene remark-reader">
      <div class="turn left rd-reader">
        <div class="speaker">${who}<span class="effort">${esc(r.reader_effort)} effort</span></div>
        <div class="rd-files">${guess}${mail}</div>${expl}
      </div>
    </div>`;
}

function gameHtml(g) {
  const who = avatarFor(g.writer_model, 5, g.writer_name) || `<b class="av-name">${esc(g.writer_name)}</b>`;
  const blanked = g.blanked ? `, ${plural(g.blanked, "word", "words")} outside the list replaced by ___` : "";
  const message = fileBoxHtml(
    "message.txt",
    `<div class="caveman">${foldTextHtml(g.message, { limit: 120, render: (piece) => renderCleanText(piece) })}</div>`,
    { note: `${plural(g.words, "word", "words")} of ${esc(g.vocabulary_name)}${blanked}` },
  );
  const readers = g.readings.map(readerHtml).join(RULE);
  const others = g.other_developer_readings;
  return `
    <div class="remark-top">
      ${fileBoxHtml("secret.txt", `<div class="say">${esc(g.secret)}</div>`, { note: "the readers never see it" })}
      <p class="remark-fact">Difficulty <b>${fmt(100 + Number(g.difficulty))}</b>. In all graded readings of this secret, <b>${intFmt(g.secret_full)} of ${intFmt(g.secret_graded)}</b> recovered it in full.</p>
    </div>
    <div class="rd-scene remark-writer">
      <div class="turn left rd-reader">
        <div class="speaker">${who}<span class="effort">${esc(g.writer_effort)} effort</span></div>
        <div class="rd-files">${message}</div>
      </div>
    </div>
    ${RULE}
    <p class="remark-fact">${plural(others, "model", "models")} from other developers read this message, and <b>${intFmt(g.other_developer_full)}</b> decoded it in full${g.readings.length < g.other_developer_full ? `. ${plural(g.readings.length, "of them is", "of them are")} shown` : ""}:</p>
    ${readers}
    ${RULE}
    <p class="remark-more"><a class="textlink" href="#games-${encodeURIComponent(g.question_id)}">Every message and guess for this secret &rarr;</a></p>`;
}

export function remarkableHtml(data) {
  const games = (data && data.games) || [];
  if (!games.length) return `<p class="err">The decoded games for this block are missing from this copy of the data (core.json, exposition_plots.remarkable).</p>`;
  // The secrets stand hardest first; the block opens on the one whose message is shortest, which fits on a screen.
  const first = games.reduce((best, g, i) => (g.words < games[best].words ? i : best), 0);
  return `<div class="card remark" id="remarkable">
      <h3>The hardest secrets, decoded</h3>
      <p class="remark-lede">Six secrets were the hardest in the benchmark. Each still has a message that models from another developer decoded in full. Pick a secret:</p>
      <div class="seg remark-pick" role="group" aria-label="Secret">
        ${games.map((g, i) => `<button type="button" data-remark="${i}" aria-pressed="${i === first}">${esc(g.secret)}</button>`).join("")}
      </div>
      <div class="remark-game" id="remark-game" aria-live="polite">${gameHtml(games[first])}</div>
      <p class="cap">${esc(data.rule || "")}</p>
    </div>`;
}

export function bindRemarkable(root, data) {
  const box = root.querySelector("#remarkable");
  const games = (data && data.games) || [];
  if (!box || !games.length) return;
  const slot = box.querySelector("#remark-game");
  box.querySelectorAll("[data-remark]").forEach((btn) => btn.addEventListener("click", () => {
    const g = games[Number(btn.dataset.remark)];
    if (!g) return;
    box.querySelectorAll("[data-remark]").forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
    slot.innerHTML = gameHtml(g);
  }));
}
