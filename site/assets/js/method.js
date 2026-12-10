/* Method: the judge, the rating model with its known limits, and why the November effort comparison is marked broken. */
import { esc, renderMath, pageHead } from "./data.js";
import { pagerHtml } from "./router.js";

export function renderMethod(root, { core }) {
  const eqMean = renderMath(
    String.raw`\log_{10}\!\left(\frac{\mu_r}{1 - \mu_r}\right) = \frac{W(i,a,k) + R(j,b,k) - 200 - q_k - v_l}{40}`,
    true,
    "log10(mu / (1 - mu)) = (W(i,a,k) + R(j,b,k) - 200 - q_k - v_l) / 40"
  );
  const eqW = renderMath(
    String.raw`W(i,a,k) = 100 + e_i + \alpha_a + u_{i,a} + s_{i,k}`,
    true,
    "W(i,a,k) = 100 + e_i + alpha_a + u_(i,a) + s_(i,k)"
  );
  const eqR = renderMath(
    String.raw`R(j,b,k) = 100 + d_j + \beta_b + w_{j,b} + t_{j,k}`,
    true,
    "R(j,b,k) = 100 + d_j + beta_b + w_(j,b) + t_(j,k)"
  );
  const eqDecode = renderMath(
    String.raw`D_{\text{decode}}(g) = 200 + q_k + v_l - W(i,a,k)`,
    true,
    "D_decode(g) = 200 + q_k + v_l - W(i,a,k)"
  );

  const broken = core && core.effort && core.effort.broken_effort;
  const limits = (core && core.ratings && core.ratings.limits) || [];
  root.innerHTML = `<div class="view d-view">
    ${pageHead("Method", "How it is measured", "The judge, the rating model, its known limits, and why the November effort chart is marked broken.")}

    <section class="card lead">
      <h3>1. Judge &amp; exact-match shortcut</h3>
      <p>Every guess is first normalized (lowercased, outer punctuation and leading articles stripped). Matches against the secret or its 3-point rubric examples receive <b>3 / 3</b> automatically. All other guesses are scored by <b>Claude Opus 5.5</b> (high effort) on the scale 0, 0.5, 1, 1.5, 2, 2.5, 3 using fixed anchor examples; the reader's written explanation is <b>not</b> passed to the judge.</p>
    </section>

    <section class="card lead">
      <h3>2. Robust one-scale ELO estimator</h3>
      <p>Let ${renderMath(String.raw`y_r = \text{grade} / 3`, false, "y_r = grade / 3")} for reading <i>r</i> of message <i>g</i> written by model <i>i</i> at effort <i>a</i> on secret <i>k</i> in word list <i>l</i>, decoded by model <i>j</i> at effort <i>b</i>:</p>
      <div class="math-eq">${eqMean}</div>
      <div class="math-eq">${eqW}${eqR}</div>
      <p>A message-level random effect absorbs repeated readings of the same clue so heavily re-read messages cannot dominate the fit. Uncertainty intervals come from 100 bootstrap refits resampling secrets (widened where output-limit cuts occur). For Play mode, a clue's decoding difficulty ELO is:</p>
      <div class="math-eq">${eqDecode}</div>
    </section>

    ${limits.length ? `
      <section class="card lead">
        <h3>3. Known limits of the rating model</h3>
        <ul>${limits.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
      </section>
    ` : ""}

    ${broken ? `
      <section class="banner-red">
        <h3><span class="broken-mark">${esc(broken.status || "Broken")}:</span> ${esc(String(broken.label || "November effort comparison").replace(/\s*\(Broken\)\s*$/, ""))}</h3>
        <p>${esc(broken.summary || "")}</p>
      </section>
    ` : ""}

    ${pagerHtml("method")}
  </div>`;
}
