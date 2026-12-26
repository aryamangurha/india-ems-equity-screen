// Small helpers shared by all five projects. No libraries.
const $ = (q, root = document) => root.querySelector(q);
const $$ = (q, root = document) => [...root.querySelectorAll(q)];
const CALM = matchMedia("(prefers-reduced-motion: reduce)").matches;
const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

// svg("circle", {r: 4}, parent) creates, sets and appends in one go
function svg(tag, attrs = {}, parent) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) k === "text" ? (e.textContent = v) : e.setAttribute(k, v);
  if (parent) parent.append(e);
  return e;
}

const scale = (d0, d1, r0, r1) => x => r0 + (x - d0) / (d1 - d0) * (r1 - r0);
const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
const lerp = (a, b, t) => a + (b - a) * t;
const sum = xs => xs.reduce((a, b) => a + b, 0);

// numbers, with Indian digit grouping
const num = (x, d = 0) => x.toLocaleString("en-IN", { minimumFractionDigits: d, maximumFractionDigits: d }).replace("-", "−");
const pct = (x, d = 1) => num(x * 100, d) + "%";
const rupees = x => (x < 0 ? "−" : "") + "₹" + Math.round(Math.abs(x)).toLocaleString("en-IN");

// run fn(0..1) over ms with an ease-out, or jump to the end if motion is off
function tween(ms, fn, done) {
  if (CALM || ms <= 0) { fn(1); done?.(); return () => {}; }
  let raf, start = performance.now();
  const step = now => {
    const t = Math.min((now - start) / ms, 1);
    fn(1 - (1 - t) ** 3);
    t < 1 ? (raf = requestAnimationFrame(step)) : done?.();
  };
  raf = requestAnimationFrame(step);
  return () => cancelAnimationFrame(raf);
}

// one tooltip for the page
const tip = (() => {
  const box = document.createElement("div");
  box.id = "tip"; box.setAttribute("role", "status");
  addEventListener("DOMContentLoaded", () => document.body.append(box));
  return {
    show(html, x, y) {
      box.innerHTML = html; box.classList.add("on");
      const r = box.getBoundingClientRect();
      box.style.left = clamp(x + 16, 8, innerWidth - r.width - 8) + "px";
      box.style.top = (y - r.height - 14 < 8 ? y + 22 : y - r.height - 14) + "px";
    },
    hide() { box.classList.remove("on"); },
  };
})();

// a canvas that is sharp on every screen; returns [context, width, height]
function sharp(canvas) {
  const w = canvas.clientWidth, h = canvas.clientHeight, k = Math.min(devicePixelRatio || 1, 2);
  canvas.width = w * k; canvas.height = h * k;
  const c = canvas.getContext("2d");
  c.setTransform(k, 0, 0, k, 0, 0);
  return [c, w, h];
}

function onResize(fn) {
  let w = innerWidth, id;
  addEventListener("resize", () => { if (innerWidth === w) return; w = innerWidth; clearTimeout(id); id = setTimeout(fn, 120); });
}

// links are plain HTML. When the page is opened on a computer, the portfolio link goes to the neighbouring folder
if (location.protocol === "file:" || ["localhost", "127.0.0.1"].includes(location.hostname))
  addEventListener("DOMContentLoaded", () => $$("[data-home]").forEach(a => a.href = "../../aryamangurha.github.io/index.html"));
