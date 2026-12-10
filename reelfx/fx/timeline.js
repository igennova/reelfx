// CHROME TIMELINE — a big twisted chrome pipe (fluted silver tube wound with two chrome cables) runs from in front of
// the speaker, past them and behind the head into the dark. It rolls as they talk; every spoken word stands on it as a
// chrome milestone with polished-metal lettering, and the word being said sits right behind the head.
// Hero words fly out from behind the speaker and slam in as chrome lettering: neon collar on the pipe, halo shockwave, sparks.
import { THREE, FX, scene, run, person, sprite, glowTexture, textTexture, chromeMatcap, pulse, smooth, easeOut, easeOutBack, rnd, VH, VW, D, clamp } from "./core.js";

const A = new THREE.Color(FX.colors[0]), B = new THREE.Color(FX.colors[1]);
const hex = (c) => "#" + c.getHexString();
const glow = glowTexture();
const add = (o, parent = scene) => (parent.add(o), o);
const neon = (c, o = 1) => new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: o, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false });
const chrome = new THREE.MeshMatcapMaterial({ matcap: chromeMatcap(hex(A), hex(B)), side: THREE.DoubleSide, toneMapped: false });

const DIR = new THREE.Vector3(1, 0.03, -0.42).normalize();   // across the frame, receding gently to the right (tilts up in close-ups)
const STEP = 1.25, LEN = 70, R0 = 0.42;                  // word spacing, pipe length, pipe radius (world units)
const align = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(1, 0, 0), DIR);

// ---- the pipe: built along local +x, then aligned to DIR. Spinning it about its own axis makes the flutes travel. ----
const pipe = add(new THREE.Group());
function fluted(len, r, flutes, twist, NI = 520, M = 44) {
  const pos = [], idx = [];
  for (let i = 0; i <= NI; i++) {
    const x = -len / 2 + (len * i) / NI;
    for (let j = 0; j <= M; j++) {
      const ph = (j / M) * Math.PI * 2, rr = r * (1 + 0.15 * Math.cos(flutes * ph + x * twist));
      pos.push(x, Math.cos(ph) * rr, Math.sin(ph) * rr);
    }
  }
  for (let i = 0; i < NI; i++) for (let j = 0; j < M; j++) { const a = i * (M + 1) + j, b = a + M + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
}
add(new THREE.Mesh(fluted(LEN, R0, 6, 2.2), chrome), pipe);
class Helix extends THREE.Curve {
  constructor(r, pitch, ph) { super(); this.r = r; this.pitch = pitch; this.ph = ph; }
  getPoint(u, out = new THREE.Vector3()) { const x = -LEN / 2 + LEN * u, a = (x / this.pitch) * Math.PI * 2 + this.ph; return out.set(x, Math.cos(a) * this.r, Math.sin(a) * this.r); }
}
for (const ph of [0, Math.PI]) add(new THREE.Mesh(new THREE.TubeGeometry(new Helix(R0 * 1.22, 1.9, ph), 900, R0 * 0.16, 12, false), chrome), pipe);
const haze = []; for (let i = 0; i < 14; i++) haze.push(add(sprite(glow, 1.6, i % 2 ? A : B, true, 0.25)));
const pulses = []; for (let i = 0; i < 18; i++) pulses.push(add(sprite(glow, 0.55, i % 3 ? A : B, true, 1)));

// ---- milestones: chrome ball + stalk + polished label for every word ----
const hero = new Set((FX.heroes || []).map((h) => h.word));
const stream = FX.stream || [];
const ballG = new THREE.SphereGeometry(1, 32, 16), stalkG = new THREE.CylinderGeometry(1, 1, 1, 10), collarG = new THREE.TorusGeometry(1, 0.08, 12, 64);
const nodes = stream.map((w, i) => {
  const isH = hero.has(w.w);
  const label = add(sprite(textTexture(w.w, { font: "900 110px Montserrat, sans-serif", chrome: true, stroke: "#07090d", glow: isH ? hex(B) : null, pad: 26 }), 0.36, 0xffffff, false, 1));
  const ball = add(new THREE.Mesh(ballG, chrome)), stalk = add(new THREE.Mesh(stalkG, chrome));
  const collar = isH ? add(new THREE.Mesh(collarG, neon(B, 1))) : null;
  const spark = add(sprite(glow, 0.8, isH ? B : A, true, 1));
  return { ...w, i, isH, label, ball, stalk, collar, spark };
});
function idx(t) {                                   // position of "now" along the words, gliding into each new word
  if (!stream.length) return 0;
  if (t <= stream[0].t) return -1.5 + 1.5 * smooth((t - stream[0].t + 0.8) / 0.8);
  for (let i = 0; i < stream.length - 1; i++) if (t < stream[i + 1].t) {
    const g = Math.min(stream[i + 1].t - stream[i].t, 0.25); return i + smooth((t - (stream[i + 1].t - g)) / g);
  }
  return stream.length - 1;
}

// ---- hero words: chrome lettering that flies out from behind the speaker and slams in ----
const heroes = (FX.heroes || []).map((h, k) => {
  const col = k % 2 ? B : A;
  const tex = textTexture(h.word, { font: "900 230px Montserrat, sans-serif", chrome: true, stroke: "#06080c", glow: hex(col), pad: 46 });
  const main = add(sprite(tex, 1, 0xffffff, false, 1)), red = add(sprite(tex, 1, 0xff2050, true, 0.5)), cyan = add(sprite(tex, 1, 0x20e0ff, true, 0.5));
  const ring = add(new THREE.Mesh(new THREE.RingGeometry(0.93, 1, 96), neon(col, 1)));
  const shards = []; for (let i = 0; i < 26; i++) shards.push(add(sprite(glow, 0.12, i % 2 ? col : 0xffffff, true, 1)));
  return { ...h, k, col, aspect: tex.userData.aspect, main, red, cyan, ring, shards };
});

run((t) => {
  const p = person(t), pl = pulse(t, FX.beats, 0.4);
  const slam = heroes.reduce((m, h) => { const a = t - h.t; return a >= 0 && a < 0.6 ? Math.max(m, 1 - a / 0.6) : m; }, 0);
  const grow = smooth((t - FX.intro) / 1.0);
  // wide shot: a level pipe behind the head at jaw height. Close-up (head fills the frame): a level bar would read as a
  // skewer through the mouth, so the pipe tilts into a diagonal that rises behind the head, from shoulder to temple.
  const headH = p.top - p.neck, close = smooth((headH / VH - 0.17) / 0.1);
  DIR.set(1, 0.03 + 0.62 * close, -0.42 + 0.12 * close).normalize();
  align.setFromUnitVectors(new THREE.Vector3(1, 0, 0), DIR);
  const now = new THREE.Vector3(p.x + 0.3 * (1 - close), p.neck + headH * (0.35 + 0.2 * close), -2.6);   // behind the head
  const f = idx(t);
  const at = (s, dy = 0) => now.clone().addScaledVector(DIR, s).add(new THREE.Vector3(0, dy, 0));
  // pipe: slides in at the start, rolls with the words (flutes and cables travel), kicks on hero slams
  const roll = f * 1.1 + t * 0.35 + slam * 0.6;
  pipe.position.copy(at(LEN / 2 - 9 + (1 - grow) * 30));
  pipe.quaternion.copy(align).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -roll));
  haze.forEach((h, i) => { h.position.copy(at(26 + i * 2.5, (rnd(i) - 0.5) * 1.2)); h.material.opacity = 0.22 * grow; h.scale.setScalar(1.6 + i * 0.25); });
  pulses.forEach((s, i) => {                                                 // energy riding the cables
    const u = (rnd(i) + t * (0.12 + 0.12 * rnd(i, 2))) % 1, ang = u * 40 + (i % 2) * Math.PI - roll;
    s.position.copy(at(-6 + u * 40, Math.cos(ang) * R0 * 1.22)); s.position.z += Math.sin(ang) * R0 * 1.22;
    s.material.opacity = grow * smooth(u * 10) * (1 - u) * (0.8 + pl + slam); s.scale.setScalar(0.45 * (1 + slam));
  });
  // milestones: word i stands at (i - f) * STEP from "now"
  nodes.forEach((n) => {
    const s = (n.i - f) * STEP, said = t >= n.t - 0.05, base = at(s, R0 * 1.05);
    const vis = grow * smooth((s + 10) / 3) * smooth((38 - s) / 8);
    const pop = said ? easeOutBack(clamp((t - n.t) / 0.28, 0, 1), 2.2) : 0;
    const lift = (n.isH ? 1.05 : 0.62 + 0.22 * (n.i % 2)) * pop;
    n.ball.position.copy(base); n.ball.scale.setScalar((said ? 0.12 + 0.06 * pop : 0.07) * (n.isH ? 1.4 : 1)); n.ball.visible = vis > 0.02;
    n.stalk.visible = said && vis > 0.02; n.stalk.position.copy(base).add(new THREE.Vector3(0, lift / 2, 0)); n.stalk.scale.set(0.022, Math.max(lift, 0.001), 0.022);
    n.label.position.copy(base).add(new THREE.Vector3(0, lift + 0.2, 0)); n.label.visible = said && vis > 0.02;
    n.label.material.opacity = vis; n.label.scale.set(0.36 * n.label.material.map.userData.aspect * pop, 0.36 * pop, 1);
    const a = t - n.t, fl = said ? Math.exp(-Math.max(a, 0) * 7) : 0;          // a flash on the pipe as each word lands
    n.spark.position.copy(base); n.spark.material.opacity = vis * fl; n.spark.scale.setScalar(0.9 * (1 + fl));
    if (n.collar) {                                                          // hero words get a neon collar round the pipe
      n.collar.position.copy(at(s)); n.collar.quaternion.copy(align).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI / 2));
      n.collar.scale.setScalar(R0 * 1.55 * (1 + 0.6 * fl)); n.collar.material.opacity = said ? vis * (0.75 + 0.25 * fl) : 0;
    }
  });
  // hero slams
  heroes.forEach((h, n) => {
    const next = heroes[n + 1], a = t - h.t + 0.28, end = next ? next.t - 0.28 - h.t : 2.2;
    const all = [h.main, h.red, h.cyan, h.ring, ...h.shards];
    if (a < 0 || a > end + 0.5) { all.forEach((o) => (o.visible = false)); return; }
    all.forEach((o) => (o.visible = true));
    // flies out of the dark BEHIND the speaker, punches through them and lands in front, lower third
    const fly = easeOut(a / 0.28), out = smooth((a - end) / 0.35);
    const ZF = 1.4, z = -40 + (40 + ZF) * fly + out * 3;
    const Wd = Math.min(VW * 0.84, VH * 0.95) * (D - ZF) / D, Ht = Wd / h.aspect;
    const y = -VH * 0.2 * (D - ZF) / D;
    const sc = (1 + 0.3 * Math.exp(-Math.max(a - 0.28, 0) * 10)) * (1 + out * 0.8) * (1 + 0.03 * Math.sin(t * 2.3));
    const op = (1 - out) * smooth(a / 0.06);
    const split = (a > 0.28 ? Math.exp(-(a - 0.28) * 14) : 1) * 0.05;
    [[h.main, 0], [h.red, -split], [h.cyan, split]].forEach(([s, dx]) => {
      s.position.set(dx * Wd, y, z + (s === h.main ? 0.01 : 0)); s.scale.set(Wd * sc, Ht * sc, 1);
      s.material.opacity = op * (s === h.main ? 1 : 0.5 * Math.min(1, split * 30));
    });
    const r = clamp((a - 0.28) / 0.6, 0, 1);                                // halo shockwave behind the head
    h.ring.position.set(p.x, p.top - (p.top - p.neck) * 0.45, -1.4); h.ring.scale.setScalar(0.3 + Math.min(VW, VH * 0.6) * 0.75 * easeOut(r));
    h.ring.material.opacity = a > 0.28 ? (1 - r) * 0.9 : 0;
    h.shards.forEach((s, i) => {
      const ang = rnd(i, n + 2) * Math.PI * 2, v = 2 + 5 * rnd(i, 5), q = Math.max(a - 0.28, 0);
      s.position.set(Math.cos(ang) * v * q, y + Math.sin(ang) * v * q * 0.6, z + 0.1); s.material.opacity = a > 0.28 ? (1 - smooth(q / 0.7)) : 0;
    });
  });
});
