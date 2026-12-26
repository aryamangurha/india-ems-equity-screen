const GOLD = "#f0b13a", COLORS = [0, 1, 2, 3, 4].map(i => css("--c" + i));
let set = "ems", weights = DATA.weights.map(w => w * 100);
const companies = () => DATA[set];

// ------------------------------------------------------------------ the title, routed like a circuit board
// letters on a 60 x 100 grid, corners cut at 45 degrees the way a real trace turns
const GLYPH = {
  F: ["M60 0H14L0 14V100", "M0 52H44"], I: ["M0 0V100"], T: ["M0 0H60", "M30 0V100"], E: ["M60 0H14L0 14V86L14 100H60", "M0 50H46"],
  N: ["M0 100V14L14 0H46L60 14V100"], B: ["M0 50V0H40L52 12V38L40 50H0V100H46L60 86V64L46 50"], O: ["M30 0H46L60 14V86L46 100H14L0 86V14L14 0H30"],
  A: ["M0 100V14L14 0H46L60 14V100", "M0 60H60"], R: ["M0 100V0H46L60 14V40L46 54H0", "M34 54L60 80V100"], D: ["M0 50V0H42L60 18V82L42 100H0V50"],
  S: ["M60 0H14L0 14V36L14 50H46L60 64V86L46 100H0"], M: ["M0 100V14L14 0H26L38 14L50 0H62L76 14V100", "M38 14V62"], Q: ["M30 0H46L60 14V86L46 100H14L0 86V14L14 0H30", "M36 74L62 102"],
  U: ["M0 0V86L14 100H46L60 86V0"], Y: ["M0 0V34L16 50H44L60 34V0", "M30 50V100"], C: ["M60 0H14L0 14V86L14 100H60"],
};
function drawTitle() {
  const box = $("#title"), W = box.clientWidth, H = box.clientHeight;
  box.replaceChildren(); box.setAttribute("viewBox", `0 0 ${W} ${H}`);
  // background: traces that wander across the board and stop at a via
  let seed = 7;
  const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, g = svg("g", { fill: "none", stroke: "#0b6b75", "stroke-width": Math.max(3, W / 300), "stroke-linecap": "round", "stroke-linejoin": "round" }, box), q = Math.max(9, W / 110);
  const taken = new Set(), free = (x, y) => !taken.has(Math.round(x / q) + "," + Math.round(y / q));
  for (let k = 0; k < 90; k++) {
    let x = Math.round(rnd() * W / q) * q, y = Math.round(rnd() * H / q) * q, dir = Math.floor(rnd() * 8), d = `M${x} ${y}`, n = 0;
    if (!free(x, y)) continue;
    taken.add(Math.round(x / q) + "," + Math.round(y / q));
    svg("circle", { cx: x, cy: y, r: q * .3, fill: "#00545e" }, g);
    for (let step = 0; step < 34; step++) {
      if (step % 7 === 6) dir = (dir + (rnd() < .5 ? 1 : 7)) % 8;
      const a = dir * Math.PI / 4, nx = x + Math.round(Math.cos(a)) * q, ny = y + Math.round(Math.sin(a)) * q;
      if (!free(nx, ny)) break;
      x = nx; y = ny; n++; d += `L${x} ${y}`; taken.add(Math.round(x / q) + "," + Math.round(y / q));
    }
    if (n > 2) { svg("path", { d }, g); svg("circle", { cx: x, cy: y, r: q * .3, fill: "#00545e" }, g); }
  }
  const lines = W > 700 ? ["INDIAN EMS", "EQUITY SCREEN"] : ["INDIAN EMS", "EQUITY", "SCREEN"], wide = c => ({ I: 0, M: 76, " ": 24 })[c] ?? 60, gap = 34, pitch = 138;
  const len = s => sum([...s].map(wide)) + gap * (s.length - 1), k = Math.min(W / (Math.max(...lines.map(len)) + 28), (H - 8) / (pitch * lines.length - 10));
  const word = svg("g", { fill: "none", "stroke-linejoin": "round", "stroke-linecap": "round" }, box);
  lines.forEach((s, row) => {
    let x = 0;
    for (const ch of s) {
      const t = svg("g", { transform: `translate(${(13 + x) * k} ${(13 + row * pitch) * k}) scale(${k})` }, word);
      for (const d of GLYPH[ch] ?? []) {
        svg("path", { d, stroke: "#003f47", "stroke-width": 25, transform: "translate(2.5 3.5)" }, t);
        svg("path", { d, stroke: GOLD, "stroke-width": 19 }, t);
        svg("path", { d, stroke: "#00545e", "stroke-width": 8 }, t);
        svg("path", { d, stroke: GOLD, "stroke-width": 2.6 }, t);
        if (!CALM) {                                    // a signal running down the middle of each trace
          const p = svg("path", { d, stroke: "#fffbe6", "stroke-width": 4.6, pathLength: 100, "stroke-dasharray": "5 200" }, t);
          p.animate([{ strokeDashoffset: 6 }, { strokeDashoffset: -101 }], { duration: 1500, delay: x * 6 + row * 900, iterations: Infinity, endDelay: 0, easing: "linear" });
        }
      }
      x += wide(ch) + gap;
    }
  });
}

// ------------------------------------------------------------------ scoring, the same rule as screen.py
function score(c) {
  let top = 0, w = 0;
  c.pillars.forEach((p, i) => { if (p !== null) { top += p * weights[i]; w += weights[i]; } });
  return w ? top / w : 0;
}
$("#dials").innerHTML = DATA.pillars.map((p, i) => `<div class="dial"><label for="p${i}">${p}</label><output id="p${i}Out"></output><input id="p${i}" type="range" min="0" max="60" step="5" style="--thumb: var(--c${i})"></div>`).join("");
DATA.pillars.forEach((_, i) => $("#p" + i).oninput = e => { weights[i] = +e.target.value; rank(); });
$$("[data-w]").forEach(b => b.onclick = () => { weights = b.dataset.w.split(",").map(Number); rank(); });

let rows = new Map();
function build() {
  rows = new Map();
  $("#rows").replaceChildren(...companies().map(c => {
    const li = document.createElement("li");
    li.className = "co";
    li.innerHTML = `<span class="n num"></span><span class="chip">${c.name}</span><span class="track">${c.pillars.map((_, i) => `<i style="background:var(--c${i})"></i>`).join("")}</span><span class="s num"></span><span class="leds">${c.gates.map(g => `<i class="${g ? "on" : ""}"></i>`).join("")}</span>`;
    li.onpointermove = li.onpointerdown = e => {
      const i = e.target.closest(".track") ? [...e.target.closest(".track").children].indexOf(e.target) : -1;
      tip.show(i >= 0 ? `<b>${DATA.pillars[i]}</b>${c.pillars[i] === null ? "No data" : `Percentile rank ${num(c.pillars[i])}`}` : `<b>${c.name}</b>${c.makes}<br>` + DATA.gates.map((g, k) => `${c.gates[k] ? "✓" : "✗"} ${g}`).join("<br>"), e.clientX, e.clientY);
    };
    li.onpointerleave = () => tip.hide();
    rows.set(c, li);
    return li;
  }));
}
function rank() {
  const total = sum(weights) || 1, order = companies().map(c => [c, score(c)]).sort((a, b) => b[1] - a[1]), h = innerWidth > 800 ? 50 : 74;
  weights.forEach((w, i) => { $("#p" + i).value = w; $(`#p${i}Out`).textContent = pct(w / total, 0); });
  $("#rows").style.height = order.length * h + "px";
  order.forEach(([c, s], r) => {
    const li = rows.get(c), have = sum(c.pillars.map((p, i) => p === null ? 0 : weights[i])) || 1;
    li.style.transform = `translateY(${r * h}px)`;
    $(".n", li).textContent = r + 1; $(".s", li).textContent = num(s);
    $$(".track i", li).forEach((seg, i) => seg.style.width = (c.pillars[i] ?? 0) * weights[i] / have + "%");
    li.setAttribute("aria-label", `${r + 1}. ${c.name}, score ${num(s)}, passes ${c.gates.filter(Boolean).length} of 5 filters`);
  });
  // keep the reading order the same as the order on screen
  $("#rows").append(...order.map(([c]) => rows.get(c)));
}

// ------------------------------------------------------------------ cash conversion
function drawCash() {
  const s = DATA.sector[set], list = companies().filter(c => c.cash_conversion !== null).sort((a, b) => b.cash_conversion - a.cash_conversion), pass = list.filter(c => c.cash_conversion >= .5).length;
  $("#cashTitle").textContent = `Aggregate operating cash flow was ${pct(s.share)} of EBITDA over three years.`;
  $("#cashText").textContent = `The ${list.length} companies reported EBITDA of ₹${num(s.ebitda)} crore and operating cash flow of ₹${num(s.cash)} crore. Excluding ${s.biggest}, the largest contributor, the ratio is ${pct(s.share_without_biggest)}. Capital expenditure over the same period was ₹${num(s.capex)} crore. Companies with a ratio of 50% or more: ${pass}.`;
  $("#cashWhy").textContent = `Income tax accounts for ₹${num(s.tax)} crore of the difference. Receivables and inventory, net of payables, increased by ₹${num(s.stuck)} crore.`;
  const box = $("#cash"), W = box.clientWidth, H = box.clientHeight, h = (H - 30) / list.length, L = W < 500 ? 118 : 140;
  const lo = Math.min(-.2, ...list.map(c => Math.max(c.cash_conversion, -1.4))), hi = Math.max(1, ...list.map(c => c.cash_conversion)), x = scale(lo, hi, L + 44, W - 44);
  box.replaceChildren(); box.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg("line", { x1: x(.5), x2: x(.5), y1: 24, y2: H, stroke: "#062f35", "stroke-width": 2.5, "stroke-dasharray": "1 7", "stroke-linecap": "round" }, box);
  svg("text", { x: x(.5), y: 15, "text-anchor": "middle", "font-weight": 700, text: "50%" }, box);
  list.forEach((c, i) => {
    const v = Math.max(c.cash_conversion, -1.4), y = 30 + i * h + h / 2, good = v >= .5;
    svg("text", { x: 0, y: y + 5, "font-weight": good ? 700 : 400, text: c.name }, box);
    svg("rect", { x: Math.min(x(0), x(v)), width: Math.max(2, Math.abs(x(v) - x(0))), y: y - h * .3, height: h * .6, fill: v < 0 ? "#b3261e" : "#062f35", "fill-opacity": v < 0 || good ? 1 : .45 }, box);
    svg("text", { x: v < 0 ? x(v) - 7 : x(v) + 7, y: y + 5, "text-anchor": v < 0 ? "end" : "start", "font-weight": 700, stroke: "#f0b13a", "stroke-width": 6, "paint-order": "stroke", text: pct(c.cash_conversion, 0) }, box);
  });
  svg("line", { x1: x(0), x2: x(0), y1: 24, y2: H, stroke: "#062f35", "stroke-width": 2.5 }, box);
}

// ------------------------------------------------------------------ valuation against growth
function drawGrowth() {
  const box = $("#growth"), W = box.clientWidth, H = box.clientHeight, list = companies().filter(c => c.ev_ebitda && c.sales_cagr !== null && c.ev_ebitda < 150);
  const xs = list.map(c => c.sales_cagr), x = scale(Math.min(0, ...xs) - .02, Math.max(...xs) + .05, 46, W - 14), y = scale(0, Math.max(...list.map(c => c.ev_ebitda)) * 1.12, H - 50, 26), top = Math.max(...list.map(c => c.mcap));
  box.replaceChildren(); box.setAttribute("viewBox", `0 0 ${W} ${H}`);
  for (let v = 0; y(v) > 30; v += 20) { svg("line", { x1: 46, x2: W, y1: y(v), y2: y(v), stroke: "#f6f3e2", "stroke-opacity": v ? .2 : 1, "stroke-width": 2 }, box); svg("text", { x: 36, y: y(v) + 5, "text-anchor": "end", text: v }, box); }
  for (let v = 0; v <= Math.max(...xs) + .04; v += .1) if (x(v) < W - 20) svg("text", { x: x(v), y: H - 26, "text-anchor": "middle", text: num(v * 100) + "%" }, box);
  svg("text", { x: (W + 46) / 2, y: H - 3, "text-anchor": "middle", "font-weight": 700, text: "Annual sales growth over three years" }, box);
  svg("text", { x: 46, y: 14, "font-weight": 700, text: "EV / EBITDA" }, box);
  const placed = [], big = W < 500 ? 34 : 52;
  const marks = list.slice().sort((a, b) => b.mcap - a.mcap).map(c => ({ c, r: 5 + big * Math.sqrt(c.mcap / top), x: x(c.sales_cagr), y: y(c.ev_ebitda) }));
  for (const m of marks) {
    const g = svg("g", {}, box);
    svg("circle", { cx: m.x, cy: m.y, r: m.r, fill: GOLD, "fill-opacity": .88, stroke: "#00545e", "stroke-width": 2 }, g);
    svg("circle", { cx: m.x, cy: m.y, r: Math.max(2, m.r * .26), fill: "#00545e" }, g);
    g.onpointermove = e => tip.show(`<b>${m.c.name}</b>${m.c.makes}<br>Sales growth ${pct(m.c.sales_cagr, 0)} a year<br>EV / EBITDA ${num(m.c.ev_ebitda, 1)}x<br>Market cap ₹${num(m.c.mcap)} crore`, e.clientX, e.clientY);
    g.onpointerleave = () => tip.hide();
  }
  // a name goes to whichever side has room, or is left to the tooltip
  for (const m of marks) for (const [dx, dy, a] of [[m.r + 6, 5, "start"], [-m.r - 6, 5, "end"], [0, -m.r - 7, "middle"], [0, m.r + 18, "middle"]]) {
    const w = m.c.name.length * 8.2, X = m.x + dx, Y = m.y + dy, x0 = a === "start" ? X : a === "end" ? X - w : X - w / 2, b = [x0 - 3, Y - 14, x0 + w + 3, Y + 5];
    const hit = b[0] < 48 || b[2] > W || placed.some(p => b[0] < p[2] && b[2] > p[0] && b[1] < p[3] && b[3] > p[1]) || marks.some(o => o !== m && b[0] < o.x + o.r && b[2] > o.x - o.r && b[1] < o.y + o.r && b[3] > o.y - o.r);
    if (!hit) { svg("text", { x: X, y: Y, "text-anchor": a, text: m.c.name }, box); placed.push(b); break; }
  }
  const median = a => { const s = a.slice().sort((p, q) => p - q), n = s.length; return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; };
  $("#growthText").textContent = `Median EV / EBITDA is ${num(median(list.map(c => c.ev_ebitda)), 1)}x and median sales growth is ${pct(median(xs), 0)} a year, for the ${list.length} companies with positive EBITDA.`;
}

// ------------------------------------------------------------------ rank ranges
function drawOpinion() {
  const box = $("#opinion"), W = box.clientWidth, H = box.clientHeight, list = companies().slice().sort((a, b) => b.top3_share - a.top3_share || a.best_rank - b.best_rank), n = list.length, h = (H - 34) / n, L = W < 500 ? 120 : 165, x = scale(1, n, L, W - 20);
  box.replaceChildren(); box.setAttribute("viewBox", `0 0 ${W} ${H}`);
  for (const v of [1, 5, 10, n]) { svg("text", { x: x(v), y: 16, "text-anchor": "middle", "font-weight": 700, text: v === 1 ? "1st" : v + "th" }, box); svg("line", { x1: x(v), x2: x(v), y1: 26, y2: H, stroke: "#f6f3e2", "stroke-opacity": .16, "stroke-width": 2 }, box); }
  list.forEach((c, i) => {
    const y = 34 + i * h + h / 2, a = x(c.best_rank), b = x(c.worst_rank), col = c.top3_share > .5 ? GOLD : "#4f9aa1";
    svg("text", { x: 0, y: y + 5, "font-weight": c.top3_share > .5 ? 700 : 400, text: c.name }, box);
    svg("line", { x1: a, x2: b, y1: y, y2: y, stroke: col, "stroke-width": 6 }, box);
    for (const p of [a, b]) svg("circle", { cx: p, cy: y, r: 6.5, fill: "#003f47", stroke: col, "stroke-width": 5 }, box);
    const hit = svg("rect", { x: 0, y: y - h / 2, width: W, height: h, fill: "transparent" }, box);
    hit.onpointermove = e => tip.show(`<b>${c.name}</b>Ranked in the top three in ${pct(c.top3_share, 0)} of simulations`, e.clientX, e.clientY);
    hit.onpointerleave = () => tip.hide();
  });
  $("#opinionText").textContent = `${list[0].name} ranks in the top three in ${pct(list[0].top3_share, 0)} of simulations and ${list[1].name} in ${pct(list[1].top3_share, 0)}. The order below them depends heavily on the weights.`;
}

// ------------------------------------------------------------------ table
for (const c of [...DATA.ems, ...DATA.all]) { c.score = score(c); c.passed = c.gates.filter(Boolean).length; }   // at the default weights
const T = [["name", "Company"], ["score", "Score, default weights", v => num(v, 1)], ["passed", "Filters passed, of 5", v => num(v)], ["mcap", "Market cap", v => num(v)], ["sales", "Sales", v => num(v)], ["ebitda_margin", "EBITDA margin", v => pct(v)], ["sales_cagr", "Sales growth a year, 3 years", v => pct(v, 0)], ["roce", "ROCE", v => pct(v)],
  ["cash_conversion", "OCF / EBITDA, 3 years", v => pct(v, 0)], ["working_capital_days", "Working capital, days", v => num(v)], ["net_debt_to_ebitda", "Net debt / EBITDA", v => num(v, 1)], ["pe", "P/E", v => num(v, 1)], ["ev_ebitda", "EV / EBITDA", v => num(v, 1)],
  ["return_12_1", "12-month return excluding latest month", v => pct(v, 0)], ["volatility", "Annual volatility", v => pct(v, 0)], ["beta", "Beta to Nifty 50", v => num(v, 2)], ["traded_cr", "Traded value a day", v => num(v, 1)]];
let sort = ["mcap", -1];
function drawTable() {
  $("#table thead").innerHTML = "<tr>" + T.map(([k, h]) => `<th class="${k === "name" ? "" : "r"}" ${sort[0] === k ? `aria-sort="${sort[1] < 0 ? "descending" : "ascending"}"` : ""}><button data-k="${k}">${h}</button></th>`).join("") + "</tr>";
  const list = companies().slice().sort((a, b) => { const p = a[sort[0]], q = b[sort[0]]; return p === null ? 1 : q === null ? -1 : (p > q ? 1 : p < q ? -1 : 0) * sort[1]; });
  $("#table tbody").innerHTML = list.map(c => "<tr>" + T.map(([k, , f]) => `<td class="${f ? "r" : ""}">${f ? c[k] === null ? (k === "pe" ? "loss" : "no data") : f(c[k]) : c[k]}</td>`).join("") + "</tr>").join("");
  $$("#table th button").forEach(b => b.onclick = () => { const k = b.dataset.k; sort = [k, sort[0] === k ? -sort[1] : k === "name" ? 1 : -1]; drawTable(); $(`#table [data-k=${k}]`).focus(); });
}

$("#asof").textContent = `Prices to ${DATA.asOf}. Company figures cover the last twelve months where Yahoo Finance reports them, and otherwise the year to March 2026.`;
{ const d = DATA.ems.find(c => c.name === "Dixon"); $("#vendor").textContent = `Yahoo Finance reported an enterprise value of ₹${num(d.yahoo_ev)} crore for Dixon. Recalculating it as market capitalisation plus debt and minority interest, less cash, gives ₹${num(d.ev)} crore. For this reason all ratios are calculated from the statements and the current price.`; }

const LEDE = { ems: $("#lede").textContent, all: "Fundamental screen of the 15 largest companies in a wider list of 30 Indian electronics hardware companies, including own-brand, defence and telecom equipment makers, using Yahoo Finance data to 24 December 2026." };
const all = () => { $("#lede").textContent = LEDE[set]; build(); rank(); drawCash(); drawGrowth(); drawOpinion(); drawTable(); };
$("#group").onchange = e => { set = e.target.value; all(); };
drawTitle(); all();
onResize(() => { drawTitle(); rank(); drawCash(); drawGrowth(); drawOpinion(); });
