/* What we found, as five plots. The numbers are site/data/charts.json, written by tools/build_site_charts.py from the
   repository's data, so the page cannot show a number the repository does not hold. Hover or tap a mark for its count. */
const esc = (v) => String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const pct = (a, b) => (b ? Math.round((100 * a) / b) : 0);
const AVATAR = { anthropic: 'claude', openai: 'gpt', google: 'gemini', 'x-ai': 'grok', moonshotai: 'kimi' };
const SERIES = ['#2a78d6', '#eb6834', '#1baf7a', '#6250d6'];      /* checked with the dataviz palette validator; every line also has its name beside it */

let tip = null;
function tipOn(root) {
  tip = document.createElement('div'); tip.className = 'tip'; tip.hidden = true; document.body.appendChild(tip);
  const show = (ev) => {
    const t = ev.target.closest && ev.target.closest('[data-tip]');
    if (!t) { tip.hidden = true; return; }
    tip.textContent = t.dataset.tip; tip.hidden = false;
    const x = Math.min(window.innerWidth - tip.offsetWidth - 10, ev.clientX + 14), y = ev.clientY - tip.offsetHeight - 12;
    tip.style.left = Math.max(8, x) + 'px'; tip.style.top = (y < 8 ? ev.clientY + 18 : y) + 'px';
  };
  root.addEventListener('pointermove', show); root.addEventListener('pointerdown', show);
  root.addEventListener('pointerleave', () => { tip.hidden = true; });
}
function block(root, title, sub) {
  const d = document.createElement('div'); d.className = 'chart';
  d.innerHTML = `<h3>${esc(title)}</h3>${sub ? `<p class="chart-sub">${esc(sub)}</p>` : ''}<div class="body"></div>`;
  root.appendChild(d); return d.querySelector('.body');
}

/* 1. across labs, by kind of secret */
function families(root, d) {
  const el = block(root, `A model from another lab gets the secret right ${pct(d.all[0], d.all[1])} times in 100.`,
    `${d.models} models, the 33-word list, low effort. A refusal counts as a miss. By kind of secret:`);
  el.innerHTML = `<div class="bars">${d.rows.map((r) => {
    const [a, b] = r.cell, p = pct(a, b);
    return `<div class="bar-row" data-tip="${a} of ${b} games"><div class="bar-label"><b>${esc(r.label)}</b><span>${esc(r.example)}</span></div>
      <div class="bar-track"><div class="bar-fill" style="width:${p}%"></div><span class="bar-num">${p}%</span></div></div>`;
  }).join('')}</div>`;
}

/* 2. erase the words: a slider over a real message, with the measured recovery at each level */
function erasure(root, d) {
  const el = block(root, 'Erase the words and nothing gets through.');
  const words = d.message.match(/[a-z]+/gi) || [], types = [...new Set(words.map((w) => w.toLowerCase()))];
  /* a fixed order in which word types are erased, so the same level always shows the same message */
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const order = types.map((t) => [rnd(), t]).sort((a, b) => a[0] - b[0]).map((x) => x[1]);
  const gone = (level) => { const out = new Set(); let n = 0; for (const t of order) { if (n >= (level / 100) * words.length - 1e-9) break; out.add(t); n += words.filter((w) => w.toLowerCase() === t).length; } return out; };
  el.innerHTML = `<div class="erase"><div class="file"><div class="file-bar"><span class="env"></span>message.txt</div><div class="file-body" id="er-msg"></div></div>
    <div class="erase-side"><label class="erase-label" for="er-range">Words erased: <b id="er-pct"></b></label>
    <input id="er-range" type="range" min="0" max="100" step="10" value="0" aria-label="Share of words erased">
    <p class="readout" id="er-out"></p><svg id="er-curve" viewBox="0 0 320 158" aria-hidden="true"></svg></div></div>`;
  const msg = el.querySelector('#er-msg'), out = el.querySelector('#er-out'), range = el.querySelector('#er-range'), curve = el.querySelector('#er-curve');
  const X = (i) => 14 + (i * 292) / (d.levels.length - 1), Y = (p) => 136 - p * 1.22;
  const draw = () => {
    const level = Number(range.value), i = d.levels.indexOf(level), [a, b] = d.cells[i], off = gone(level);
    msg.innerHTML = esc(d.message).replace(/[a-z]+/gi, (w) => (off.has(w.toLowerCase()) ? '<span class="blank">___</span>' : w));
    el.querySelector('#er-pct').textContent = level + '%';
    out.innerHTML = `The reader got the secret in <b>${a} of ${b}</b> tries.`;
    const pts = d.cells.map(([x, n], k) => [X(k), Y(pct(x, n))]);
    curve.innerHTML = `<line x1="14" y1="136" x2="306" y2="136" stroke="#1c1c1c" stroke-width="1.5"/>
      <text x="14" y="153" font-size="12">nothing erased</text><text x="306" y="153" font-size="12" text-anchor="end">everything erased</text>
      <polyline fill="none" stroke="#064d49" stroke-width="3" stroke-linejoin="round" points="${pts.map((p) => p.join(',')).join(' ')}"/>
      ${pts.map((p, k) => `<circle cx="${p[0]}" cy="${p[1]}" r="${k === i ? 9 : 5}" fill="${k === i ? '#d9480f' : '#064d49'}" stroke="#fff" stroke-width="2"/>`).join('')}`;
  };
  range.oninput = draw; draw();
}

/* 3. the stranger the list, the longer the message */
function lengths(root, d) {
  const el = block(root, 'The stranger the word list, the longer the message has to be.', 'How often a model from another lab read a whole statement correctly.');
  const draw = () => {
    const W = Math.max(320, el.clientWidth), narrow = W < 700, H = narrow ? 380 : 430, L = 62, R = narrow ? 16 : 190, T = 16, B = narrow ? 96 : 66;
    const x = (i) => L + (i * (W - L - R)) / (d.bins.length - 1), y = (p) => T + ((100 - p) * (H - T - B)) / 100;
    let s = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Share of whole statements read correctly, by word list and message length">`;
    [0, 50, 100].forEach((p) => { s += `<line x1="${L}" x2="${W - R}" y1="${y(p)}" y2="${y(p)}" stroke="#cfcfc9" stroke-width="1"/><text x="${L - 10}" y="${y(p) + 6}" text-anchor="end">${p}%</text>`; });
    d.bins.forEach((b, i) => {
      s += narrow ? `<text transform="translate(${x(i) + 5},${H - B + 18}) rotate(-38)" text-anchor="end">${esc(b)}</text>` : `<text x="${x(i)}" y="${H - B + 28}" text-anchor="middle">${esc(b)}</text>`;
    });
    s += `<text x="${(L + W - R) / 2}" y="${H - 6}" text-anchor="middle">words in the message</text>`;
    const ends = [];
    d.series.forEach((ser, k) => {
      const pts = ser.cells.map(([a, b], i) => [x(i), y(pct(a, b))]);
      s += `<polyline fill="none" stroke="${SERIES[k]}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round" points="${pts.map((p) => p.join(',')).join(' ')}"/>`;
      ser.cells.forEach(([a, b], i) => { s += `<circle cx="${pts[i][0]}" cy="${pts[i][1]}" r="8" fill="${SERIES[k]}" stroke="#fff" stroke-width="2" data-tip="${esc(ser.label)}, ${esc(d.bins[i])} words: ${a} of ${b} readings right"/>`; });
      ends.push([pts[pts.length - 1][1], k]);
    });
    if (!narrow) {      /* names at the line ends, nudged apart so that none sits on another */
      ends.sort((a, b) => a[0] - b[0]);
      for (let i = 1; i < ends.length; i++) if (ends[i][0] - ends[i - 1][0] < 28) ends[i][0] = ends[i - 1][0] + 28;
      ends.forEach(([yy, k]) => { s += `<line x1="${W - R + 14}" x2="${W - R + 32}" y1="${yy}" y2="${yy}" stroke="${SERIES[k]}" stroke-width="3.5"/><text x="${W - R + 40}" y="${yy + 6}">${esc(d.series[k].label)}</text>`; });
    }
    s += '</svg>';
    if (narrow) s = `<div class="legend">${d.series.map((ser, k) => `<span><i style="background:${SERIES[k]}"></i>${esc(ser.label)}</span>`).join('')}</div>` + s;
    el.innerHTML = s;
  };
  draw(); window.addEventListener('resize', draw);
}

/* 4. every model: one rating, on one scale, with ties shown as ties. How hard a model was asked to think is not part
   of it (chart 5). The rating, its tie groups and the limits under it are data/analysis/robust/ (tools/robust_tables.py) */
function ratings(root, d) {
  const el = block(root, 'Every model, one rating.', 'Further right is better. Models in one shaded group are tied: the games do not separate them. Effort is counted apart, below.');
  const all = d.models.flatMap((m) => [m.writer[0], m.reader[0]]);
  const lo = Math.floor(Math.min(...all) / 10) * 10, hi = Math.ceil(Math.max(...all) / 10) * 10, pos = (v) => ((v - lo) / (hi - lo)) * 100;
  const ticks = []; for (let v = lo; v <= hi; v += 20) ticks.push(v);
  const groups = [...new Set(d.models.map((m) => m.tie))];
  const shade = (m) => (groups.indexOf(m.tie) % 2 ? '' : ' style="background:rgba(6,77,73,0.06)"');
  const span = (m) => (m.ci && m.ci[0] != null ? ` (${m.ci[0]} to ${m.ci[1]})` : '');
  const first = (m) => (m.first ? `; first in ${Math.round(100 * m.first)}% of refits` : '');
  const tie = (m) => (m.tie.includes('-') ? `tied for places ${m.tie.replace('-', ' to ')}` : `place ${m.tie}`);
  el.innerHTML = `<div class="legend"><span><i class="dot fill"></i>writing the message</span><span><i class="dot ring"></i>reading it</span></div>
    <div class="scale"><div class="scale-row axis"><div class="scale-name"></div><div class="scale-track">${ticks.map((v) => `<span class="tick" style="left:${pos(v)}%">${v}</span>`).join('')}</div><div class="scale-num"></div></div>
    ${d.models.map((m) => `<div class="scale-row"${shade(m)}><div class="scale-name"><span class="tie" data-tip="${esc(m.name)}: ${esc(tie(m))}">${esc(m.tie)}</span> <ust-avatar who="${AVATAR[m.lab] || 'gpt'}" unit="3"></ust-avatar><b>${esc(m.name)}</b></div>
      <div class="scale-track">${ticks.map((v) => `<i class="grid" style="left:${pos(v)}%"></i>`).join('')}
        <i class="dot ring" style="left:${pos(m.reader[0])}%" data-tip="${esc(m.name)} reading: ${m.reader[0]} (${m.reader[1]} to ${m.reader[2]}), ${m.reader[3]} games"></i>
        <i class="dot fill" style="left:${pos(m.writer[0])}%" data-tip="${esc(m.name)} writing: ${m.writer[0]} (${m.writer[1]} to ${m.writer[2]}), ${m.writer[3]} games"></i></div>
      <div class="scale-num" data-tip="${esc(m.name)}: the mean of its writing and reading ratings${esc(span(m))}, ${esc(tie(m))}${esc(first(m))}">${Math.round(m.rating)}</div></div>`).join('')}</div>
    <p class="chart-note">100 is the average model of November. Forty points to the right means ten times the odds of a right answer.</p>
    ${d.limits ? `<p class="chart-note">What this rating cannot show:</p><ul class="chart-note">${d.limits.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}`;
}

/* 5. what moves the needle */
function effects(root, d) {
  const el = block(root, 'Asking for more thinking helps. Sharing a lab barely does.');
  const span = Math.max(...d.effects.map((e) => Math.max(Math.abs(e.value), Math.abs(e.to ?? 0)))) * 1.45;
  const sign = (v) => (v > 0 ? '+' : '−') + Math.abs(v).toFixed(0);
  /* a row is one number, or two when two ways of measuring the same thing disagree: the bar is solid up to the smaller, pale up to the larger */
  el.innerHTML = `<div class="effects">${d.effects.map((e) => {
    const neg = e.value < 0, a = Math.abs(e.value), b = Math.abs(e.to ?? e.value);
    const w = (Math.min(a, b) / span) * 50, w2 = (Math.max(a, b) / span) * 50, side = neg ? 'right' : 'left';
    const txt = e.to == null || sign(e.to) === sign(e.value) ? sign(e.value) : `${sign(e.value)} to ${sign(e.to)}`;
    const tip = e.tip || `${e.label}: ${e.value > 0 ? '+' : ''}${e.value.toFixed(1)} points${e.ci ? ` (${e.ci[0].toFixed(1)} to ${e.ci[1].toFixed(1)})` : ''}`;
    return `<div class="fx-row" data-tip="${esc(tip)}">
      <div class="fx-label">${esc(e.label)}</div><div class="fx-track"><i class="zero"></i>
      ${w2 > w ? `<div class="fx-bar soft${neg ? ' neg' : ''}" style="${side}:50%;width:${w2}%"></div>` : ''}
      <div class="fx-bar${neg ? ' neg' : ''}" style="${side}:50%;width:${w}%"></div>
      <span class="fx-num" style="${side}:calc(50% + ${w2}% + 10px)">${txt}</span></div></div>`;
  }).join('')}</div><p class="chart-note">${esc(d.effects_note || 'Points on the same scale as the chart above.')}</p>`;
}

export async function drawCharts(root) {
  const d = await (await fetch('data/charts.json')).json();
  root.textContent = '';
  tipOn(root);
  families(root, d.families);
  erasure(root, d.erasure);
  lengths(root, d.length);
  if (d.ratings) { ratings(root, d.ratings); effects(root, d.ratings); }
  const end = document.createElement('div'); end.className = 'chart closing';
  end.innerHTML = `<h3>No person has been tested yet. Can you read what the models read?</h3><a class="button" href="#play">Guess a secret</a>`;
  root.appendChild(end);
  if (d.audit) {
    const own = document.createElement('div'); own.className = 'chart closing';
    own.innerHTML = `<h3>We attacked our own first draft before publishing.</h3><p>The audit found ${d.audit.critical} critical and ${d.audit.major} major problems. <a href="https://github.com/nelionel/universal-semantic-tunneling/blob/main/KNOWN_ISSUES.md">Read what that leaves standing</a>.</p>`;
    root.appendChild(own);
  }
}
