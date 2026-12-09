/* Start page: the whole story from top to bottom, in the order of the section rail.
 *   The title, the launch video and the game in one picture, then one round to play (#play), what was found,
 *   how narrow the channel can get, ratings, limits, the games, the method.
 * Each section opens with one caption line between two rules, shows one statement and its plot, and ends with
 * links to the full page. Detail a first reading does not need sits in a drawer.
 */
import { esc, fmt, intFmt, mailIcon, renderMath, renderCleanText, sceneHtml, playScene, bindScenes, fileBoxHtml, avatarFor, stampHtml, wilson, INTERVAL } from "./data.js";
import { slug, pagerHtml } from "./router.js";
import { mountPlay } from "./play.js";
import { vocabLengthPlotHtml } from "./studies_audit.js";
import { remarkableHtml, bindRemarkable } from "./remarkable.js";

/* The launch video, as files of the site itself (site/media). The 4K copy (HEVC) first, with its full codec
 * label so that a browser can answer for it. A browser that cannot play HEVC takes the 1080p copy (H.264). */
const VIDEO = {
  poster: "media/launch.poster.jpg",
  sources: [
    { src: "media/launch.330s.4k.hevc.mp4", type: 'video/mp4; codecs="hvc1.1.6.L150.B0"' },
    { src: "media/launch.330s.1080p.h264.mp4", type: 'video/mp4; codecs="avc1.640028"' },
  ],
};

/* Scenes of the video that play in the page. A game comes first; the rules are the last of them. */
const KIT_SCENES = [
  { file: "empathy.html", name: "Empathy", sub: "Single word, 25 words max (33-word list)" },
  { file: "q_plato.html", name: "Plato / Einstein", sub: "Nested statement, 50 words" },
  { file: "q_threebody.html", name: "Three-Body", sub: "20 bear words (unkeyed)" },
  { file: "q_curie.html", name: "Marie Curie", sub: "Gen-Z slang, 33 entries" },
  { file: "q_humans.html", name: "Five Words", sub: "Only apple, brain, can, fuck, plus" },
  { file: "rules.html", name: "The rules", sub: "How one round of Person-Do-Thing works" },
];

const LIMITATIONS = [
  ["Arbitrary, one-shot secrets (plus a 24-secret random check)",
   "The 45 benchmark secrets were written in a proposal rather than sampled at random. To test whether secret choice drove the GPT-6.2 regressions, Test B drew 24 fresh random secrets (1,536 graded readings): both Astra and Sol writer gaps held."],
  ["Prompt templates strongly influence performance",
   "Small wording changes shift performance substantially — naming excluded common words cut off-list struck words from 25% to 14% on matched pairs. Every exact sent prompt is inspectable with color-coded template-vs-insertion diffs in Games."],
  ["No human baseline has been measured yet",
   "No person was tested as a reader or grader under benchmark conditions. Published human-vs-model studies on related restricted-channel games point both ways. Play a couple rounds above to test yourself."],
  ["Anthropic content-filter refusals & single judge",
   "Provider content filters stopped almost exclusively Anthropic models (treated as missing or scored zero in sensitivity checks). Claude Opus 5.5 graded non-exact answers; two blind re-grades matched 80%–83% of 400 grades exactly."],
  ["Exact strings travel as codes, not meaning",
   "Literal recoveries of the 16-digit string used forbidden digit codes; exact strings are kept out of every claim about semantic transfer. Readers also receive the answer-type hint (word, statement, list count, or string)."],
];

/* A section's caption. The rule above it ends the section before, the rule under it opens this one.
 * No numbers here: the rail on the left carries the numbering. */
function stepCap(title) {
  return `<h2 class="step-cap">${esc(title)}</h2>`;
}

export function renderStart(root, { core, store, route, avatar, openKeyDialog }) {
  const f = (core && core.facts) || {};
  const models = (core && core.ratings && core.ratings.models) || [];
  let headlineMode = "top";
  const labColor = (lab) => `var(--lab-${lab}, var(--accent))`;

  function leaderRowsHtml() {
    const sorted = models.slice().sort((a, b) => (a[headlineMode]?.rank ?? 99) - (b[headlineMode]?.rank ?? 99)).slice(0, 5);
    const lo = 95, hi = 150;
    const pos = (v) => Math.max(0, Math.min(100, ((v - lo) / (hi - lo)) * 100));
    return sorted.map((m) => {
      const b = m[headlineMode];
      if (!b) return "";
      const ci = (headlineMode === "top" && b.widened) ? b.widened : [b.both[1], b.both[2]];
      const mark = headlineMode === "top" && b.flagged_cells ? " ‡" : "";
      return `<a class="leader" href="#ratings-${slug(m.id)}">
        <span class="rk">${esc(String(b.tie || b.rank).replace("-", "–"))}</span>
        <span class="nm">${avatar(m.lab, 2.7)} <b>${esc(m.name)}${mark}</b> ${headlineMode === "top" ? `<span class="at">${esc(m.top_setting || "")}</span>` : ""}</span>
        <span class="track">
          ${ci[0] != null ? `<span class="ci" style="background:${labColor(m.lab)};left:${pos(ci[0])}%;width:${Math.max(1, pos(ci[1]) - pos(ci[0]))}%"></span>` : ""}
          <span class="dot" style="background:${labColor(m.lab)};left:${pos(b.both[0])}%"></span>
        </span>
        <span class="v">${fmt(b.both[0])}</span>
      </a>`;
    }).join("");
  }
  const anyFlagged = models.some((m) => m.top && m.top.flagged_cells);

  const eqElo = renderMath(
    String.raw`\log_{10}\!\left(\frac{\mu_r}{1 - \mu_r}\right) = \frac{W(i,a,k) + R(j,b,k) - 200 - q_k - v_l}{40}`,
    true,
    "log10(mu / (1 - mu)) = (W(i,a,k) + R(j,b,k) - 200 - q_k - v_l) / 40"
  );
  const mv = (name) => renderMath(name, false, name);      // a variable of the formula, set as the formula sets it
  const eqDecode = renderMath(
    String.raw`D_{\text{decode}} = 200 + q_k + v_l - W(i,a,k)`,
    false,
    "D_decode = 200 + q_k + v_l - W(i,a,k)"
  );

  /* The setup picture's parts. A character of the video at rest, without a size of its own: the picture's CSS sets
   * one cell size for all of them. Where the kit's characters are not loaded, the site's own stand-in is used. */
  const kitCast = typeof customElements !== "undefined" && customElements.get("ust-avatar");
  const KIT_OF = { anthropic: "claude", openai: "gpt", google: "gemini", "x-ai": "grok", moonshotai: "kimi" };      // a lab's character in the kit
  const figure = (who) => (kitCast
    ? `<ust-avatar who="${who}" pose="idle" aria-hidden="true"></ust-avatar>`
    : avatar(Object.keys(KIT_OF).find((lab) => KIT_OF[lab] === who) || who, 6));
  /* An arrow of the picture with the file that travels along it: its mail and its name. */
  const way = (n, kind) => `<div class="way w${n}"><span class="lab">${mailIcon(kind)}<span class="name">${kind}.txt</span></span><i class="arrow"><i class="shaft"></i><i class="head"></i></i></div>`;

  const plots = (core && core.exposition_plots) || {};

  /* ---------- Erase the words: one message, and its recorded readings at each share of words erased
   * (the owner, 8 December 2026: "you need to show a decoding here", then "when you show erasures, you show THE
   * DECODINGS AND BY WHO!!").
   * The picture is the video's own (the launch kit, assets/js/t2_erase.js, its second shot): the curve, and beside
   * it the message exactly as the reader received it, the reader's character with its name and effort, its guess
   * as guess.txt and the judge's stamp. The files, the reader and the stamp are the site's shared reading parts
   * (data.js: fileBoxHtml, avatarFor, stampHtml). The slider is the curve's own x axis.
   * Nothing is made up or blanked in the page. core.json carries, for each share, the reading that
   * tools/build_site_charts.py took by the rule in `reading_rule` (the first recorded one of this message, whatever
   * its outcome), and the counts: `cells` pools the three statements, `secret_cells` is this statement alone,
   * `message_cells` this message alone. */
  const E = plots.erasure;
  const eraseReady = !!(E && Array.isArray(E.levels) && Array.isArray(E.cells) && Array.isArray(E.secret_cells)
    && Array.isArray(E.readings) && E.readings.length === E.levels.length
    && E.readings.every((r, i) => Number(r.mask_level) === Number(E.levels[i])));
  const shareOf = (cell) => (cell && cell[1] ? cell[0] / cell[1] : 0);
  const gradeText = (v) => (Number.isInteger(Number(v)) ? String(Number(v)) : Number(v).toFixed(1));
  /* Every recorded reading of the message at one share (core.json, exposition_plots.erasure.draws), in the order of
   * the study's records; the first is the one the block opens on. The owner, 8 December 2026: "there shshould be
   * the messages, clickable, and a "see next, i / 5?" button. no need for the judge here." */
  const drawsAt = (i) => (Array.isArray(E.draws) && Array.isArray(E.draws[i]) && E.draws[i].length ? E.draws[i] : [E.readings[i]]);
  /* the readings of this share to choose from, and the button that goes to the next one */
  function eraseStepHtml(i, k = 0) {
    const n = drawsAt(i).length;
    if (n < 2) return "";
    return `<span class="erase-step-lab">Reading</span>
      <span class="erase-picks" role="group" aria-label="Reading">${drawsAt(i).map((_, j) => `<button type="button" data-er-draw="${j}" aria-pressed="${j === k}" aria-label="Reading ${j + 1} of ${n}">${j + 1}</button>`).join("")}</span>
      <button type="button" class="erase-next" data-er-next>See next <span>${k + 1} / ${n}</span></button>`;
  }
  /* message.txt as the reader received it: who wrote it, and how many of its words were erased */
  function eraseMessageHtml(i, k = 0) {
    const r = drawsAt(i)[k], wr = E.writer || {};
    const erased = Number(r.blanks) ? `${intFmt(r.blanks)} of ${intFmt(E.clue_words)} words erased` : `${intFmt(E.clue_words)} words, none erased`;
    return fileBoxHtml("message.txt", `<div class="caveman">${renderCleanText(r.clue_delivered)}</div>`,
      { note: `${wr.name ? `written by ${esc(wr.name)}, ` : ""}${erased}` });
  }
  /* the reading: the reader with its guess and the judge's stamp. No judge stands under it. Where a guess has the
   * top grade and still is not counted by the curve, one line says so, since the stamp alone would contradict it. */
  function eraseReadingHtml(i, k = 0) {
    const r = drawsAt(i)[k], name = r.decoder_name || (E.reader && E.reader.name) || "the reader";
    const strict = !r.faithful && Number(r.score) >= 3
      ? `<p class="erase-count">Graded ${gradeText(r.score)} of 3, yet not counted as recovered in full. That count is stricter than the grade: the whole statement, including who believes what, with three reviews in agreement.</p>`
      : "";
    return `<div class="rd-scene">
      <div class="turn left rd-reader">
        <div class="speaker">${avatarFor(r.decoder_model, 5, name) || `<b class="av-name">${esc(name)}</b>`}${r.decoder_effort ? `<span class="effort">${esc(r.decoder_effort)} effort</span>` : ""}</div>
        <div class="rd-files">${fileBoxHtml("guess.txt", `<div class="say">${esc(r.guess || "no guess")}</div>`, { cls: "stamped", after: stampHtml(r.score) })}</div>
      </div>
    </div>${strict}`;
  }
  const countText = (cell) => `${intFmt(cell[0])} of ${intFmt(cell[1])}`;
  const START_AT = 50;      // the share the block opens at: half the words

  function eraseHtml() {
    if (!E) return "";
    const head = `<h3>Erase the words and recovery drops to zero</h3>`;
    if (!eraseReady) return `<div class="card" id="erasure-preview">${head}<p class="err">The recorded readings for this picture are missing from this copy of the data (core.json, exposition_plots.erasure.readings).</p></div>`;
    const at = Math.max(0, E.levels.indexOf(START_AT));
    const line = (cells) => E.levels.map((lv, i) => `${lv},${(100 - 100 * shareOf(cells[i])).toFixed(2)}`).join(" ");
    const dots = (cells, cls) => E.levels.map((lv, i) => `<i class="pt ${cls}${i === at ? " on" : ""}" data-i="${i}" style="left:${lv}%;bottom:${(100 * shareOf(cells[i])).toFixed(2)}%"></i>`).join("");
    /* Each curve's interval is a faint band of its own colour round it (the owner, 8 December 2026: "Add error bards
     * here.", then "can you add a subtle ~hue here? for the error bars? also, do 75%, not 95% intervals."). */
    const band = (cells, cls) => {
      const w = cells.map((c) => wilson(c[0], c[1]));
      if (w.some((x) => !x)) return "";
      const up = E.levels.map((lv, i) => `${lv},${(100 - 100 * w[i][1]).toFixed(2)}`);
      const down = E.levels.map((lv, i) => `${lv},${(100 - 100 * w[i][0]).toFixed(2)}`).reverse();
      return `<polygon class="band ${cls}" points="${up.concat(down).join(" ")}"/>`;
    };
    const told =`Share of readings that recovered the statement in full, by share of words erased. All three statements: ${E.levels.map((lv, i) => `${lv}%, ${countText(E.cells[i])}`).join("; ")}. This statement: ${E.levels.map((lv, i) => `${lv}%, ${countText(E.secret_cells[i])}`).join("; ")}.`;
    return `<div class="card" id="erasure-preview">
        ${head}
        <div class="erase-grid">
          <div class="erase-left">
          ${E.secret ? fileBoxHtml("secret.txt", `<div class="say">${esc(E.secret)}</div>`, { note: "the reader never sees it" }) : ""}
          <figure class="erase-plot">
            <figcaption>Readings that recovered the statement in full</figcaption>
            <div class="erase-chart" id="er-chart" style="--lv:${E.levels[at]}">
              <div class="erase-ya" aria-hidden="true">${[0, 25, 50, 75, 100].map((v) => `<span style="bottom:${v}%">${v}%</span>`).join("")}</div>
              <div class="erase-area" role="img" aria-label="${esc(told)}">
                <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="grid" d="M0 0H100M0 25H100M0 50H100M0 75H100"/>${band(E.cells, "s-all")}${band(E.secret_cells, "s-one")}<polyline class="s-all" points="${line(E.cells)}"/><polyline class="s-one" points="${line(E.secret_cells)}"/></svg>
                <i class="guide"></i>${dots(E.cells, "s-all")}${dots(E.secret_cells, "s-one")}
              </div>
              <input id="er-slider" type="range" min="0" max="${E.levels.length - 1}" step="1" value="${at}" aria-label="Share of words erased" aria-valuetext="${E.levels[at]}% of the words erased">
              <div class="erase-xa" aria-hidden="true">${E.levels.filter((lv) => lv % 20 === 0).map((lv) => `<span style="left:${lv}%">${lv}%</span>`).join("")}</div>
            </div>
            <p class="erase-xt">Words erased. Click a point, or move the handle.</p>
            <ul class="erase-key">
              <li><i class="k s-one"></i><span>This statement: <b id="er-one">${countText(E.secret_cells[at])}</b> readings</span></li>
              <li><i class="k s-all"></i><span>All ${intFmt((E.pooled || {}).statements)} statements of the study together: <b id="er-all">${countText(E.cells[at])}</b> readings</span></li>
              <li><i class="k band"></i><span>Shaded: ${INTERVAL.label} of each share</span></li>
            </ul>
          </figure>
          </div>
          <div class="erase-read">
            <p class="erase-level"><b id="er-pct">${E.levels[at]}%</b> <span>of the words erased</span></p>
            <div class="erase-step" id="er-step">${eraseStepHtml(at)}</div>
            <div id="er-msg">${eraseMessageHtml(at)}</div>
            <div id="er-reading" aria-live="polite">${eraseReadingHtml(at)}</div>
          </div>
        </div>
      </div>`;
  }
  const nModels = intFmt(f.models || models.length);
  const nAudits = f.audit_counts && f.audit_counts.audits;

  const sections = [
    /* The title and the video */
    `<section class="hero" id="top">
      <header class="page-head">
        <h1>Universal Semantic Tunneling</h1>
        <p class="hero-q">Can you understand what the models are saying?</p>
      </header>
      <figure class="video" id="video">
        <video id="launch-video" controls playsinline preload="metadata" poster="${VIDEO.poster}">
          ${VIDEO.sources.map((v) => `<source src="${v.src}" type='${v.type}'>`).join("")}
        </video>
        <figcaption class="cap" id="video-cap" hidden></figcaption>
      </figure>
    </section>`,

    /* The game in one picture: the video's setup picture (the kit's flow map, kit/assets/js/scenes.js), with its
     * part names. Who sends which file to whom: each file's mail rides on its arrow, with the file's name over the
     * shaft. The characters carry no size of their own: the picture gives all of them one cell size (ust.css). */
    `<section class="step first" id="game">
      <figure class="setup" role="img" aria-label="A person gives a secret to a writer. The writer sends a message in the allowed words to the readers. Each reader sends one guess to the judge, who grades it.">
        <div class="flowmap">
          <div class="fig giver">${figure("human")}</div>
          <p class="role giver"><b>Secret</b><span>Plain English. The readers never see it.</span></p>
          ${way(1, "secret")}
          <div class="fig writer">${figure("claude")}</div>
          <p class="role writer"><b>Writer</b><span>May use only the words on the list.</span></p>
          ${way(2, "message")}
          <div class="fig group"><div class="stack">${figure("gpt")}${figure("gemini")}${figure("grok")}${figure("kimi")}</div></div>
          <p class="role group"><b>Readers</b><span>See only the message. One guess each.</span></p>
          ${way(3, "guess")}
          <div class="fig ruler">${figure("judge")}</div>
          <p class="role ruler"><b>Judge</b><span>Grades each guess from 0 to 3.</span></p>
        </div>
      </figure>
      <dl class="kpis">
        <div><dt>Models</dt><dd>${nModels}</dd></div>
        <div><dt>Secrets</dt><dd>${intFmt(f.secrets)}${f.testb_secrets ? ` + ${intFmt(f.testb_secrets)}` : ""}</dd></div>
        <div><dt>Graded readings</dt><dd>${intFmt(f.graded_fitted)}</dd></div>
        <div><dt>Effort settings</dt><dd>low to max</dd></div>
      </dl>
      <details class="more">
        <summary>The rules in full</summary>
        <div class="body"><p>No shared codebook, no back-and-forth, one shot. A program enforces the word list strictly before the reader sees anything, replacing every disallowed word with <code>___</code>. Exact normalized matches score 3 automatically; Claude Opus 5.5 grades everything else from 0 to 3 in half-point steps against fixed secret rubrics.</p></div>
      </details>
    </section>`,

    /* Play */
    `<section class="step" id="play">
      ${stepCap("Play one round")}
      <div id="play-mount"></div>
    </section>`,

    /* 2. What was found */
    `<section class="step" id="found">
      ${stepCap("What gets through")}
      ${remarkableHtml(plots.remarkable)}
      ${eraseHtml()}
    </section>`,

    /* 3. How narrow the channel can get */
    `<section class="step" id="narrow">
      ${stepCap("How narrow the channel can get")}
      ${vocabLengthPlotHtml(plots.vocab_length, { maxW: 1080 })}
    </section>`,

    /* 4. Ratings */
    `<section class="step" id="who">
      ${stepCap("Who plays best")}
      <div class="card">
        <div class="row-actions spread">
          <h3>The five highest-rated models</h3>
          <div class="seg" role="group" aria-label="Headline setting" id="start-hl">
            <button type="button" data-hl="top" aria-pressed="true">Top setting</button>
            <button type="button" data-hl="lh" aria-pressed="false">Low &amp; high</button>
          </div>
        </div>
        <div class="leaders" id="start-leaders">${leaderRowsHtml()}</div>
        <p class="cap">One rating per model, on one scale. 100 is the average of the ${intFmt(f.released_models)} released models at low and high effort, and 40 points multiply the odds by ten. Ties are shown as shared places.${anyFlagged ? " ‡ marks a model whose top setting had some calls cut short. Its card lists them." : ""}</p>
        <details class="more">
          <summary>How the rating is computed</summary>
          <div class="body">
            <p>For reading ${mv("r")} of a message written by model ${mv("i")} at effort ${mv("a")} on secret ${mv("k")} in word list ${mv("l")}, read by model ${mv("j")} at effort ${mv("b")}, let expected normalized grade be ${renderMath(String.raw`y = \text{grade} / 3`, false, "y = grade / 3")}:</p>
            <div class="math-eq">${eqElo}</div>
            <p>Each message carries a shared random effect so re-read clues do not inflate precision. A specific clue's <b>decoding difficulty ELO</b> is ${eqDecode} — the reader ELO needed for 50% expected grade. <a href="#method">Full method and effort analysis &rarr;</a></p>
          </div>
        </details>
      </div>
      <div class="step-more">
        <a class="textlink" href="#ratings">All ${models.length} models &rarr;</a>
        <a class="textlink" href="#map">Correlates map (exploratory) &rarr;</a>
      </div>
    </section>`,

    /* 5. Limits */
    `<section class="step" id="limitations-block">
      ${stepCap("What this benchmark cannot show")}
      <div class="stack">
        ${LIMITATIONS.map(([title, body]) => `<details class="more"><summary>${esc(title)}</summary><div class="body"><p>${esc(body)}</p></div></details>`).join("")}
      </div>
      <div class="step-more">
        <a class="textlink" href="#limitations">${nAudits ? `All ${intFmt(nAudits)} audits and the known issues` : "All audits and the known issues"} &rarr;</a>
      </div>
    </section>`,

    /* 6. Games */
    `<section class="step" id="deeper">
      ${stepCap("Every message, guess and grade")}
      <p class="lede">Every game can be opened with its exact prompts, the reasoning and the rubric.</p>
      <div class="step-more">
        <a class="textlink" href="#games">Open the games &rarr;</a>
        <a class="textlink" href="#difficulty">The secrets, from hardest to easiest &rarr;</a>
        <a class="textlink" href="#models">One model's games &rarr;</a>
      </div>
      <div class="card" id="scenes">
        <h3>Scenes of the video, playable here</h3>
        ${sceneHtml({ id: "kit-scene", file: KIT_SCENES[0].file, title: KIT_SCENES[0].name, castHtml: `${avatar("anthropic", 6)}${avatar("openai", 5)}${avatar("google", 5)}${avatar("x-ai", 5)}${avatar("moonshotai", 5)}${avatar("judge", 5.4)}` })}
        <ul class="ch-list" id="kit-chs">
          ${KIT_SCENES.map((sc, i) => `<li><button type="button" data-si="${i}" aria-current="${i === 0}">${esc(sc.name)}</button></li>`).join("")}
        </ul>
        <p class="cap" id="kit-cap">${esc(KIT_SCENES[0].sub)}</p>
      </div>
    </section>`,

    /* 7. Method */
    `<section class="step" id="how">
      ${stepCap("How it is measured")}
      <p class="lede">How a grade becomes a rating, and what effort does.</p>
      <div class="step-more">
        <a class="textlink" href="#method">The method &rarr;</a>
        <a class="textlink" href="https://github.com/nelionel/universal-semantic-tunneling" target="_blank" rel="noopener">The code, the data and the audit files on GitHub &rarr;</a>
      </div>
    </section>`,

    pagerHtml("start"),
  ];

  root.innerHTML = `<div class="view story">${sections.filter(Boolean).join("")}</div>`;

  mountPlay(root.querySelector("#play-mount"), {
    core, store, sharePayload: route.sharePayload, openKeyDialog, avatar,
  });

  // The launch video has no caption (the owner, 8 December 2026, on "The launch video (5:30), with sound.": "remove
  // this, USELESS."). The line under it appears only to say plainly that the file is missing or cannot be played.
  const video = root.querySelector("#launch-video");
  const vcap = root.querySelector("#video-cap");
  if (video && vcap) {
    const lastSource = video.querySelector("source:last-of-type");
    // No source could be played: say whether the file is absent or this browser cannot decode it.
    if (lastSource) lastSource.addEventListener("error", async () => {
      let there = false;
      try {
        const stop = new AbortController();                        // only the answer's first line is needed
        const res = await fetch(lastSource.getAttribute("src"), { headers: { Range: "bytes=0-0" }, signal: stop.signal });
        there = res.ok;
        stop.abort();
      } catch { there = false; }
      vcap.hidden = false;
      vcap.innerHTML = there
        ? `<span class="err">This browser cannot play the video file (HEVC or H.264 video in an MP4 file).</span>`
        : `<span class="err">The video file is missing from this copy of the site.</span>`;
    });
  }

  // The kit's scenes load, with their sound, only when the visitor clicks one.
  bindScenes(root);
  bindRemarkable(root, plots.remarkable);
  const sceneFig = root.querySelector("#kit-scene");
  const cap = root.querySelector("#kit-cap");
  root.querySelectorAll("#kit-chs button").forEach((b) => b.addEventListener("click", () => {
    const sc = KIT_SCENES[Number(b.dataset.si)];
    if (!sc || !sceneFig) return;
    playScene(sceneFig, sc.file, sc.name);
    if (cap) cap.textContent = sc.sub;
    root.querySelectorAll("#kit-chs button").forEach((x) => x.setAttribute("aria-current", String(x === b)));
  }));

  root.querySelectorAll("#start-hl button").forEach((b) => {
    b.addEventListener("click", () => {
      headlineMode = b.dataset.hl;
      root.querySelectorAll("#start-hl button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      root.querySelector("#start-leaders").innerHTML = leaderRowsHtml();
    });
  });

  // The erasure block. The slider is the curve's x axis; a click on a point, or anywhere in the plot, goes to the
  // nearest share (the owner, 8 December 2026: "it would be useful if one could see multiple options by cliking on
  // one of those, as opposed to dragging the cursor only"), and a second click on the share that is shown goes to its
  // next reading. Under the share stand its recorded readings to choose from, and "See next". Everything shown comes
  // from core.json.
  const slider = root.querySelector("#er-slider");
  if (eraseReady && slider) {
    const block = root.querySelector("#erasure-preview");
    const area = block.querySelector(".erase-area");
    const shareNow = () => Math.max(0, Math.min(E.levels.length - 1, Number(slider.value) || 0));
    let draw = 0;      // which reading of the share is shown
    const showReading = (focus) => {
      const i = shareNow();
      draw = Math.max(0, Math.min(drawsAt(i).length - 1, draw));
      block.querySelector("#er-step").innerHTML = eraseStepHtml(i, draw);
      block.querySelector("#er-msg").innerHTML = eraseMessageHtml(i, draw);
      block.querySelector("#er-reading").innerHTML = eraseReadingHtml(i, draw);
      const el = focus && block.querySelector(focus);      // the button that was pressed has been drawn again
      if (el) el.focus({ preventScroll: true });
    };
    const showShare = () => {
      const i = shareNow(), lv = E.levels[i];
      block.querySelector("#er-chart").style.setProperty("--lv", lv);
      block.querySelectorAll(".erase-area .pt").forEach((p) => p.classList.toggle("on", Number(p.dataset.i) === i));
      slider.setAttribute("aria-valuetext", `${lv}% of the words erased`);
      block.querySelector("#er-pct").textContent = `${lv}%`;
      block.querySelector("#er-one").textContent = countText(E.secret_cells[i]);
      block.querySelector("#er-all").textContent = countText(E.cells[i]);
      draw = 0;
      showReading();
    };
    slider.addEventListener("input", showShare);
    area.addEventListener("click", (ev) => {
      const pt = ev.target.closest(".pt");
      let i = pt ? Number(pt.dataset.i) : -1;
      if (i < 0) {
        const box = area.getBoundingClientRect();
        const x = box.width ? (100 * (ev.clientX - box.left)) / box.width : 0;
        i = E.levels.reduce((best, lv, k) => (Math.abs(lv - x) < Math.abs(E.levels[best] - x) ? k : best), 0);
      }
      if (i === shareNow()) { draw = (draw + 1) % drawsAt(i).length; showReading(); return; }
      slider.value = String(i);
      showShare();
    });
    block.querySelector("#er-step").addEventListener("click", (ev) => {
      const pick = ev.target.closest("[data-er-draw]");
      if (pick) { draw = Number(pick.dataset.erDraw) || 0; showReading(`[data-er-draw="${draw}"]`); return; }
      if (ev.target.closest("[data-er-next]")) { draw = (draw + 1) % drawsAt(shareNow()).length; showReading("[data-er-next]"); }
    });
  }

  if (route.anchor === "play") {
    const el = root.querySelector("#play");
    if (el) el.scrollIntoView({ behavior: "auto", block: "start" });
  }
}
