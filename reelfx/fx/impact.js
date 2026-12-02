// IMPACT LETTERS — heavy extruded 3D letters (brushed metal or stone) drop from the sky and SLAM down behind the
// speaker's head on key words: frame shake, red-hot edges, sparks, dust and molten cracks in the wall. The next word knocks the old one away.
import { THREE, FX, scene, camera, run, person, sprite, glowTexture, smooth, easeOut, rnd, VH, VW, D, clamp } from "./core.js";
import { TTFLoader } from "https://cdn.jsdelivr.net/npm/three@0.181.2/examples/jsm/loaders/TTFLoader.js/+esm";
import { Font } from "https://cdn.jsdelivr.net/npm/three@0.181.2/examples/jsm/loaders/FontLoader.js/+esm";
import { TextGeometry } from "https://cdn.jsdelivr.net/npm/three@0.181.2/examples/jsm/geometries/TextGeometry.js/+esm";

const FALL = FX.fall || 0.42, Z = -2.2, STONE = FX.material === "stone";
const HOT = new THREE.Color(FX.colors[0]);
const font = new Font(await new TTFLoader().loadAsync("assets/fonts/Anton-Regular.ttf"));

// lit steel / stone, no environment map: PMREM prefiltering can't run under the renderers' clipping planes
scene.add(new THREE.HemisphereLight(0xcfd8ff, 0x201810, 1.4));
const fill = new THREE.DirectionalLight(0xffffff, 1.6); fill.position.set(0, 0, 10); scene.add(fill);
const key = new THREE.DirectionalLight(0xffffff, 3.2); key.position.set(-4, 6, 8); scene.add(key);
const rim = new THREE.DirectionalLight(HOT, 1.1); rim.position.set(5, 2, -6); scene.add(rim);

const makeMat = () => STONE
  ? new THREE.MeshStandardMaterial({ color: 0xb3aea6, roughness: 0.95, metalness: 0.0, emissive: HOT, emissiveIntensity: 0 })
  : new THREE.MeshStandardMaterial({ color: 0xdfe5ec, roughness: 0.38, metalness: 0.55, emissive: HOT, emissiveIntensity: 0 });
// molten crack decal on the wall behind the letters
function crackTex() {
  const S = 1024, c = document.createElement("canvas"); c.width = c.height = S; const g = c.getContext("2d");
  g.strokeStyle = "#ffd29a"; g.shadowColor = "#ff7a1a"; g.shadowBlur = 18; g.lineCap = "round";
  const branch = (x, y, a, len, w, d) => {
    if (d > 2 || w < 0.6) return;
    let px = x, py = y;
    for (let s = 0; s < 6; s++) {
      a += (rnd(x * 7 + s, y + d) - 0.5) * 1.3; const nx = px + Math.cos(a) * len / 6, ny = py + Math.sin(a) * len / 6;
      g.lineWidth = w * (1 - s / 8); g.beginPath(); g.moveTo(px, py); g.lineTo(nx, ny); g.stroke(); px = nx; py = ny;
      if (rnd(s, d * 13 + x) < 0.22) branch(px, py, a + (rnd(s, y) - 0.5) * 1.6, len * 0.5, w * 0.6, d + 1);
    }
  };
  for (let k = 0; k < 7; k++) {                      // a few fractures start where the letters hit and climb the wall
    const x0 = S * (0.1 + 0.8 * (k / 6)), a0 = -Math.PI / 2 + (rnd(k, 5) - 0.5) * 1.4;
    branch(x0, S * 0.97, a0, S * (0.14 + 0.14 * rnd(k, 2)), 10, 0);
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const crackT = crackTex();
const dustT = glowTexture("rgba(190,180,165,0.55)", "rgba(190,180,165,0)");
const sparkT = glowTexture(`rgba(255,${(HOT.g * 255) | 0},60,1)`);

// one set of meshes per impact word
const impacts = (FX.impacts || []).map((w, k) => {
  const text = w.word.toUpperCase().slice(0, 12), grp = new THREE.Group(); scene.add(grp);
  const letters = []; let x = 0;
  for (const ch of text) {
    if (ch === " ") { x += 0.35; continue; }
    const geo = new TextGeometry(ch, { font, size: 1, depth: 0.42, curveSegments: 6, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.035, bevelSegments: 3 });
    geo.computeBoundingBox(); const bb = geo.boundingBox; geo.translate(-(bb.min.x + bb.max.x) / 2, -bb.min.y, -0.21);
    const m = new THREE.Mesh(geo, makeMat()); const wdt = bb.max.x - bb.min.x;
    m.userData = { cx: x + wdt / 2, i: letters.length }; x += wdt + 0.06; grp.add(m); letters.push(m);
  }
  letters.forEach((m) => (m.userData.cx -= x / 2));
  const crack = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: crackT, transparent: true, depthWrite: false, toneMapped: false, blending: THREE.AdditiveBlending }));
  grp.add(crack);                                     // cracks spread across the wall behind the letters
  const dust = [], sparks = [];
  for (let i = 0; i < 26; i++) { const s = sprite(dustT, 0.5, 0xffffff, false, 0.6); grp.add(s); dust.push(s); }
  for (let i = 0; i < 40; i++) { const s = sprite(sparkT, 0.08, 0xffffff, true, 1); grp.add(s); sparks.push(s); }
  return { t: w.t, k, grp, letters, width: x, crack, dust, sparks };
});

// letter k of a word starts falling at t0 + i*stagger and lands FALL seconds later (gravity), then bounces
const STAG = 0.045;
function drop(u, H0) {                       // u = seconds since this letter started falling
  if (u < FALL) { const f = u / FALL; return { y: H0 * (1 - f * f), land: 0 }; }
  const a = u - FALL; return { y: Math.abs(Math.sin(a * 18)) * 0.12 * Math.exp(-a * 9) * H0 * 0.15, land: a };
}

run((t) => {
  const p = person(t);
  let shake = 0;
  impacts.forEach((w, n) => {
    const next = impacts[n + 1], t0 = w.t - FALL;                  // land exactly on the word
    const fit = Math.min((VW * 0.94) * (D - Z) / D / Math.max(w.width, 1), VH * 0.3);
    const floorY = p.top - VH * 0.02;                              // letters stand just below the crown: the head covers their base
    w.grp.position.set(p.x * 0.35, floorY, Z); w.grp.scale.setScalar(fit);
    const out = next ? clamp((t - (next.t - FALL - 0.05)) / 0.6, 0, 1) : 0;   // knocked away by the next word
    w.grp.visible = t >= t0 && out < 1;
    if (!w.grp.visible) return;
    const H0 = VH * 1.3 / fit;
    let firstLand = 1e9;
    w.letters.forEach((m) => {
      const i = m.userData.i, u = t - t0 - i * STAG, d = drop(Math.max(u, 0), H0);
      m.visible = u > 0;
      const wob = d.land > 0 ? Math.sin(d.land * 20) * 0.25 * Math.exp(-d.land * 7) : (1 - u / FALL) * 0.6 * (rnd(i, n) - 0.5);
      m.position.set(m.userData.cx + out * (rnd(i, 3) - 0.5) * 6, d.y + out * (2 + 3 * rnd(i, 4)), -out * (4 + 6 * rnd(i, 5)));
      m.rotation.set(wob + out * 4 * (rnd(i, 6) - 0.5), out * 3 * (rnd(i, 7) - 0.5), wob * 0.4 + out * 2 * (rnd(i, 8) - 0.5));
      const heat = d.land > 0 ? Math.exp(-d.land * 5) : 0;
      m.material.emissiveIntensity = 0.9 * heat;                   // red-hot on impact, cooling to steel
      if (u >= FALL) firstLand = Math.min(firstLand, t0 + i * STAG + FALL);
    });
    const a = t - (w.t);                                             // time since the first slam
    if (a >= 0) {
      shake = Math.max(shake, Math.exp(-a * 7) * (1 - out));
      w.crack.visible = true; w.crack.scale.setScalar(w.width * 1.25 * (0.4 + 0.6 * easeOut(a / 0.25)));
      w.crack.position.set(0, w.crack.scale.x * 0.47, -0.6); w.crack.material.opacity = (1 - out) * (0.35 + 0.65 * Math.exp(-a * 1.5));   // molten, then cooling
      w.dust.forEach((s, i) => {
        const ang = rnd(i, n + 1) * Math.PI, r = easeOut(a / 1.4) * (1.5 + 3 * rnd(i, 2));
        s.position.set(Math.cos(ang) * r * w.width / 4 + (rnd(i, 9) - 0.5) * w.width, 0.2 + easeOut(a / 1.4) * (0.4 + rnd(i, 3) * 1.2), Math.sin(ang) * r * 0.5);
        s.scale.setScalar(0.6 + 2.2 * easeOut(a / 1.4)); s.material.opacity = 0.55 * (1 - smooth(a / 1.6)) * (1 - out);
      });
      w.sparks.forEach((s, i) => {
        const ang = rnd(i, n + 7) * Math.PI * 2, v = 3 + 5 * rnd(i, 8), up = 3 + 4 * rnd(i, 9), tt = Math.min(a, 1.2);
        s.position.set((rnd(i, 10) - 0.5) * w.width + Math.cos(ang) * v * tt, up * tt - 6 * tt * tt, Math.sin(ang) * v * tt * 0.5);
        s.material.opacity = (1 - smooth(a / 0.9)) * (1 - out);
      });
    } else { w.crack.visible = false; w.dust.forEach((s) => (s.material.opacity = 0)); w.sparks.forEach((s) => (s.material.opacity = 0)); }
  });
});
