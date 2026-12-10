/* Ratings: the ranking (one rating per model, at its top setting), the card of the selected model beside it
 * (under its row on a narrow window), the exploratory map against outside indexes, the common effort gains as
 * points with their intervals, and the red Broken banner for the November effort comparison.
 *
 * The map (the owner, 8 December: "show top settings only", "reasoning effort is not displayed well", then, on a
 * version with numbered points: "this is very, very confusing"): one point per model at its top setting, drawn as the
 * launch kit's rating figure, a row of measures for each axis, and a row that shows every effort. See MEASURES.
 */
import {
  esc, fmt, intFmt, pct, refusalBand, prettyModelName,
  EFFORT_ORDER, LAB_ORDER, LAB_NAMES, ENABLE_EXTERNAL_CORRELATES,
  pageHead, isNarrow, chartW, intervalChartSvg, legendHtml, wilson, INTERVAL,
} from "./data.js";
import { slug, pagerHtml } from "./router.js";

const AXES = [
  ["eci", "Epoch ECI"],
  ["ncri", "NCRI (mixed sources)"],
  ["rating", "PELO"],
  ["writer", "Encoder ELO"],
  ["reader", "Decoder ELO"],
  ["nocot", "METR no-CoT (min)"],
];

/* The map's measures. The owner, 8 December 2026, first on two menus that offered every pair of measures and a plot
 * of numbered points ("this is very, very confusing"), then on the three named views that replaced them ("Against
 * Epoch's index", "Against the no-reasoning index", "Writer against reader"): "have a very clear "X axis and Y axis"
 * two rows here, were Encoder ELO, Decoder ELO, PELO are the options, and ther eis a button for display at differnt
 * reasonign". So each axis has a row of measures: Encoder ELO (the writer's rating), Decoder ELO (the reader's),
 * PELO (their mean, the one overall rating), and the two outside indexes, which stay exploratory. A third row shows each model at every
 * effort it was rated at. The plot is the launch kit's rating figure (ust-launch-kit, assets/js/t2_figs.js): every
 * model its own symbol, an interval through every point on both axes, r written in the plot. */
const MEASURES = [
  { id: "rating", pick: "PELO", name: "PELO", t: "PELO", int: "95% interval, PELO" },
  { id: "writer", pick: "Encoder ELO", name: "Encoder ELO (as writer)", t: "Encoder ELO", int: "95% interval, Encoder ELO" },
  { id: "reader", pick: "Decoder ELO", name: "Decoder ELO (as reader)", t: "Decoder ELO", int: "95% interval, Decoder ELO" },
  { id: "eci", pick: "Epoch ECI", name: "Epoch Capabilities Index (ECI)", t: "Epoch's Capabilities Index", int: "90% interval, Epoch's index", outside: true },
  { id: "ncri", pick: "NCRI", name: "No-Chain-of-Thought Reasoning Index (NCRI)", t: "the No-Chain-of-Thought Reasoning Index", int: "95% interval, NCRI", outside: true },
];
const ROLE_OF = { rating: "both", writer: "writer", reader: "reader" };
const upFirst = (str) => str.charAt(0).toUpperCase() + str.slice(1);

/* The research dashboard's symbols, as the launch kit draws them: every shape fills the same box of about 15 units. */
const SYMBOLS = ["star", "square", "diamond", "up", "down", "circle", "plus", "cross"];
function symbolSvg(shape, hollow, color, x, y, k = 1) {
  const st = `style="fill:${hollow ? "var(--paper)" : color};stroke:${hollow ? color : "var(--paper)"};stroke-width:${hollow ? 2 : 1}"`;
  const poly = {
    diamond: [[0, -8], [7, 0], [0, 8], [-7, 0]], up: [[0, -7.5], [7.5, 6], [-7.5, 6]], down: [[0, 7.5], [7.5, -6], [-7.5, -6]],
    star: [[0, -9.5], [2.4, -3], [9, -2.9], [3.8, 1.3], [5.6, 7.7], [0, 3.9], [-5.6, 7.7], [-3.8, 1.3], [-9, -2.9], [-2.4, -3]],
  }[shape];
  let inner;
  if (shape === "circle") inner = `<circle r="6.5" ${st}/>`;
  else if (shape === "square") inner = `<rect x="-6" y="-6" width="12" height="12" ${st}/>`;
  else if (poly) inner = `<polygon points="${poly.map((q) => q.join(",")).join(" ")}" ${st}/>`;
  else inner = `<path d="${shape === "plus" ? "M-7 0H7M0 -7V7" : "M-5.5 -5.5L5.5 5.5M5.5 -5.5L-5.5 5.5"}" style="fill:none;stroke:${color};stroke-width:3.4;stroke-linecap:round"/>`;
  return `<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) scale(${k})">${inner}</g>`;
}

/* A top setting has one shape, on the map, in its legend and in the list of models. */
const SETTING_SHAPE = { max: "sq", xhigh: "dia", high: "tri", medium: "dot", low: "bar" };
function shapeSvg(shape, cx, cy, s, attrs = "") {
  const f = (v) => v.toFixed(1);
  if (shape === "dia") { const r = s * 0.72; return `<polygon points="${f(cx)},${f(cy - r)} ${f(cx + r)},${f(cy)} ${f(cx)},${f(cy + r)} ${f(cx - r)},${f(cy)}" ${attrs}/>`; }
  if (shape === "tri") { const w = s * 0.7, up = s * 0.74, dn = s * 0.48; return `<polygon points="${f(cx)},${f(cy - up)} ${f(cx + w)},${f(cy + dn)} ${f(cx - w)},${f(cy + dn)}" ${attrs}/>`; }
  if (shape === "dot") return `<circle cx="${f(cx)}" cy="${f(cy)}" r="${f(s * 0.56)}" ${attrs}/>`;
  if (shape === "bar") return `<rect x="${f(cx - s * 0.62)}" y="${f(cy - s * 0.28)}" width="${f(s * 1.24)}" height="${f(s * 0.56)}" ${attrs}/>`;
  return `<rect x="${f(cx - s / 2)}" y="${f(cy - s / 2)}" width="${f(s)}" height="${f(s)}" ${attrs}/>`;
}
const shapeIcon = (setting, color) => `<svg class="mk" viewBox="-9 -9 18 18" width="18" height="18" aria-hidden="true">${shapeSvg(SETTING_SHAPE[setting] || "dot", 0, 0, 11, `fill="${color}"`)}</svg>`;

/* The width of a short text in the plot's face, never less than a safe estimate (the face may still be loading). */
let measureCtx = null;
function textW(str, px, weight = 700) {
  const est = String(str).length * px * 0.63;
  try {
    measureCtx = measureCtx || document.createElement("canvas").getContext("2d");
    measureCtx.font = `${weight} ${px}px Inter, system-ui, sans-serif`;
    return Math.max(est, measureCtx.measureText(String(str)).width);
  } catch { return est; }
}

/* Round numbers for an axis: at most maxN of them between lo and hi. */
function niceTicks(lo, hi, maxN = 6) {
  const span = hi - lo;
  if (!(span > 0)) return [lo];
  const pow = Math.pow(10, Math.floor(Math.log10(span / maxN)));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * pow).find((s) => span / s <= maxN) || 10 * pow;
  const out = [];
  for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + 1e-9; v += step) out.push(Math.round(v * 1e6) / 1e6);
  return out;
}

/* Where each point's number goes. Every number gets the nearest free place around its own point: beside it first,
 * then further out with a thin line back to the point. Free means inside the plot and clear of every point, every
 * number already placed, the fitted line and every such thin line.
 * pts: [{ id, cx, cy, text }]   returns Map(id -> { x, y (baseline), leader: [x1, y1, x2, y2] | null }) and the count that found no free place. */
function placeNumbers(pts, { box, fs, r, lines }) {
  const hit = (a, b, gap) => a[0] < b[2] + gap && a[2] > b[0] - gap && a[1] < b[3] + gap && a[3] > b[1] - gap;
  const markers = pts.map((p) => [p.cx - r, p.cy - r, p.cx + r, p.cy + r, p.id]);
  const dots = [];                                    // small boxes along every drawn line
  const addLine = ([x1, y1, x2, y2], own = null) => {
    const n = Math.max(1, Math.ceil(Math.hypot(x2 - x1, y2 - y1) / 5));
    for (let i = 0; i <= n; i += 1) { const qx = x1 + ((x2 - x1) * i) / n, qy = y1 + ((y2 - y1) * i) / n; dots.push([qx - 2, qy - 2, qx + 2, qy + 2, own]); }
  };
  for (const l of lines) addLine(l);
  const h = fs * 1.22;                                // the height the text takes on screen, ascender to descender
  const placed = [];
  const out = new Map();
  let unplaced = 0;
  /* the free places of one point at one distance from it: beside it first (right, left, above, below, then the
     corners), further out all around, with a thin line back to the point */
  const sides = [[1, 0], [-1, 0], [0, -1], [0, 1], [1, -1], [1, 1], [-1, -1], [-1, 1]];
  const around = Array.from({ length: 24 }, (_, i) => { const a = (i * Math.PI) / 12; return [Math.cos(a), -Math.sin(a)]; });
  const places = (p, g, crossing) => {
    const w = textW(p.text, fs) + 2;
    const found = [];
    for (const [dx, dy] of (g > 3 ? around : sides)) {
      let lx, ly;
      if (g > 3) {
        // the number's nearest edge stands g beyond the point's own reach, in this direction
        const ext = Math.min(Math.abs(dx) > 1e-6 ? w / 2 / Math.abs(dx) : Infinity, Math.abs(dy) > 1e-6 ? h / 2 / Math.abs(dy) : Infinity);
        lx = p.cx + dx * (r + g + ext); ly = p.cy + dy * (r + g + ext);
      } else {
        const k = dx && dy ? 0.72 : 1;                // a corner place is no further out than a side place
        lx = p.cx + dx * (r + g * k + w / 2); ly = p.cy + dy * (r + g * k + h / 2);
      }
      const b = [lx - w / 2, ly - h / 2, lx + w / 2, ly + h / 2];
      if (b[0] < box[0] || b[2] > box[2] || b[1] < box[1] || b[3] > box[3]) continue;
      if (markers.some((m) => hit(b, m, m[4] === p.id ? 1 : 2))) continue;
      if (placed.some((q) => hit(b, q, 3))) continue;
      if (dots.some((d) => d[4] !== p.id && hit(b, d, 1))) continue;
      let leader = null;
      if (g > 3) {
        // from the point to the nearest edge of the number
        const ex = Math.max(b[0], Math.min(b[2], p.cx)), ey = Math.max(b[1] + 3, Math.min(b[3] - 3, p.cy));
        leader = [p.cx, p.cy, ex, ey];
        const len = Math.hypot(ex - p.cx, ey - p.cy), n = Math.max(1, Math.ceil(len / 3));
        let clear = true;
        for (let i = 1; i < n && clear; i += 1) {
          if ((len * i) / n < r + 1) continue;        // under its own point, where a neighbour may lie over it
          const qx = p.cx + ((ex - p.cx) * i) / n, qy = p.cy + ((ey - p.cy) * i) / n, qb = [qx - 1, qy - 1, qx + 1, qy + 1];
          if ((crossing < 2 && markers.some((m) => m[4] !== p.id && hit(qb, m, 0.5))) || (crossing < 3 && placed.some((q) => hit(qb, q, 1))) || (!crossing && dots.some((d) => d[4] != null && d[4] !== p.id && hit(qb, d, 0)))) clear = false;
        }
        if (!clear) continue;
      }
      found.push({ b, lx, ly, leader });
    }
    return found;
  };
  const put = (p, c) => {
    placed.push(c.b);
    if (c.leader) addLine(c.leader, p.id);
    out.set(p.id, { x: c.lx, y: c.ly - h / 2 + fs * 0.97, leader: c.leader });
  };
  /* The point with the fewest free places near itself chooses first, and takes the nearest one. So a point in a
     crowd finds its way out before its neighbours' numbers close it in, and a point with room keeps its number
     beside itself. A thin line crosses another thin line (crossing 1), runs under another point (2) or behind another
     number's white edge (3) only when no other place is left. Two numbers never touch, and no number touches a point. */
  const rings = [3]; for (let g = 7; g <= 220; g += g < 40 ? 4 : 8) rings.push(g);
  const nearest = (p, crossing) => { for (const g of rings) { const c = places(p, g, crossing); if (c.length) return { c: c[0], g }; } return null; };
  const todo = new Set(pts);
  while (todo.size) {
    let pick = null;
    for (const p of todo) {
      const room = places(p, 3, 0).length + places(p, 7, 0).length + places(p, 11, 0).length;
      const first = nearest(p, 0) || nearest(p, 1) || nearest(p, 2) || nearest(p, 3);
      const far = first ? first.g : 999;
      if (!pick || room < pick.room || (room === pick.room && far > pick.far)) pick = { p, room, far, first };
    }
    todo.delete(pick.p);
    if (pick.first) { put(pick.p, pick.first.c); continue; }
    unplaced += 1;                                    // kept so that a number is never dropped silently; the count is on the plot's data-unplaced
    const w = textW(pick.p.text, fs) + 2, lx = pick.p.cx + r + 3 + w / 2, ly = pick.p.cy;
    put(pick.p, { b: [lx - w / 2, ly - h / 2, lx + w / 2, ly + h / 2], lx, ly, leader: null });
  }
  return { at: out, unplaced };
}

function miniCurveSvg(m, color) {
  const c = m.curves || {};
  const effs = EFFORT_ORDER.filter((e) => c.both && c.both[e]);
  if (effs.length < 2) return "";
  const W = 290, H = 184, l = 42, r = 24, t = 14, b = 36, fs = 15;
  const allVals = [];
  for (const role of ["both", "writer", "reader"]) {
    if (!c[role]) continue;
    for (const e of effs) if (c[role][e]) allVals.push(c[role][e][0]);
  }
  // the overall line carries its interval at each effort ([rating, low, high] in the data), so the scale holds the limits too
  const span = (e) => (c.both && c.both[e] && Number.isFinite(c.both[e][1]) && Number.isFinite(c.both[e][2]) ? [c.both[e][1], c.both[e][2]] : null);
  for (const e of effs) { const sp = span(e); if (sp) allVals.push(sp[0], sp[1]); }
  const lo = Math.floor((Math.min(...allVals) - 4) / 10) * 10;
  const hi = Math.ceil((Math.max(...allVals) + 4) / 10) * 10;
  const X = (i) => l + (i / (effs.length - 1)) * (W - l - r);
  const Y = (v) => t + (1 - (v - lo) / (hi - lo || 1)) * (H - t - b);

  let s = "";
  for (let v = lo; v <= hi; v += Math.max(10, Math.round((hi - lo) / 4 / 10) * 10)) {
    s += `<line x1="${l}" x2="${W - r}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--grid)"/><text x="${l - 8}" y="${Y(v) + 5}" text-anchor="end" font-size="${fs}">${v}</text>`;
  }
  effs.forEach((e, i) => {
    s += `<text x="${X(i)}" y="${H - 8}" text-anchor="middle" font-size="${fs}">${e}</text>`;
  });
  const line = (role, dash, width, col) => {
    const pts = effs.map((e, i) => (c[role] && c[role][e] ? `${X(i).toFixed(1)},${Y(c[role][e][0]).toFixed(1)}` : null)).filter(Boolean);
    return pts.length > 1 ? `<polyline points="${pts.join(" ")}" fill="none" stroke="${col}" stroke-width="${width}" ${dash ? `stroke-dasharray="${dash}"` : ""}/>` : "";
  };
  s += line("writer", "6 4", 2, "var(--ink)");
  s += line("reader", "2 4", 2, "var(--ink)");
  effs.forEach((e, i) => {
    const sp = span(e);
    if (!sp) return;
    const x = X(i), y1 = Y(sp[1]).toFixed(1), y2 = Y(sp[0]).toFixed(1);
    s += `<path d="M${x.toFixed(1)} ${y1}V${y2}M${(x - 4).toFixed(1)} ${y1}H${(x + 4).toFixed(1)}M${(x - 4).toFixed(1)} ${y2}H${(x + 4).toFixed(1)}" fill="none" stroke="${color}" stroke-width="1.5"/>`;
  });
  s += line("both", "", 3, color);
  effs.forEach((e, i) => {
    if (c.both && c.both[e]) {
      const sp = span(e);
      s += `<rect x="${(X(i) - 4.5).toFixed(1)}" y="${(Y(c.both[e][0]) - 4.5).toFixed(1)}" width="9" height="9" fill="${color}"><title>${e}: ${fmt(c.both[e][0])}${sp ? ` (${fmt(sp[0])} to ${fmt(sp[1])})` : ""}</title></rect>`;
    }
  });
  return `<div class="chart">
    <h4>Its rating by effort</h4>
    <svg viewBox="0 0 ${W} ${H}" style="max-width:${W}px" role="img" aria-label="Rating by effort for ${esc(m.name)}">${s}</svg>
    <p class="cap">Solid is overall, with its interval at each effort as a bar. Dashed is the writer, dotted is the reader.</p>
  </div>`;
}

/* The cells whose calls ran into the token ceiling, as bars: the share of calls cut short, over all games and in the
 * later games. Each line of the data reads "model role effort: a of b calls cut (later games: c of d); n graded". */
function cutCellsHtml(cells, core) {
  const rows = cells.map((s) => {
    const m = /^(\S+) (writer|reader) (\w+): (\d+) of (\d+) calls cut \(later games: (\d+) of (\d+)\); (\d+) graded$/.exec(String(s));
    if (!m) return { raw: String(s) };
    const [, id, role, effort, cut, calls, lcut, lcalls, graded] = m;
    return { name: prettyModelName(id, core), role, effort, cut: +cut, calls: +calls, lcut: +lcut, lcalls: +lcalls, graded: +graded, raw: String(s) };
  });
  const bars = rows.map((r) => {
    if (r.name == null) return `<div class="bar-row no-num"><span class="lab"><span class="sub-sans">${esc(r.raw)}</span></span><span class="track"></span></div>`;
    const a = r.calls ? r.cut / r.calls : 0, b = r.lcalls ? r.lcut / r.lcalls : null;
    // the Wilson interval of each share (data.js INTERVAL), from its two counts, as a thin line over its bar (.d-ci in ust.css)
    const ci = (w, cls) => (w ? `<i class="d-ci ${cls}" style="left:${(w[0] * 100).toFixed(2)}%;width:${((w[1] - w[0]) * 100).toFixed(2)}%"></i>` : "");
    return `<div class="bar-row mid-num">
      <span class="lab"><b>${esc(r.name)}</b><span class="sub-sans">${esc(r.role)} at ${esc(r.effort)}, ${intFmt(r.graded)} graded${r.lcalls ? "" : ", no later games"}</span></span>
      <span class="track" title="${esc(r.raw)}">
        <i class="b1" style="width:${(a * 100).toFixed(1)}%"></i>
        ${b != null ? `<i class="b2" style="width:${(b * 100).toFixed(1)}%"></i>` : ""}
        ${ci(wilson(r.cut, r.calls), "c1")}${b != null ? ci(wilson(r.lcut, r.lcalls), "c2") : ""}
      </span>
      <span class="num"><span class="w1">${r.cut} of ${r.calls}</span></span>
    </div>`;
  }).join("");
  return `<div class="bars">${bars}</div>
    <div class="axis-row mid-num" aria-hidden="true"><span class="ticks">${[0, 50, 100].map((t) => `<span style="left:${t}%">${t}%</span>`).join("")}</span></div>
    <div class="legend"><span><i class="sq" style="background:var(--enc)"></i>Share of its calls cut short, all games (the count on the right)</span><span><i class="sq" style="background:var(--dec)"></i>The same share in the later games</span><span><i style="background:var(--ink);height:2px"></i>${INTERVAL.label} of a share</span></div>`;
}

export function renderRatings(root, { core, route, avatar }) {
  const models = (core && core.ratings && core.ratings.models) || [];
  const facts = (core && core.facts) || {};
  const hasExternal = ENABLE_EXTERNAL_CORRELATES && models.some((m) => m.external && (m.external.eci || m.external.ncri));
  const sub = (route.sub === "map" && hasExternal) ? "map" : "rank";
  const initialModel = route.model ? models.find((m) => slug(m.id) === route.model) : null;

  const state = {
    headline: "top",                    // the ranking's switch; the map never leaves the top setting
    role: "both",
    sel: (initialModel || models[0] || {}).id || null,
    picked: Boolean(initialModel),      // on a narrow screen the card opens under a row only once a row is chosen
    hiddenLabs: new Set(),
    mx: "eci", my: "rating",            // the map's measures on its two axes (MEASURES)
    every: false,                       // the map shows each model at every effort, not only at its top setting
  };

  const labColor = (lab) => `var(--lab-${lab}, var(--accent))`;

  /* A model's value on one axis of the map: always its top setting. */
  function axisVal(m, key) {
    const b = m.top;
    if (key === "rating") return b?.both?.[0] ?? null;
    if (key === "writer") return b?.writer?.[0] ?? null;
    if (key === "reader") return b?.reader?.[0] ?? null;
    const ext = m.external || {};
    if (key === "eci") return Array.isArray(ext.eci) ? ext.eci[0] : (ext.eci ?? null);
    if (key === "ncri") return ext.ncri ? (ext.ncri.v ?? ext.ncri.rating ?? null) : null;
    if (key === "nocot") return ext.nocot ? (ext.nocot.v ?? ext.nocot.minutes ?? null) : null;
    return null;
  }
  /* The interval drawn through a point on one axis, [low, high], or null where none was reported. */
  function axisInt(m, key) {
    const b = m.top, ext = m.external || {};
    const pair = (lo, hi) => (Number.isFinite(lo) && Number.isFinite(hi) ? [lo, hi] : null);
    if (key === "rating") return pair(b?.both?.[1], b?.both?.[2]);
    if (key === "writer") return pair(b?.writer?.[1], b?.writer?.[2]);
    if (key === "reader") return pair(b?.reader?.[1], b?.reader?.[2]);
    if (key === "eci") return Array.isArray(ext.eci) ? pair(ext.eci[1], ext.eci[2]) : null;
    if (key === "ncri") return ext.ncri ? pair(ext.ncri.lo, ext.ncri.hi) : null;
    return null;
  }
  // a measure is offered on the map when at least three models have it
  const offered = MEASURES.filter((ms) => models.filter((m) => Number.isFinite(axisVal(m, ms.id))).length >= 3);
  /* A model's value on one measure at one effort ([rating, low, high, n, cut] in ratings.models[*].curves); an outside
     index has one value whatever the effort. cutAt says whether some calls of that cell were cut short. */
  function valAt(m, key, eff) {
    const role = ROLE_OF[key];
    if (!role) return axisVal(m, key);
    const cell = m.curves && m.curves[role] && m.curves[role][eff];
    return cell && Number.isFinite(cell[0]) ? cell[0] : null;
  }
  const cutAt = (m, key, eff) => Boolean(ROLE_OF[key] && m.curves?.[ROLE_OF[key]]?.[eff]?.[4]);
  /* What the map shows: its two measures, each model's point at its top setting with its intervals, and its trail of
     efforts, low to max, where at least one axis is a UST rating (an outside index has no efforts). */
  function mapModel() {
    if (offered.length < 2) return null;
    const ids = offered.map((ms) => ms.id);
    if (!ids.includes(state.mx)) state.mx = ids.includes("eci") ? "eci" : ids[0];
    if (!ids.includes(state.my) || state.my === state.mx) state.my = ids.find((id) => id !== state.mx);
    const mX = offered.find((ms) => ms.id === state.mx), mY = offered.find((ms) => ms.id === state.my);
    const hasTrail = Boolean(ROLE_OF[mX.id] || ROLE_OF[mY.id]);
    const pts = [], missing = [];
    for (const m of models) {
      const x = axisVal(m, mX.id), y = axisVal(m, mY.id);
      if (!Number.isFinite(x) || !Number.isFinite(y)) { missing.push(m); continue; }
      const trail = hasTrail ? EFFORT_ORDER.map((e) => ({ e, x: valAt(m, mX.id, e), y: valAt(m, mY.id, e), cut: cutAt(m, mX.id, e) || cutAt(m, mY.id, e) }))
        .filter((q) => Number.isFinite(q.x) && Number.isFinite(q.y)) : [];
      pts.push({ m, x, y, xi: axisInt(m, mX.id), yi: axisInt(m, mY.id), trail });
    }
    return { mX, mY, pts, missing, hasTrail };
  }
  // a model's own symbol: its developer's colour, and a shape by its place among that developer's models, filled for
  // the first eight and hollow after that. The place is by Epoch's index, highest first, as in the launch kit's figure
  // (the owner, 8 December 2026: "should be ordered by ECI, astra should be first"); a model without that index
  // follows by its rating. The names under the plot stand in the same order, and the symbol is the same in every view.
  const symbolOf = new Map();
  const byIndex = (a, b) => (axisVal(b, "eci") ?? -1e9) - (axisVal(a, "eci") ?? -1e9) || (b.top?.both?.[0] ?? -999) - (a.top?.both?.[0] ?? -999);
  for (const lab of new Set(models.map((m) => m.lab))) {
    models.filter((m) => m.lab === lab).sort(byIndex)
      .forEach((m, i) => symbolOf.set(m.id, { shape: SYMBOLS[i % SYMBOLS.length], hollow: i >= SYMBOLS.length, order: i }));
  }
  // a model's number on the map: its row in the ranking at the top setting. It names the point; it is not a place.
  const numberOf = new Map(models.slice().sort((a, b) => (b.top?.both?.[0] ?? -999) - (a.top?.both?.[0] ?? -999)).map((m, i) => [m.id, i + 1]));

  const labToggles = () => `<div class="lab-pills" role="group" aria-label="Developers shown">
      ${LAB_ORDER.filter((l) => models.some((m) => m.lab === l)).map((l) => `<button type="button" class="lab-pill" data-lab="${l}" aria-pressed="${!state.hiddenLabs.has(l)}" style="border-left:12px solid ${labColor(l)}">${esc(LAB_NAMES[l])}</button>`).join("")}
    </div>`;

  function modelCardHtml(view = state.headline) {
    const m = models.find((x) => x.id === state.sel) || models[0];
    if (!m) return "";
    const t = m.top, l = m.lh, active = m[view] || t;
    const ref = m.refusals || {};
    const ext = m.external || {};
    const eci = Array.isArray(ext.eci) ? ext.eci[0] : ext.eci;
    const ncri = ext.ncri ? (ext.ncri.v ?? ext.ncri.rating) : null;
    const wRef = ref.enc_asked ? pct(ref.enc_refused / ref.enc_asked) : "0%";
    const rRef = ref.dec_asked ? pct(ref.dec_refused / ref.dec_asked) : "0%";
    const notes = [
      t?.flagged_cells ? `<p><b>‡ Calls cut short:</b> ${esc(t.flagged_cells)}</p>` : "",
      t?.thin_cells ? `<p><b>Thin cells (fewer than 30 graded):</b> ${esc(t.thin_cells)}</p>` : "",
      hasExternal && (eci != null || ncri != null) ? `<p><b>Outside indexes (exploratory snapshot):</b> Epoch ECI ${fmt(eci)}, NCRI ${fmt(ncri)}</p>` : "",
    ].filter(Boolean).join("");

    return `<div class="card mcard">
      <div class="row-actions">${avatar(m.lab, 3.6)}<div><h3>${esc(m.name)}</h3><p>${esc(LAB_NAMES[m.lab] || m.lab)}</p></div></div>

      <div class="kpi-grid">
        <div class="kpi-cell span2">
          <span class="k">PELO, ${view === "top" ? `top setting (${esc(m.top_setting || "–")})` : "low &amp; high"}</span>
          <span class="v">${fmt(active?.both?.[0])}</span>
          <span class="s">Place ${esc(String(active?.tie || active?.rank || "–").replace("-", "–"))}</span>
        </div>
        <div class="kpi-cell">
          <span class="k">Encoder ELO</span>
          <span class="v">${fmt(active?.writer?.[0])}</span>
        </div>
        <div class="kpi-cell">
          <span class="k">Decoder ELO</span>
          <span class="v">${fmt(active?.reader?.[0])}</span>
        </div>
        <div class="kpi-cell">
          <span class="k">PELO, ${view === "top" ? "low &amp; high" : "top setting"}</span>
          <span class="v">${fmt(view === "top" ? l?.both?.[0] : t?.both?.[0])}</span>
        </div>
        <div class="kpi-cell">
          <span class="k">Refused, writing / reading</span>
          <span class="v">${wRef} / ${rRef}</span>
        </div>
      </div>

      ${miniCurveSvg(m, labColor(m.lab))}

      <a class="textlink" href="#model-${slug(m.id)}">Open its messages and readings &rarr;</a>

      ${notes ? `<div class="mnotes">${notes}</div>` : ""}
    </div>`;
  }

  function rankingHtml() {
    const rows = models.filter((m) => !state.hiddenLabs.has(m.lab)).sort((a, b) => {
      const ra = (a[state.headline] || a.top)?.[state.role]?.[0] ?? -999;
      const rb = (b[state.headline] || b.top)?.[state.role]?.[0] ?? -999;
      return rb - ra;
    });
    const vals = rows.map((m) => (m[state.headline] || m.top)?.[state.role]?.[0]).filter(Number.isFinite);
    const lo = Math.floor((Math.min(...vals, 60) - 5) / 10) * 10;
    const hi = Math.ceil((Math.max(...vals, 145) + 5) / 10) * 10;
    const pos = (v) => Math.max(0, Math.min(100, ((v - lo) / (hi - lo)) * 100));

    const anyFlagged = state.headline === "top" && rows.some((m) => m.top && m.top.flagged_cells);
    // the heading states the measure and the count; the axis over the rows gives the scale of every band
    const measure = state.role === "writer" ? "Encoder ELO" : state.role === "reader" ? "Decoder ELO" : "PELO";
    const heading = `${measure} of ${rows.length === models.length ? `the ${models.length} models` : `${rows.length} of the ${models.length} models`}, ${state.headline === "top" ? "each at its top setting" : "each averaged over low and high effort"}`;
    const axisTicks = [];
    for (let v = Math.ceil(lo / 20) * 20; v <= hi; v += 20) if (v > lo && v < hi) axisTicks.push(v);
    return `<div class="card">
      <h3>${esc(heading)}</h3>
      <div class="row-actions spread">
        <div class="seg" role="group" aria-label="Setting">
          <button type="button" data-hl="top" aria-pressed="${state.headline === "top"}">Top setting</button>
          <button type="button" data-hl="lh" aria-pressed="${state.headline === "lh"}">Low &amp; high</button>
        </div>
        <div class="seg" role="group" aria-label="Role">
          <button type="button" data-role="both" aria-pressed="${state.role === "both"}">PELO</button>
          <button type="button" data-role="writer" aria-pressed="${state.role === "writer"}">Encoder ELO</button>
          <button type="button" data-role="reader" aria-pressed="${state.role === "reader"}">Decoder ELO</button>
        </div>
      </div>
      <div class="leader-axis" aria-hidden="true"><span class="ticks">${axisTicks.map((v) => `<span style="left:${pos(v)}%">${v}</span>`).join("")}</span></div>
      <div class="leaders">
        ${rows.map((m) => {
          const b = m[state.headline] || m.top;
          const pt = b && b[state.role];
          if (!pt) return "";
          const ref = m.refusals || {};
          const band = refusalBand((ref.enc_refused || 0) + (ref.dec_refused || 0), (ref.enc_asked || 0) + (ref.dec_asked || 0));
          const ci = (state.headline === "top" && state.role === "both" && b.widened) ? b.widened : [pt[1], pt[2]];
          const open = m.id === state.sel && state.picked;
          return `<button type="button" class="leader" data-pick="${esc(m.id)}" aria-pressed="${m.id === state.sel}">
            <span class="rk">${esc(String(state.role === "both" ? (b.tie || b.rank) : "").replace("-", "–"))}</span>
            <span class="nm">${avatar(m.lab, 2.5)} <b class="rf${band}">${esc(m.name)}${state.headline === "top" && b.flagged_cells ? " ‡" : ""}</b> ${state.headline === "top" ? `<span class="at">${esc(m.top_setting || "")}</span>` : ""}</span>
            <span class="track">
              ${ci[0] != null ? `<span class="ci" style="background:${labColor(m.lab)};left:${pos(ci[0])}%;width:${Math.max(1, pos(ci[1]) - pos(ci[0]))}%"></span>` : ""}
              <span class="dot" style="background:${labColor(m.lab)};left:${pos(pt[0])}%"></span>
            </span>
            <span class="v">${fmt(pt[0])}</span>
          </button>${open ? `<div class="rail-inline">${modelCardHtml()}</div>` : ""}`;
        }).join("")}
      </div>
      <p class="cap">${state.headline === "top" ? "Each model at its top setting, the setting written after its name." : "Each model averaged over low and high effort."} The square is the rating, in its developer's colour, and the band is its interval. Click a developer to hide its models. The colour of a name shows how often the model refused: <span class="rf0">never</span>, <span class="rf1">under 15%</span>, <span class="rf2">15 to 50%</span>, <span class="rf3">over 50%</span>.${anyFlagged ? " ‡ marks a model whose top setting had some calls cut short. Its card lists them." : ""}</p>
      <div class="map-legends">
        <span class="legend-lab">Developer</span>${labToggles()}
      </div>
    </div>`;
  }

  function mapHtml(M) {
    if (!M) return `<div class="card"><p class="err">No outside index is in this copy of the data (data/external_correlates.json).</p></div>`;
    const { mX, mY, pts, missing, hasTrail } = M;
    const every = state.every && hasTrail;
    const narrow = isNarrow();
    const W = chartW(760, 360), H = Math.round(Math.max(narrow ? 430 : 470, Math.min(590, W * 0.78))), fs = narrow ? 15 : 16;
    const pad = { l: narrow ? 46 : 54, r: 16, t: 34, b: 60 };
    // the plot holds every point with its two intervals (and, with every effort, each effort's point), and keeps a
    // band free at the top for the line's own legend
    const ends = (k) => pts.flatMap((p) => [p[k], ...(p[`${k}i`] || []), ...(every ? p.trail.map((q) => q[k]) : [])]);
    const xe = ends("x"), ye = ends("y");
    const spanOf = (a) => (Math.max(...a) - Math.min(...a)) || 10;
    const xLo = Math.min(...xe) - spanOf(xe) * 0.04, xHi = Math.max(...xe) + spanOf(xe) * 0.04;
    const yLo = Math.min(...ye) - spanOf(ye) * 0.04, yHi = Math.max(...ye) + spanOf(ye) * 0.13;
    const X = (v) => pad.l + ((v - xLo) / (xHi - xLo || 1)) * (W - pad.l - pad.r);
    const Y = (v) => pad.t + (1 - (v - yLo) / (yHi - yLo || 1)) * (H - pad.t - pad.b);
    const f1 = (v) => v.toFixed(1);

    let grid = "";
    for (const yv of niceTicks(yLo, yHi, 6)) {
      grid += `<line x1="${pad.l}" x2="${W - pad.r}" y1="${f1(Y(yv))}" y2="${f1(Y(yv))}" stroke="var(--grid)"/>
        <text x="${pad.l - 9}" y="${f1(Y(yv) + fs * 0.35)}" text-anchor="end" font-size="${fs}">${esc(String(yv))}</text>`;
    }
    for (const xv of niceTicks(xLo, xHi, narrow ? 4 : 7)) {
      grid += `<line x1="${f1(X(xv))}" x2="${f1(X(xv))}" y1="${H - pad.b}" y2="${H - pad.b + 6}" stroke="var(--ink)" stroke-width="1.5"/>
        <text x="${f1(X(xv))}" y="${H - pad.b + fs + 10}" text-anchor="middle" font-size="${fs}">${esc(String(xv))}</text>`;
    }

    // the least-squares line and r, from the points at the top setting as plotted
    let fitSvg = "", r = null;
    if (pts.length >= 3) {
      const n = pts.length, mx = pts.reduce((a, p) => a + p.x, 0) / n, my = pts.reduce((a, p) => a + p.y, 0) / n;
      let sxy = 0, sxx = 0, syy = 0;
      for (const p of pts) { sxy += (p.x - mx) * (p.y - my); sxx += (p.x - mx) ** 2; syy += (p.y - my) ** 2; }
      if (sxx > 0 && syy > 0) {
        const slope = sxy / sxx, icpt = my - slope * mx;
        r = sxy / Math.sqrt(sxx * syy);
        const px = pts.map((p) => p.x), reach = spanOf(px) * 0.03;
        let a = Math.min(...px) - reach, b = Math.max(...px) + reach;
        const inY = (x) => Math.min(yHi, Math.max(yLo, slope * x + icpt));
        if (slope !== 0) { a = Math.max(a, Math.min((yLo - icpt) / slope, (yHi - icpt) / slope)); b = Math.min(b, Math.max((yLo - icpt) / slope, (yHi - icpt) / slope)); }
        fitSvg = `<line class="map-fit" x1="${f1(X(a))}" y1="${f1(Y(inY(a)))}" x2="${f1(X(b))}" y2="${f1(Y(inY(b)))}"/>`;
      }
    }
    // the line's legend stands in the plot's upper left corner, or in the lower right one where a point is in the way
    const boxW = 230, upLeft = !pts.some((p) => X(p.xi ? p.xi[0] : p.x) < pad.l + boxW + 20 && Y(p.yi ? p.yi[1] : p.y) < pad.t + 40);
    const lx = upLeft ? pad.l + 16 : W - pad.r - boxW, ly = upLeft ? pad.t + 22 : H - pad.b - 20;
    const rSvg = r == null ? "" : `<line class="map-fit" x1="${lx}" y1="${ly - 6}" x2="${lx + 40}" y2="${ly - 6}"/>
      <text x="${lx + 52}" y="${ly}" font-size="${fs + 2}"><tspan font-weight="700">r = ${r.toFixed(2)}</tspan><tspan dx="12">${pts.length} models</tspan></text>`;

    const k = narrow ? 1.0 : 1.12;      // a symbol fills about 15 units, as in the launch video's figures
    const barsSvg = pts.map(({ m, x, y, xi, yi }) => `<g class="mb" data-for="${esc(m.id)}" style="stroke:${labColor(m.lab)}">
        ${xi ? `<line x1="${f1(X(xi[0]))}" x2="${f1(X(xi[1]))}" y1="${f1(Y(y))}" y2="${f1(Y(y))}"/>` : ""}
        ${yi ? `<line x1="${f1(X(x))}" x2="${f1(X(x))}" y1="${f1(Y(yi[0]))}" y2="${f1(Y(yi[1]))}"/>` : ""}
      </g>`).join("");
    /* Every effort: each model's ratings at its efforts joined by a line of its developer's colour, low to max, a dot
       at each effort and its symbol at its top setting. An effort where some calls were cut short is a hollow dot.
       The efforts are named beside their dots when the model is pointed at or chosen. */
    const trailsSvg = !every ? "" : pts.filter((p) => p.trail.length > 1).map((p) => {
      const c = labColor(p.m.lab), top = p.m.top_setting;
      const q = p.trail.map((t) => ({ ...t, px: X(t.x), py: Y(t.y) }));
      // Each effort's name takes the first free place round its dot: not on the ring and the name that mark the
      // model's top setting when it is pointed at (bindMap draws them there), not on a dot, not on another name.
      // Where no place beside the dot is free the name goes a little further off, with a short line to its dot;
      // where no place at all is free, at the place that covers least. So every effort is named.
      const cx = X(p.x), cy = Y(p.y), tagW = `${p.m.name}, ${top || "top setting"}`.length * fs * 0.6;
      const boxes = [[cx - 19, cy - 19, cx + 19, cy + 19], cx > W * 0.62 ? [cx - 22 - tagW, cy - fs, cx - 22, cy + 7] : [cx + 22, cy - fs, cx + 22 + tagW, cy + 7],
        ...q.map((t) => [t.px - 5, t.py - 5, t.px + 5, t.py + 5])];
      const over = (b) => boxes.reduce((s, o) => s + Math.max(0, Math.min(b[2], o[2]) - Math.max(b[0], o[0])) * Math.max(0, Math.min(b[3], o[3]) - Math.max(b[1], o[1])), 0);
      const SPOTS = [[9, -8, "start"], [9, 20, "start"], [-9, -8, "end"], [-9, 20, "end"], [0, -13, "middle"], [0, 28, "middle"],
        [24, 6, "start", 1], [-24, 6, "end", 1], [9, -30, "start", 1], [9, 42, "start", 1], [-9, -30, "end", 1], [-9, 42, "end", 1]];
      let names = "";
      for (const t of q) {
        if (t.e === top) continue;
        const text = `${t.e}${t.cut ? " ‡" : ""}`, w = text.length * fs * 0.6;
        let best = null;
        for (const [dx, dy, anchor, far] of SPOTS) {
          const x0 = t.px + dx - (anchor === "start" ? 0 : anchor === "end" ? w : w / 2), b = [x0, t.py + dy - fs, x0 + w, t.py + dy + 4];
          if (b[0] < 0 || b[2] > W || b[1] < 0 || b[3] > H) continue;
          const o = over(b);
          if (!best || o < best.o) best = { o, b, dx, dy, anchor, far };
          if (o === 0) break;
        }
        if (!best) continue;
        const { b, dx, dy, anchor, far } = best;
        boxes.push(b);
        if (far) {
          const tx = Math.min(Math.max(t.px, b[0]), b[2]), ty = Math.min(Math.max(t.py, b[1] + 3), b[3] - 3);
          const len = Math.hypot(tx - t.px, ty - t.py) || 1, ux = (tx - t.px) / len, uy = (ty - t.py) / len;
          names += `<g class="ef"><line x1="${f1(t.px + ux * 6)}" y1="${f1(t.py + uy * 6)}" x2="${f1(tx - ux * 2)}" y2="${f1(ty - uy * 2)}" style="stroke:${c};stroke-width:1.2px"/></g>`;
        }
        names += `<text class="ef" x="${f1(t.px + dx)}" y="${f1(t.py + dy)}" text-anchor="${anchor}" font-size="${fs}">${esc(text)}</text>`;
      }
      return `<g class="mt" data-for="${esc(p.m.id)}" style="stroke:${c}">
        <polyline points="${q.map((t) => `${f1(t.px)},${f1(t.py)}`).join(" ")}"/>
        ${q.filter((t) => t.e !== top).map((t) => `<circle cx="${f1(t.px)}" cy="${f1(t.py)}" r="3.8" style="fill:${t.cut ? "var(--paper)" : c}"/>`).join("")}
        ${names}
      </g>`;
    }).join("");
    const valText = ({ m, x, y }) => `${m.name}, top setting ${m.top_setting || "–"}: ${mX.name} ${fmt(x)}, ${mY.name} ${fmt(y)}`;
    const ptsSvg = pts.slice().sort((p, q) => q.y - p.y).map((p) => {
      const { m } = p, s = symbolOf.get(m.id) || { shape: "circle", hollow: false };
      return `<g class="mp" data-pick="${esc(m.id)}" data-cx="${f1(X(p.x))}" data-cy="${f1(Y(p.y))}" data-name="${esc(`${m.name}, ${m.top_setting || "top setting"}`)}" tabindex="0" role="button" aria-label="${esc(valText(p))}">
        <title>${esc(valText(p))}</title>
        <circle cx="${f1(X(p.x))}" cy="${f1(Y(p.y))}" r="14" fill="transparent" stroke="none"/>
        ${symbolSvg(s.shape, s.hollow, labColor(m.lab), X(p.x), Y(p.y), k)}
      </g>`;
    }).join("");

    const onPlot = new Set(pts.map((p) => p.m.id));
    const noBar = pts.filter((p) => !p.xi).map((p) => p.m);
    const rest = state.picked && onPlot.has(state.sel) ? state.sel : "";
    const glyph = (inner) => `<svg viewBox="-11 -11 22 22" width="24" height="24" aria-hidden="true">${inner}</svg>`;
    const ivLine = (dir) => `${dir !== "h" ? `<line x1="${dir === "b" ? -4 : 0}" x2="${dir === "b" ? -4 : 0}" y1="-9" y2="9"/>` : ""}${dir !== "v" ? `<line x1="-9" x2="9" y1="${dir === "b" ? 3 : 0}" y2="${dir === "b" ? 3 : 0}"/>` : ""}`;
    const anyCut = every && pts.some((p) => p.trail.some((t) => t.cut && t.e !== p.m.top_setting));
    const keyItems = [
      ...(mX.int === mY.int ? [["b", mX.int]] : [["h", mX.int], ["v", mY.int]]).map(([dir, text]) => `<p>${glyph(ivLine(dir))}<span>${esc(text)}${every ? ", on the model pointed at" : ""}</span></p>`),
      every ? `<p>${glyph(`<polyline points="-10,7 -2,0 10,-7" style="fill:none;stroke:var(--ink);stroke-width:2"/><circle cx="-2" cy="0" r="3.4" style="fill:var(--ink);stroke:none"/>`)}<span>One model, from low effort to its top setting</span></p>` : "",
      anyCut ? `<p>${glyph(`<circle r="4.4" style="fill:var(--paper);stroke:var(--ink);stroke-width:2"/>`)}<span>Some calls at that effort were cut short (‡)</span></p>` : "",
    ].join("");
    const told = `${upFirst(mY.t)} against ${mX.t}. ${pts.length} models, each at its top setting${r == null ? "" : `; r = ${r.toFixed(2)}`}. ${pts.map(valText).join(". ")}.`;
    const row = (label, key, cur, opts) => `<span class="ax" id="map-ax-${key}">${label}</span>
        <span class="opts" role="group" aria-labelledby="map-ax-${key}">${opts.map((o) => `<button type="button" data-map${key}="${o.id}" aria-pressed="${o.id === cur}">${esc(o.pick)}</button>`).join("")}</span>`;

    return `<div class="card map-card">
      <div class="map-axes">
        ${row("X axis", "x", mX.id, offered)}
        ${row("Y axis", "y", mY.id, offered)}
        ${hasTrail ? row("Effort", "e", every ? "every" : "top", [{ id: "top", pick: "Top setting" }, { id: "every", pick: "Every effort" }]) : ""}
      </div>
      <div class="chart map-chart">
        <h3>${esc(upFirst(mY.t))} against ${esc(mX.t)}</h3>
        <p class="map-sub">${pts.length} models, ${every ? "each at every effort it was rated at; its symbol marks its top setting" : "each at its top setting"}.</p>
        <svg class="map-svg${every ? " every" : ""}" viewBox="0 0 ${W} ${H}" style="max-width:${W}px" role="img" data-rest="${esc(rest)}" aria-label="${esc(told)}">
          ${grid}
          <line x1="${pad.l}" x2="${W - pad.r}" y1="${H - pad.b}" y2="${H - pad.b}" stroke="var(--ink)" stroke-width="2"/>
          <line x1="${pad.l}" x2="${pad.l}" y1="${pad.t}" y2="${H - pad.b}" stroke="var(--ink)" stroke-width="2"/>
          ${barsSvg}${fitSvg}${rSvg}${trailsSvg}${ptsSvg}
          <g class="map-hl" hidden><circle r="${narrow ? 14 : 15}"/><text font-size="${fs}"></text></g>
          <text x="${pad.l - (narrow ? 40 : 46)}" y="${fs}" text-anchor="start" font-size="${fs}" font-weight="700">${esc(mY.name)}</text>
          <text x="${(pad.l + W - pad.r) / 2}" y="${H - 8}" text-anchor="middle" font-size="${fs}" font-weight="700">${esc(mX.name)}</text>
        </svg>
        <div class="map-ints">${keyItems}</div>
        ${every ? `<p class="cap">Comparisons across efforts carry the red Broken note further down this page. Point at a model to name its efforts.</p>` : ""}
        ${mapNamesHtml(M, "map-names-inline")}
        ${missing.length || noBar.length ? `<p class="cap">${missing.length ? `Not in this plot, for lack of a value on one of its two measures: ${missing.map((m) => esc(m.name)).join(", ")}. ` : ""}${noBar.length ? `No interval was reported with the value of ${noBar.map((m) => esc(m.name)).join(" and ")} on the ${esc(mX.name)}, so ${noBar.length === 1 ? "it has" : "they have"} no bar across.` : ""}</p>` : ""}
      </div>
      ${mX.outside || mY.outside ? `<p class="cap"><b>Exploratory external reference.</b> Epoch ECI values come from an 18 Nov snapshot and may have drifted; NCRI mixes CSV rows with third-party system-card numbers. Encoder ELO, Decoder ELO, PELO and the headline claims do not depend on external indexes. <a href="#audit-05-A5-F09">Audit finding A5-F09</a>, <a href="#audit-10-A10-F07">A10-F07</a>.</p>` : ""}
      <div class="map-model">${modelCardHtml("top")}</div>
    </div>`;
  }

  /* The models of the map, by developer, each with its symbol: in the rail beside the plot on a wide window, under the
     plot on a narrow one (the owner, 8 December 2026: "move the models on the right rail, make the ~model selection
     less verbose"). A model's top setting is written only where it is not max. */
  function mapNamesHtml(M, cls) {
    if (!M) return "";
    const onPlot = new Set(M.pts.map((p) => p.m.id));
    const rest = state.picked && onPlot.has(state.sel) ? state.sel : "";
    const order = (a, b) => (symbolOf.get(a.m.id)?.order ?? 99) - (symbolOf.get(b.m.id)?.order ?? 99);
    const blocks = LAB_ORDER.filter((l) => M.pts.some((p) => p.m.lab === l)).map((l) => `<div class="map-lab">
        <h4 style="color:${labColor(l)}">${esc(LAB_NAMES[l])}</h4>
        <div class="chips">${M.pts.filter((p) => p.m.lab === l).sort(order).map(({ m }) => {
          const s = symbolOf.get(m.id) || { shape: "circle", hollow: false };
          return `<button type="button" data-pick="${esc(m.id)}" aria-pressed="${m.id === rest}"><svg viewBox="-11 -11 22 22" width="22" height="22" aria-hidden="true">${symbolSvg(s.shape, s.hollow, labColor(m.lab), 0, 0, 1)}</svg><b>${esc(m.name)}</b>${m.top_setting && m.top_setting !== "max" ? `<span class="at">${esc(m.top_setting)}</span>` : ""}</button>`;
        }).join("")}</div>
      </div>`).join("");
    return `<div class="map-names ${cls}">
        <h3>Models</h3>
        <p class="map-names-note">At the top setting: max unless named.</p>
        ${blocks}
      </div>`;
  }

  /* The plot answers to the names under it and to its own points: pointing at either rings that model, writes its
     name beside the point and quiets the others. Leaving returns to the chosen model, if one is chosen. */
  function bindMap() {
    const svg = root.querySelector(".map-svg");
    if (!svg) return;
    const hl = svg.querySelector(".map-hl"), ring = hl.querySelector("circle"), tag = hl.querySelector("text");
    const vbW = svg.viewBox.baseVal.width;
    const show = (id) => {
      const p = id ? svg.querySelector(`.mp[data-pick="${CSS.escape(id)}"]`) : null;
      svg.classList.toggle("has-hl", Boolean(p));
      svg.querySelectorAll(".mp, .mb, .mt").forEach((el) => el.classList.toggle("on", Boolean(p) && (el.dataset.pick || el.dataset.for) === id));
      root.querySelectorAll(".map-names [data-pick]").forEach((b) => b.classList.toggle("on", Boolean(p) && b.dataset.pick === id));
      hl.toggleAttribute("hidden", !p);
      if (!p) return;
      const cx = Number(p.dataset.cx), cy = Number(p.dataset.cy), left = cx > vbW * 0.62;
      ring.setAttribute("cx", cx); ring.setAttribute("cy", cy);
      tag.textContent = p.dataset.name;
      tag.setAttribute("x", left ? cx - 22 : cx + 22); tag.setAttribute("y", cy + 5.5);
      tag.setAttribute("text-anchor", left ? "end" : "start");
    };
    const rest = () => show(svg.dataset.rest || "");
    root.querySelectorAll(".map-svg .mp, .map-names [data-pick]").forEach((el) => {
      el.addEventListener("mouseenter", () => show(el.dataset.pick));
      el.addEventListener("focus", () => show(el.dataset.pick));
      el.addEventListener("mouseleave", rest);
      el.addEventListener("blur", rest);
    });
    rest();
  }

  function effortSectionHtml() {
    const eff = core && core.effort;
    if (!eff) return "";
    const broken = eff.broken_effort;
    const common = eff.common;
    const effortCats = common ? EFFORT_ORDER.filter((e) => common.mean && common.mean[e]) : [];
    const effortSeries = common ? [
      { label: "PELO lift", color: "var(--accent)", points: effortCats.map((e) => common.mean?.[e] || null) },
      { label: "Encoder ELO lift", color: "var(--enc)", points: effortCats.map((e) => common.writer?.[e] || null) },
      { label: "Decoder ELO lift", color: "var(--lab-anthropic)", points: effortCats.map((e) => common.reader?.[e] || null) },
    ] : [];
    const status = (broken && broken.status) || "Broken";
    // the data's label ends with the status in brackets; the red word in front already says it
    const label = String((broken && broken.label) || "November effort comparison").replace(new RegExp(`\\s*\\(${status}\\)\\s*$`, "i"), "");
    return `<section class="col">
      ${common ? `
        <div class="card">
          <h3>Common effort gains across the ${models.length} models (relative to low effort)</h3>
          <div class="chart">
            ${legendHtml(effortSeries)}
            ${intervalChartSvg({
              cats: effortCats, series: effortSeries,
              yFmt: (v) => `${v > 0 ? "+" : ""}${Math.round(v * 10) / 10}`,
              xTitle: "Reasoning effort", aria: "Rating-point lift over low effort, by effort, for PELO, Encoder ELO and Decoder ELO",
              maxW: 1080,
            })}
          </div>
          <p class="cap">Rating-point lift on the one common scale (+40 pts = 10× odds), with 95% secret-resampling intervals. Hover a point for its value and its interval.</p>
        </div>
      ` : ""}
      ${broken ? `
        <section class="banner-red">
          <h3><span class="broken-mark">${esc(status)}:</span> ${esc(label)}</h3>
          <p>${esc(broken.summary || "")}</p>
          ${Array.isArray(broken.selected_cells) && broken.selected_cells.length ? `
            <details class="more"><summary>All ${broken.selected_cells.length} ceiling-selected model-effort cells</summary>
              <div class="body">${cutCellsHtml(broken.selected_cells, core)}</div>
            </details>
          ` : ""}
        </section>
      ` : ""}
    </section>`;
  }

  function draw(keepScroll = false, refocus = "") {
    const keepY = keepScroll ? window.scrollY : null;
    const M = sub === "map" ? mapModel() : null;
    root.innerHTML = `<div class="view ratings-view d-view">
      ${pageHead("Ratings", "Who plays best", `Every model on one scale. PELO is the mean of a model's Encoder ELO (its rating as writer) and Decoder ELO (as reader). 100 is the average of the ${intFmt(facts.released_models)} released models at low and high effort, and 40 points multiply the odds by ten. Select a model to see its card, its effort curve and its games.`)}
      <nav class="subtabs" aria-label="Ratings views">
        <a href="#ratings" aria-current="${sub === "rank" ? "page" : "false"}">Ranking</a>
        ${hasExternal ? `<a href="#map" aria-current="${sub === "map" ? "page" : "false"}">Correlates map (exploratory)</a>` : ""}
      </nav>
      <div class="rail-split">
        <div class="col">${sub === "map" ? mapHtml(M) : rankingHtml()}</div>
        <aside class="rail">${sub === "map" ? mapNamesHtml(M, "in-rail") : modelCardHtml(state.headline)}</aside>
      </div>
      ${effortSectionHtml()}
      ${pagerHtml("ratings")}
    </div>`;
    if (keepY != null) window.scrollTo(0, keepY);
    if (refocus) { const el = root.querySelector(refocus); if (el) el.focus({ preventScroll: true }); }      // the button pressed was drawn again

    root.querySelectorAll("[data-hl]").forEach((b) => b.addEventListener("click", () => { state.headline = b.dataset.hl; draw(true); }));
    root.querySelectorAll("[data-role]").forEach((b) => b.addEventListener("click", () => { state.role = b.dataset.role; draw(true); }));
    root.querySelectorAll("[data-lab]").forEach((b) => b.addEventListener("click", () => {
      const l = b.dataset.lab;
      if (state.hiddenLabs.has(l)) state.hiddenLabs.delete(l); else state.hiddenLabs.add(l);
      draw(true);
    }));
    const pick = (el) => {
      // choosing the open row again closes its card (the card under a row exists on narrow screens only)
      state.picked = !(state.picked && state.sel === el.dataset.pick && el.classList.contains("leader"));
      state.sel = el.dataset.pick;
      draw(true);
    };
    root.querySelectorAll("[data-pick]").forEach((el) => {
      el.addEventListener("click", () => pick(el));
      if (el.classList.contains("mp")) el.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); pick(el); } });
    });
    // the map's rows: choosing on one axis the measure the other axis shows swaps the two
    root.querySelectorAll("[data-mapx]").forEach((b) => b.addEventListener("click", () => {
      const v = b.dataset.mapx;
      if (v === state.my) state.my = state.mx;
      state.mx = v;
      draw(true, `[data-mapx="${v}"]`);
    }));
    root.querySelectorAll("[data-mapy]").forEach((b) => b.addEventListener("click", () => {
      const v = b.dataset.mapy;
      if (v === state.mx) state.mx = state.my;
      state.my = v;
      draw(true, `[data-mapy="${v}"]`);
    }));
    root.querySelectorAll("[data-mape]").forEach((b) => b.addEventListener("click", () => { state.every = b.dataset.mape === "every"; draw(true, `[data-mape="${b.dataset.mape}"]`); }));
    bindMap();
  }

  draw();
}
