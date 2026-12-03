// WORD COIL — a glowing 3D spiral made of the speaker's own words. Each word lands on the coil, in front of the
// chest, the moment it is said; everything already said winds up and around the body, behind the head and out the top.
// Neon rails with travelling light pulses frame the text band; key words burn amber; beats flare the whole coil.
import { THREE, FX, scene, run, person, sprite, glowTexture, textTexture, pulse, smooth, easeOutBack, rnd, VH, VW, clamp } from "./core.js";

const A = new THREE.Color(FX.colors[0]), B = new THREE.Color(FX.colors[1]);
const TURNS = FX.turns || 2.3, ANCHOR = 0.32;          // visible turns; where the newest word sits (radians right of centre)
const SEG = 28;                                       // strip segments per word
const hex = (c) => "#" + c.getHexString();
const hero = new Set((FX.words || []).map((w) => w.word.toUpperCase()));

// ---- word strips ----
const words = (FX.stream || []).map((w, i) => {
  const isHero = hero.has(w.w);
  const tex = textTexture(w.w, { font: "900 120px Montserrat, sans-serif", color: isHero ? "#FFF1CF" : "#FFFFFF", glow: isHero ? hex(B) : hex(A), pad: 30 });
  tex.anisotropy = 8;
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array((SEG + 1) * 2 * 3), 3));
  geo.setAttribute("color", new THREE.BufferAttribute(new Float32Array((SEG + 1) * 2 * 3), 3));
  geo.setAttribute("uv", new THREE.BufferAttribute(new Float32Array([...Array(SEG + 1)].flatMap((_, k) => [k / SEG, 1, k / SEG, 0])), 2));
  const idx = []; for (let k = 0; k < SEG; k++) { const a = k * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } geo.setIndex(idx);
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: tex, vertexColors: true, transparent: true, depthWrite: false, side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending, toneMapped: false }));
  m.frustumCulled = false; scene.add(m);
  return { t: w.t, text: w.w, hero: isHero, aspect: tex.userData.aspect, m, tint: isHero ? B : new THREE.Color(1, 1, 1).lerp(A, 0.25) };
});

// ---- rails, pulses, sparks ----
const glow = glowTexture();
const NR = 300, rails = [[], []];
for (let r = 0; r < 2; r++) for (let i = 0; i < NR; i++) { const s = sprite(glow, 0.09, A, true, 0.6); scene.add(s); rails[r].push(s); }
const sparks = []; for (let i = 0; i < 48; i++) { const s = sprite(glow, 0.12, i % 3 ? A : B, true, 1); scene.add(s); sparks.push(s); }
const head = sprite(glow, 0.9, A, true, 0.8); scene.add(head);

// arc-length layout: word i's centre sits at c[i]; scroll(t) slides the strip so the word being said sits at the anchor
let x = 0; const c = words.map((w) => { const v = x + w.aspect / 2; x += w.aspect; return v; });   // in units of word height
function scroll(t) {
  if (!words.length) return 0;
  if (t <= words[0].t) return c[0] - 1.5 + 1.5 * smooth((t - words[0].t + 0.6) / 0.6);
  for (let i = 0; i < words.length - 1; i++) if (t < words[i + 1].t) {
    // glide from word i to word i+1 during the last 0.22 s before i+1 is said, so each new word lands at the anchor
    const g = Math.min(words[i + 1].t - words[i].t, 0.22), u = smooth((t - (words[i + 1].t - g)) / g);
    return c[i] + (c[i + 1] - c[i]) * u;
  }
  return c[words.length - 1];
}

run((t) => {
  const p = person(t), pl = pulse(t, FX.beats, 0.4);
  const grow = smooth((t - FX.intro) / 1.2);
  const R = clamp(p.w * 0.62, 0.55, VW * 0.42) * (1 + 0.07 * pl);
  const h = clamp(R * 0.33, 0.22, 0.42);                       // text height (world)
  const headH = Math.max(p.top - p.neck, p.w * 0.3);           // measured from the matte
  const P = Math.max(h * 1.95, headH * 1.2);                   // rise per turn: one turn clears the face
  const L = Math.hypot(R, P / (2 * Math.PI));                  // arc length per radian
  const yA = p.neck - h * 0.95, cx = p.x;                      // newest word: collar height, under the chin
  const pos = (th) => [cx + Math.sin(th) * R, yA - (P / (2 * Math.PI)) * (th - ANCHOR), Math.cos(th) * R];
  const bright = (th) => 0.28 + 0.72 * (0.5 + 0.5 * Math.cos(th));          // the far side of the coil is dimmer
  const maxTh = TURNS * 2 * Math.PI;
  const sc = scroll(t);
  const fadeFar = (d) => smooth((maxTh - d) / 2.2);             // fade where the coil leaves the top

  words.forEach((w, i) => {
    const age = t - w.t;
    if (age < -0.02) { w.m.visible = false; return; }
    const th0 = ANCHOR + ((c[i] - w.aspect / 2 - sc) * h) / L, th1 = ANCHOR + ((c[i] + w.aspect / 2 - sc) * h) / L;
    if (ANCHOR - th1 > maxTh) { w.m.visible = false; return; }
    w.m.visible = true;
    const pop = easeOutBack(clamp(age / 0.18, 0, 1), 2.2), hh = h * (w.hero ? 1.12 : 1) * (0.3 + 0.7 * pop);
    const flash = Math.exp(-Math.max(age, 0) * 5) * 1.4 + 0.25 * pl;          // white-hot as it lands, then settles
    const P_ = w.m.geometry.attributes.position.array, C_ = w.m.geometry.attributes.color.array;
    for (let k = 0; k <= SEG; k++) {
      const th = th0 + (th1 - th0) * (k / SEG), [px, py, pz] = pos(th);
      const v = bright(th) * fadeFar(ANCHOR - th) * grow * (1 + flash) * clamp(age / 0.08, 0, 1);
      for (let e = 0; e < 2; e++) {
        const o = (k * 2 + e) * 3; P_[o] = px; P_[o + 1] = py + (e ? -hh / 2 : hh / 2); P_[o + 2] = pz;
        C_[o] = w.tint.r * v; C_[o + 1] = w.tint.g * v; C_[o + 2] = w.tint.b * v;
      }
    }
    w.m.geometry.attributes.position.needsUpdate = true; w.m.geometry.attributes.color.needsUpdate = true;
  });

  // rails above and below the text band, with light pulses running along them toward the top
  const span = maxTh + 0.6;
  rails.forEach((rail, r) => rail.forEach((s, i) => {
    const d = (i / (NR - 1)) * span - 0.6, th = ANCHOR - d;          // d = radians behind the newest word
    const [px, py, pz] = pos(th), off = (r ? -1 : 1) * h * 0.78;
    const run_ = Math.pow(0.5 + 0.5 * Math.sin(d * 3.2 + t * 7 + r * 1.7), 8);   // travelling pulses
    const vis = grow * smooth((grow * span * 1.1 - d - 0.6) * 1.5) * fadeFar(d) * smooth((d + 0.6) * 2);
    s.position.set(px, py + off, pz);
    const b = bright(th);
    const side = 1 - 0.6 * Math.pow(Math.abs(Math.sin(th)), 6);       // sprites bunch up at the coil's silhouette: thin them
    s.material.opacity = vis * b * side * (0.3 + 0.5 * run_ + 0.5 * pl);
    s.scale.setScalar((0.05 + 0.05 * run_) * (0.7 + 0.5 * b) * (1 + 0.6 * pl));
    s.material.color.copy(run_ > 0.5 && (i + r) % 2 ? B : A);
  }));

  // glowing head where words land + sparks flung off each new word
  const [hx, hy, hz] = pos(ANCHOR + (0.55 * words.reduce((m, w) => (w.t <= t ? w.aspect : m), 2) * h) / L);
  head.position.set(hx, hy, hz); head.material.opacity = 0.55 * grow + 0.4 * pl; head.scale.setScalar(h * 2.4 * (1 + 0.5 * pl));
  const recent = words.filter((w) => w.t <= t).slice(-4);
  sparks.forEach((s, j) => {
    const w = recent[j % 4]; if (!w) { s.material.opacity = 0; return; }
    const a = t - w.t, life = 0.7; if (a > life) { s.material.opacity = 0; return; }
    const ang = rnd(j, w.t * 10) * Math.PI * 2, v = 0.8 + 1.6 * rnd(j, 3);
    s.position.set(hx + Math.cos(ang) * v * a, hy + Math.sin(ang) * v * a * 0.7 - 1.2 * a * a, hz + 0.2 + rnd(j, 4) * 0.6 * a);
    s.material.opacity = (1 - a / life); s.scale.setScalar(0.1 * (1 - a / life) + 0.03);
  });
});
