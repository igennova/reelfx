// SKELETON X-RAY — an airport-scanner sweep turns the shot into an X-ray: the room goes dark, the body becomes a
// glowing negative, and a skeleton (skull, neck, collarbones, spine, ribcage, arm and hand bones) is drawn on the
// speaker's tracked pose (MediaPipe landmarks from the Python builder). The sweep/flicker timing lives in GSAP.
import { FX, run, W, H, clamp } from "./core.js";

const P = FX.pose || { fps: 15, frames: [] };
const cv = document.getElementById("bones"), g = cv.getContext("2d");
const GLOW = FX.colors[0], BONE = "rgba(214,244,255,0.78)", EDGE = "rgba(240,252,255,0.95)", HOLE = "rgba(2,10,22,0.85)";

// fill gaps (frames where tracking was lost) with the nearest tracked frame
const F = P.frames.slice();
for (let i = 0, last = null; i < F.length; i++) { if (F[i]) last = F[i]; else F[i] = last; }
for (let i = F.length - 1, nxt = null; i >= 0; i--) { if (P.frames[i]) nxt = P.frames[i]; else if (!F[i]) F[i] = nxt; }

function pose(t) {                                   // interpolated + lightly smoothed landmarks in px
  if (!F.length || !F[0]) return null;
  const f = clamp(t * P.fps, 0, F.length - 1), i = Math.floor(f), u = f - i;
  const pick = (k) => F[clamp(k, 0, F.length - 1)];
  const a = pick(i), b = pick(i + 1), am = pick(i - 1), bp = pick(i + 2);
  return a.map((p, j) => {
    const x = (am[j][0] + 2 * ((1 - u) * p[0] + u * b[j][0]) + bp[j][0]) / 4, y = (am[j][1] + 2 * ((1 - u) * p[1] + u * b[j][1]) + bp[j][1]) / 4;
    return { x: x * W, y: y * H, v: (1 - u) * p[2] + u * b[j][2] };
  });
}
const mid = (a, b) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, v: Math.min(a.v, b.v) });
const lerp = (a, b, u) => ({ x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u });
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);

function bone(a, b, w, alpha = 1) {                  // a long bone: shaft + knobbly ends
  if (alpha <= 0.02) return;
  g.globalAlpha = alpha; g.lineCap = "round"; g.strokeStyle = BONE; g.fillStyle = BONE;
  g.lineWidth = w; g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(b.x, b.y); g.stroke();
  for (const p of [a, b]) { g.beginPath(); g.arc(p.x, p.y, w * 0.85, 0, Math.PI * 2); g.fill(); }
  g.globalAlpha = 1;
}
function pair(a, b, w, alpha) {                      // forearm: radius + ulna side by side
  const dx = b.y - a.y, dy = a.x - b.x, L = Math.hypot(dx, dy) || 1, o = w * 0.75;
  bone({ x: a.x + dx / L * o, y: a.y + dy / L * o }, { x: b.x + dx / L * o * 0.6, y: b.y + dy / L * o * 0.6 }, w * 0.6, alpha);
  bone({ x: a.x - dx / L * o, y: a.y - dy / L * o }, { x: b.x - dx / L * o * 0.6, y: b.y - dy / L * o * 0.6 }, w * 0.55, alpha);
}

function skull(L, s) {
  const le = L[7], re = L[8], nose = L[0];
  const c = { x: (le.x + re.x) / 2 * 0.6 + nose.x * 0.4, y: (le.y + re.y) / 2 };
  const ang = Math.atan2(re.y - le.y, re.x - le.x) + (re.x < le.x ? Math.PI : 0);
  g.save(); g.translate(c.x, c.y); g.rotate(ang);
  // translucent bone: denser (brighter) at the rim, thinner in the middle, like a real radiograph
  const cr = g.createRadialGradient(0, -s * 0.2, s * 0.1, 0, -s * 0.22, s * 0.62);
  cr.addColorStop(0, "rgba(170,225,245,0.35)"); cr.addColorStop(0.75, "rgba(200,238,252,0.6)"); cr.addColorStop(1, "rgba(240,252,255,0.95)");
  g.fillStyle = cr; g.beginPath(); g.ellipse(0, -s * 0.22, s * 0.5, s * 0.58, 0, 0, Math.PI * 2); g.fill();     // cranium
  g.strokeStyle = EDGE; g.lineWidth = s * 0.03; g.stroke();
  g.lineWidth = s * 0.05; g.strokeStyle = BONE;                                                                    // cheekbones
  for (const sg of [-1, 1]) { g.beginPath(); g.arc(sg * s * 0.26, s * 0.1, s * 0.16, Math.PI * (sg < 0 ? 0.6 : -0.1), Math.PI * (sg < 0 ? 1.1 : 0.4)); g.stroke(); }
  const jw = g.createLinearGradient(0, s * 0.2, 0, s * 0.56); jw.addColorStop(0, "rgba(200,238,252,0.5)"); jw.addColorStop(1, "rgba(240,252,255,0.9)");
  g.fillStyle = jw; g.beginPath(); g.ellipse(0, s * 0.3, s * 0.31, s * 0.24, 0, 0.05, Math.PI - 0.05); g.fill();  // jaw
  g.strokeStyle = EDGE; g.lineWidth = s * 0.025; g.stroke();
  g.restore();
  // face holes are placed on the real eye / nose landmarks, so the skull turns with the head
  g.fillStyle = HOLE;
  for (const e of [L[2], L[5]]) { g.beginPath(); g.ellipse(e.x, e.y, s * 0.15, s * 0.12, ang, 0, Math.PI * 2); g.fill(); }
  g.beginPath(); g.moveTo(nose.x, nose.y - s * 0.08); g.lineTo(nose.x - s * 0.07, nose.y + s * 0.07); g.lineTo(nose.x + s * 0.07, nose.y + s * 0.07); g.closePath(); g.fill();
  const m = mid(L[9], L[10]);                       // teeth along the mouth line
  g.strokeStyle = HOLE; g.lineWidth = s * 0.025;
  for (let k = -3; k <= 3; k++) { const x = m.x + k * s * 0.055; g.beginPath(); g.moveTo(x, m.y - s * 0.05); g.lineTo(x, m.y + s * 0.06); g.stroke(); }
  g.beginPath(); g.moveTo(m.x - s * 0.2, m.y); g.lineTo(m.x + s * 0.2, m.y); g.stroke();
  return { x: c.x, y: c.y + s * 0.45 };             // skull base
}

function draw(t) {
  g.clearRect(0, 0, W, H);
  const L = pose(t);
  if (!L) return;
  const ls = L[11], rs = L[12], sw = Math.max(dist(ls, rs), W * 0.12);
  const s = Math.max(dist(L[7], L[8]) * 1.2, sw * 0.38);           // skull size
  const ms = mid(ls, rs);
  g.shadowColor = GLOW; g.shadowBlur = 22;
  const base = skull(L, s);
  // neck: cervical vertebrae from the skull base down to between the shoulders
  for (let k = 0; k < 5; k++) { const p = lerp(base, ms, (k + 0.5) / 5); g.fillStyle = BONE; g.beginPath(); g.ellipse(p.x, p.y, sw * 0.05, sw * 0.03, 0, 0, Math.PI * 2); g.fill(); }
  // spine: towards the hips if visible, else straight down the frame from the shoulder line
  const hips = mid(L[23], L[24]);
  const down = hips.v > 0.5 && hips.y > ms.y && hips.y < H * 0.97 ? hips : { x: ms.x + (ms.x - base.x) * 0.2, y: ms.y + sw * 1.6 };
  const n = 12;
  for (let k = 0; k < n; k++) { const p = lerp(ms, down, k / n); g.fillStyle = BONE; g.beginPath(); g.roundRect(p.x - sw * 0.045, p.y, sw * 0.09, sw * 0.07, sw * 0.02); g.fill(); }
  // ribcage: arcs from the spine curving round the chest, narrowing towards the bottom
  g.strokeStyle = BONE; g.lineCap = "round";
  for (let k = 0; k < 8; k++) {
    const u = (k + 1) / 10, p = lerp(ms, down, u * 0.62), wR = sw * (0.42 + 0.08 * Math.sin(u * Math.PI)) * (1 - u * 0.25);
    g.lineWidth = sw * 0.02;
    for (const sg of [-1, 1]) { g.beginPath(); g.moveTo(p.x, p.y); g.bezierCurveTo(p.x + sg * wR * 0.6, p.y - sw * 0.08, p.x + sg * wR, p.y + sw * 0.02, p.x + sg * wR * 0.85, p.y + sw * 0.16); g.stroke(); }
  }
  g.lineWidth = sw * 0.05; g.beginPath(); g.moveTo(ms.x, ms.y + sw * 0.05); g.lineTo(lerp(ms, down, 0.45).x, lerp(ms, down, 0.45).y); g.stroke();   // sternum
  // collarbones + arms (faded by how sure the tracker is)
  for (const [sh, el, wr, idx, pk, th] of [[ls, L[13], L[15], L[19], L[17], L[21]], [rs, L[14], L[16], L[20], L[18], L[22]]]) {
    bone({ x: ms.x, y: ms.y + sw * 0.03 }, sh, sw * 0.04, 1);
    const va = clamp((el.v - 0.25) / 0.4, 0, 1), vb = clamp((wr.v - 0.25) / 0.4, 0, 1) * va;
    bone(sh, el, sw * 0.05, va);
    pair(el, wr, sw * 0.045, vb);
    for (const f of [idx, pk, th]) bone(wr, lerp(wr, f, 1.25), sw * 0.025, vb * clamp((f.v - 0.2) / 0.4, 0, 1));
  }
  if (hips.v > 0.5 && hips.y < H * 0.97) { g.lineWidth = sw * 0.06; g.beginPath(); g.ellipse(hips.x, hips.y, sw * 0.38, sw * 0.18, 0, Math.PI * 1.05, Math.PI * 1.95); g.stroke(); }
  g.shadowBlur = 0;
}

run((t) => draw(t));
