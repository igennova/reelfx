// COMIC PANELS — the clip's own key moments become inked comic panels (halftone, caption boxes, starbursts)
// that burst out from behind the speaker on each key word, spin into place in 3D and stack up behind them.
import { THREE, FX, scene, run, person, kicks, pulse, smooth, easeOutBack, easeOut, rnd, VH, VW, clamp } from "./core.js";

const YEL = FX.colors[0], RED = FX.colors[1];
const words = (FX.words || []).slice(0, FX.panels.length);
const SLOTS = [[-0.27, 0.27], [0.28, 0.31], [-0.31, -0.02], [0.3, 0.02], [0.0, 0.39], [-0.05, 0.16]];
const loader = new THREE.ImageLoader();

function burst(g, cx, cy, r1, r2, n, fill) {
  g.beginPath();
  for (let i = 0; i < n * 2; i++) { const a = (i / (n * 2)) * Math.PI * 2, r = i % 2 ? r2 : r1 * (0.85 + 0.3 * rnd(i, 7)); g.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r); }
  g.closePath(); g.fillStyle = fill; g.fill(); g.lineWidth = 8; g.strokeStyle = "#000"; g.stroke();
}
function panelCanvas(img, word, i) {
  const S = 640, c = document.createElement("canvas"); c.width = c.height = S; const g = c.getContext("2d");
  g.fillStyle = "#fff"; g.fillRect(0, 0, S, S);
  const P = 22, w = S - P * 2;
  const sw = img.width, sh = Math.min(img.height, img.width);                  // square crop, top-weighted (faces)
  g.save(); g.beginPath(); g.rect(P, P, w, w); g.clip();
  g.filter = "contrast(1.45) saturate(1.7) brightness(1.05)";
  g.drawImage(img, 0, (img.height - sh) / 2, sw, sh, P, P, w, w); g.filter = "none";
  g.globalCompositeOperation = "multiply"; g.fillStyle = "rgba(0,0,0,0.22)";        // halftone
  for (let y = P; y < S; y += 9) for (let x = P + ((y / 9) % 2) * 4.5; x < S; x += 9) { g.beginPath(); g.arc(x, y, 2.1, 0, 7); g.fill(); }
  g.globalCompositeOperation = "source-over";
  if (i % 2 === 0) {                                                              // radial action lines
    g.strokeStyle = "rgba(255,255,255,0.55)"; g.lineWidth = 3;
    for (let k = 0; k < 40; k++) { const a = rnd(k, i) * 7; g.beginPath(); g.moveTo(S / 2 + Math.cos(a) * S * 0.36, S / 2 + Math.sin(a) * S * 0.36); g.lineTo(S / 2 + Math.cos(a) * S, S / 2 + Math.sin(a) * S); g.stroke(); }
  }
  g.restore();
  g.lineWidth = 12; g.strokeStyle = "#000"; g.strokeRect(P, P, w, w);
  const txt = (word || "WOW") + (i % 3 === 1 ? "!" : "");
  if (i % 2) {                                                                    // starburst
    burst(g, S * 0.7, S * 0.76, S * 0.27, S * 0.17, 14, i % 4 === 1 ? YEL : RED);
    g.font = `${Math.min(110, 760 / Math.max(txt.length, 3))}px Anton, Impact, sans-serif`; g.textAlign = "center"; g.textBaseline = "middle";
    g.save(); g.translate(S * 0.7, S * 0.76); g.rotate(-0.12); g.lineWidth = 10; g.strokeStyle = "#000"; g.strokeText(txt, 0, 0); g.fillStyle = "#fff"; g.fillText(txt, 0, 0); g.restore();
  } else {                                                                        // caption box
    g.font = `${Math.min(72, 900 / Math.max(txt.length, 4))}px Anton, Impact, sans-serif`;
    const tw = g.measureText(txt).width + 40;
    g.fillStyle = YEL; g.fillRect(P, P, tw, 96); g.lineWidth = 8; g.strokeRect(P, P, tw, 96);
    g.fillStyle = "#000"; g.textBaseline = "middle"; g.fillText(txt, P + 20, P + 50);
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
// action-line burst behind the speaker each time a panel pops
function linesTex() {
  const S = 1024, c = document.createElement("canvas"); c.width = c.height = S; const g = c.getContext("2d");
  for (let k = 0; k < 90; k++) {
    const a = (k / 90) * Math.PI * 2 + rnd(k) * 0.05, w = 0.008 + 0.02 * rnd(k, 2);
    g.beginPath(); g.moveTo(S / 2 + Math.cos(a) * S * 0.16, S / 2 + Math.sin(a) * S * 0.16);
    g.lineTo(S / 2 + Math.cos(a - w) * S * 0.72, S / 2 + Math.sin(a - w) * S * 0.72); g.lineTo(S / 2 + Math.cos(a + w) * S * 0.72, S / 2 + Math.sin(a + w) * S * 0.72);
    g.closePath(); g.fillStyle = k % 3 ? "rgba(255,255,255,0.9)" : YEL; g.fill();
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const burstMesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: linesTex(), transparent: true, depthWrite: false, toneMapped: false }));
burstMesh.position.z = -3.2; scene.add(burstMesh);

const edge = new THREE.MeshBasicMaterial({ color: 0x0a0a0a, toneMapped: false });
const panels = [];
FX.panels.forEach((src, i) => {
  const mat = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false });
  const m = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 0.05), [edge, edge, edge, edge, mat, edge]);
  m.visible = false; scene.add(m);
  loader.load(src, (img) => { mat.map = panelCanvas(img, words[i] && words[i].word, i); mat.needsUpdate = true; });
  panels.push({ m, i, t: words[i] ? words[i].t : 0.3 + i, slot: SLOTS[i % SLOTS.length], tilt: [(rnd(i, 1) - 0.5) * 0.6, (rnd(i, 2) - 0.5) * 0.7, (rnd(i, 3) - 0.5) * 0.25] });
});

run((t) => {
  const p = person(t), pl = pulse(t, FX.beats, 0.35);
  const size = clamp(VW * 0.5, 1.2, 2.6);
  let last = -1;
  panels.forEach((q) => {
    const u = (t - q.t) / 0.55; q.m.visible = u > 0;
    if (u <= 0) return; last = Math.max(last, q.t);
    const e = easeOutBack(u, 1.6), z = -2.4 + 0.32 * q.i;
    const tx = q.slot[0] * VW, ty = q.slot[1] * VH;
    const sx = p.x, sy = p.top - 0.6;                                     // bursts out from behind the head
    q.m.position.set(sx + (tx - sx) * e, sy + (ty - sy) * e + Math.sin(t * 1.3 + q.i) * 0.04, z);
    const spin = (1 - easeOut(u)) * (q.i % 2 ? 2.4 : -2.4);
    q.m.rotation.set(q.tilt[0], q.tilt[1] + Math.sin(t * 0.7 + q.i) * 0.06, q.tilt[2] + spin);
    q.m.scale.setScalar(size * Math.max(e, 0.02) * (1 + 0.05 * pl));
  });
  const bu = last >= 0 ? (t - last) / 0.5 : 1;
  burstMesh.visible = bu < 1;
  burstMesh.position.set(p.x, p.top - 0.5, -3.2); burstMesh.rotation.z = t * 0.5;
  burstMesh.scale.setScalar(VW * 2.2 * (0.6 + 0.6 * easeOut(bu))); burstMesh.material.opacity = 0.9 * (1 - smooth(bu));
});
