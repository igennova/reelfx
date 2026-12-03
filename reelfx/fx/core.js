// reelfx 3D core: one Three.js scene drawn twice around the person cutout.
//   #back  canvas (under the cutout)  renders everything BEHIND the person plane (z < 0)
//   #front canvas (over the cutout)   renders everything IN FRONT of it        (z > 0)
// A clipping plane at z = 0 splits every mesh per pixel, so a ring or a helix can wrap around the body.
// Time comes from HyperFrames (hf-seek), never from the wall clock.
import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.181.2/+esm";
export { THREE };

export const FX = window.FX;                       // config written by the Python builder
window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {};
let _ready; window.__hf.buildReady["reelfx-" + FX.effect] = new Promise((r) => (_ready = r));
try { await Promise.all([document.fonts.load("900 120px Montserrat"), document.fonts.load("120px Anton")]); } catch (e) {}
export const W = FX.W, H = FX.H;
export const D = 10, FOV = 35;                     // camera distance / vertical fov
export const VH = 2 * D * Math.tan((FOV / 2) * Math.PI / 180), VW = VH * W / H;

function makeRenderer(id, keepFront) {
  const canvas = document.getElementById(id);
  const r = new THREE.WebGLRenderer({ canvas, alpha: FX.blend !== "screen", antialias: true, preserveDrawingBuffer: true });
  r.setPixelRatio(1); r.setSize(W, H, false);
  r.setClearColor(0x000000, FX.blend === "screen" ? 1 : 0);
  r.outputColorSpace = THREE.SRGBColorSpace;
  r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = FX.exposure || 1.0;
  r.localClippingEnabled = true;
  r.clippingPlanes = [new THREE.Plane(new THREE.Vector3(0, 0, keepFront ? 1 : -1), 0)];
  if (FX.bloom) {                                  // bloom: a blurred, downscaled copy of the canvas screened on top of it
    const g = document.createElement("canvas"); g.className = "fx"; g.width = Math.round(W / 3); g.height = Math.round(H / 3);
    canvas.after(g); r.userData = { glow: g.getContext("2d"), src: canvas };
  }
  return r;
}
export const back = makeRenderer("back", false);
export const front = makeRenderer("front", true);
export const scene = new THREE.Scene();
export const camera = new THREE.PerspectiveCamera(FOV, W / H, 0.1, 400);
camera.position.set(0, 0, D);

// ---------- helpers ----------
export const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export const smooth = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
export const easeOut = (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 3);
export const easeOutBack = (x, s = 1.7) => { x = clamp(x, 0, 1) - 1; return x * x * ((s + 1) * x + s) + 1; };
export function rnd(i, k = 0) { const v = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return v - Math.floor(v); }
export const toWorld = (px, py) => [(px / W - 0.5) * VW, -(py / H - 0.5) * VH];
export const px2w = (p) => p / H * VH;

// person track sampled from the matte: [t, cx, headTop, width] in px -> world units, interpolated
const TR = FX.track;
export function person(t) {
  let i = 0; while (i < TR.length - 2 && TR[i + 1][0] < t) i++;
  const a = TR[i], b = TR[Math.min(i + 1, TR.length - 1)];
  const u = b[0] > a[0] ? clamp((t - a[0]) / (b[0] - a[0]), 0, 1) : 0;
  const L = (k) => a[k] + (b[k] - a[k]) * u;
  const [x, top] = toWorld(L(1), L(2));
  const neck = a.length > 4 ? toWorld(0, L(4))[1] : top - px2w(L(3)) * 0.6;   // where the head meets the shoulders
  return { x, top, w: px2w(L(3)), neck, bottom: -VH / 2 };
}
// a smooth 0..1 "kick" for each beat (spin bursts, pulses)
export function kicks(t, beats, len = 0.6) { let s = 0; for (const b of beats) s += smooth((t - b) / len); return s; }
export function pulse(t, beats, len = 0.35) { let p = 0; for (const b of beats) { const x = (t - b) / len; if (x >= 0 && x < 1) p = Math.max(p, 1 - x); } return p; }

const texCache = {};
export function glowTexture(inner = "rgba(255,255,255,1)", outer = "rgba(255,255,255,0)") {
  const key = inner + outer; if (texCache[key]) return texCache[key];
  const c = document.createElement("canvas"); c.width = c.height = 128; const g = c.getContext("2d");
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(0.18, inner); gr.addColorStop(1, outer);
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return (texCache[key] = t);
}
export function textTexture(text, { font = "900 120px Montserrat, sans-serif", color = "#fff", stroke = null, pad = 24, glow = null } = {}) {
  const c = document.createElement("canvas"); const g = c.getContext("2d");
  g.font = font; const m = g.measureText(text);
  c.width = Math.ceil(m.width + pad * 2); c.height = Math.ceil(parseInt(font.match(/(\d+)px/)[1]) * 1.35 + pad * 2);
  g.font = font; g.textAlign = "center"; g.textBaseline = "middle";
  if (glow) { g.shadowColor = glow; g.shadowBlur = 30; }
  if (stroke) { g.lineWidth = 14; g.strokeStyle = stroke; g.lineJoin = "round"; g.strokeText(text, c.width / 2, c.height / 2); }
  g.fillStyle = color; g.fillText(text, c.width / 2, c.height / 2);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.userData = { aspect: c.width / c.height }; return t;
}
export function sprite(tex, size, color = 0xffffff, additive = true, opacity = 1) {
  const m = new THREE.SpriteMaterial({ map: tex, color, transparent: true, opacity, depthWrite: false, toneMapped: false,
    blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending });
  const s = new THREE.Sprite(m); const a = (tex.userData && tex.userData.aspect) || 1;
  s.scale.set(size * a, size, 1); s.userData.base = size; return s;
}

// ---------- run ----------
export function run(update) {
  const render = (t) => {
    update(t);
    back.render(scene, camera);
    front.render(scene, camera);
    if (FX.bloom) for (const r of [back, front]) {
      const g = r.userData.glow, w = g.canvas.width, h = g.canvas.height;
      g.globalCompositeOperation = "source-over"; g.filter = "none"; g.fillStyle = "#000"; g.fillRect(0, 0, w, h);
      g.globalCompositeOperation = "lighter";
      g.globalAlpha = FX.bloom; g.filter = `blur(${(w / 90).toFixed(1)}px)`; g.drawImage(r.userData.src, 0, 0, w, h);
      g.globalAlpha = FX.bloom * 0.7; g.filter = `blur(${(w / 30).toFixed(1)}px)`; g.drawImage(r.userData.src, 0, 0, w, h);
      g.globalAlpha = 1;
    }
  };
  // compile every material up front (also for objects that first appear mid-clip), so no program is built mid-seek
  const hidden = []; scene.traverse((o) => { if (!o.visible) { hidden.push(o); o.visible = true; } });
  back.compile(scene, camera); front.compile(scene, camera);
  hidden.forEach((o) => (o.visible = false));
  window.addEventListener("hf-seek", (e) => render(e.detail.time));
  render(window.__hfThreeTime || 0);
  _ready();
}
