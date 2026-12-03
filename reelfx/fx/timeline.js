// LIGHT TIMELINE — a glowing 3D timeline runs behind the speaker, receding into the dark. Every spoken word becomes a
// milestone on it (node, stalk, label) and the timeline glides so the word being said sits right behind the head.
// Hero words rocket out of the distance and SLAM in huge behind the head: RGB split, shockwave, flash.
import { THREE, FX, scene, run, person, sprite, glowTexture, textTexture, pulse, smooth, easeOut, easeOutBack, rnd, VH, VW, D, clamp } from "./core.js";

const A = new THREE.Color(FX.colors[0]), B = new THREE.Color(FX.colors[1]);
const hex = (c) => "#" + c.getHexString();
const glow = glowTexture();
const add = (o) => (scene.add(o), o);
const basic = (c, o = 1) => new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: o, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false });

// timeline direction: from near-left to far-right, always behind the person plane
const DIR = new THREE.Vector3(1, 0.05, -1.25).normalize();
const STEP = 1.15;                                   // world units between consecutive words on the rail
const LEN = 90;

// rails: one bright main rail + two thin companions, all long boxes along DIR
const rails = [[0, 0.06, 1], [0.55, 0.018, 0.5], [-0.55, 0.018, 0.5]].map(([dy, th, o], i) => {
  const m = add(new THREE.Mesh(new THREE.BoxGeometry(LEN, th, th), basic(i ? B : A, o)));
  m.userData = { dy, o }; return m;
});
const core = add(new THREE.Mesh(new THREE.BoxGeometry(LEN, 0.02, 0.02), basic(0xffffff, 1)));
// tick marks every half step, taller every word
const NT = 160, ticks = new THREE.InstancedMesh(new THREE.BoxGeometry(0.025, 1, 0.025), basic(A, 0.8), NT); add(ticks);
const dummy = new THREE.Object3D();
// light pulses racing along the rails
const pulses = []; for (let i = 0; i < 40; i++) pulses.push(add(sprite(glow, 0.5, i % 3 ? A : B, true, 1)));
// dust
const dust = []; for (let i = 0; i < 120; i++) dust.push(add(sprite(glow, 0.05, i % 2 ? A : B, true, 0.6)));

// one milestone per spoken word
const hero = new Set((FX.heroes || []).map((h) => h.word));
const stream = FX.stream || [];
const nodes = stream.map((w, i) => {
  const label = add(sprite(textTexture(w.w, { font: "800 110px Montserrat, sans-serif", color: "#ffffff", glow: hex(hero.has(w.w) ? B : A), pad: 26 }), 0.32, 0xffffff, true, 1));
  const dot = add(sprite(glow, 0.55, hero.has(w.w) ? B : A, true, 1));
  const stalk = add(new THREE.Mesh(new THREE.BoxGeometry(0.02, 1, 0.02), basic(hero.has(w.w) ? B : A, 0.9)));
  return { ...w, i, label, dot, stalk };
});
// where along the rail the "now" point is: index of the word being said, glided between words
function idx(t) {
  if (!stream.length) return 0;
  if (t <= stream[0].t) return -1.5 + 1.5 * smooth((t - stream[0].t + 0.8) / 0.8);
  for (let i = 0; i < stream.length - 1; i++) if (t < stream[i + 1].t) {
    const g = Math.min(stream[i + 1].t - stream[i].t, 0.25); return i + smooth((t - (stream[i + 1].t - g)) / g);
  }
  return stream.length - 1;
}

// hero words: RGB-split giant glowing words that fly in from the distance
const heroes = (FX.heroes || []).map((h, k) => {
  const col = k % 2 ? B : A;
  const tex = textTexture(h.word, { font: "900 230px Montserrat, sans-serif", color: "#ffffff", glow: hex(col), pad: 40 });
  const mk = (c, o) => add(sprite(tex, 1, c, true, o));
  const main = mk(new THREE.Color(1, 1, 1).lerp(col, 0.35), 1), red = mk(0xff2050, 0.5), cyan = mk(0x20e0ff, 0.5);
  const ring = add(new THREE.Mesh(new THREE.RingGeometry(0.92, 1, 96), basic(col, 1)));
  const shards = []; for (let i = 0; i < 30; i++) shards.push(add(sprite(glow, 0.12, i % 2 ? col : 0xffffff, true, 1)));
  return { ...h, k, col, aspect: tex.userData.aspect, main, red, cyan, ring, shards };
});

run((t) => {
  const p = person(t), pl = pulse(t, FX.beats, 0.4);
  const slam = heroes.reduce((m, h) => { const a = t - h.t; return a >= 0 && a < 0.6 ? Math.max(m, 1 - a / 0.6) : m; }, 0);
  const grow = smooth((t - FX.intro) / 1.0);
  // anchor: just behind the head, at eye-ish height
  const now = new THREE.Vector3(p.x + 0.25, p.top - (p.top - p.neck) * 0.35, -1.6);
  const f = idx(t);
  const at = (s, dy = 0) => now.clone().addScaledVector(DIR, s).add(new THREE.Vector3(0, dy, 0));
  const reveal = (s) => smooth((grow * 40 - (s + 12)) / 6);
  // rails: centred so they run from far off-screen left-front to deep right
  rails.forEach((m) => {
    const c = at(LEN / 2 - 8, m.userData.dy); m.position.copy(c);
    m.lookAt(c.clone().add(DIR)); m.rotateY(Math.PI / 2);
    m.material.opacity = m.userData.o * grow * (0.75 + 0.5 * pl + 0.8 * slam);
  });
  core.position.copy(rails[0].position); core.quaternion.copy(rails[0].quaternion); core.material.opacity = grow;
  for (let i = 0; i < NT; i++) {
    const s = (i - 16) * STEP / 2 - ((f * STEP) % (STEP / 2)) * 0 - (f * STEP) % (STEP / 2);
    const tall = i % 2 === 0;
    dummy.position.copy(at(s, 0)); dummy.scale.set(1, tall ? 0.34 : 0.16, 1); dummy.updateMatrix(); ticks.setMatrixAt(i, dummy.matrix);
  }
  ticks.instanceMatrix.needsUpdate = true; ticks.material.opacity = 0.7 * grow;
  pulses.forEach((s, i) => {
    const u = ((rnd(i) + t * (0.25 + 0.3 * rnd(i, 2))) % 1), r = i % 3;
    const pos = at(-8 + u * 70, [0, 0.55, -0.55][r]); s.position.copy(pos);
    s.scale.setScalar((r ? 0.25 : 0.5) * (1 + slam)); s.material.opacity = grow * smooth(u * 8) * (1 - u) * (0.8 + pl);
  });
  // milestones slide along the rail: word i sits at (i - f) * STEP from "now"
  nodes.forEach((n) => {
    const s = (n.i - f) * STEP, said = t >= n.t - 0.05, isH = hero.has(n.w);
    const pos = at(s, 0), vis = grow * smooth((s + 9) / 3) * smooth((40 - s) / 10);
    const pop = said ? easeOutBack(clamp((t - n.t) / 0.25, 0, 1), 2.4) : 0.35;
    const lift = isH ? 0.95 : 0.6 + 0.25 * (n.i % 2);
    n.dot.position.copy(pos); n.dot.material.opacity = vis * (said ? 1 : 0.35);
    n.dot.scale.setScalar((isH ? 0.8 : 0.45) * (0.6 + 0.6 * pop) * (1 + (Math.abs(s) < 0.4 ? 0.8 * pl + 0.6 : 0)));
    n.stalk.position.copy(pos).add(new THREE.Vector3(0, lift * pop / 2, 0)); n.stalk.scale.set(1, Math.max(lift * pop, 0.001), 1);
    n.stalk.material.opacity = vis * (said ? 0.9 : 0);
    n.label.position.copy(pos).add(new THREE.Vector3(0, lift * pop + 0.18, 0));
    n.label.material.opacity = vis * (said ? 1 : 0) * (isH ? 1 : 0.85);
    n.label.scale.set(n.label.userData.base * (n.label.material.map.userData.aspect) * pop, n.label.userData.base * pop, 1);
  });
  dust.forEach((d, i) => {
    const s = (rnd(i) * 60 - 8) - (t * 0.6) % 60;
    d.position.copy(at(s, (rnd(i, 2) - 0.5) * 4)).add(new THREE.Vector3(0, 0, (rnd(i, 3) - 0.5) * 3 - 1));
    d.material.opacity = grow * 0.6 * (0.5 + 0.5 * Math.sin(t * 3 + i));
  });
  // hero slams
  heroes.forEach((h, n) => {
    const next = heroes[n + 1], a = t - h.t + 0.28;                       // lands 0.28 s after it starts flying = on the word
    const end = next ? next.t - 0.28 - h.t : 2.2;                         // leaves when the next hero arrives
    const all = [h.main, h.red, h.cyan, h.ring, ...h.shards];
    if (a < 0 || a > end + 0.5) { all.forEach((o) => (o.visible = false)); return; }
    all.forEach((o) => (o.visible = true));
    // flies out of the dark BEHIND the speaker, punches through them and lands in front of the chest
    const fly = easeOut(a / 0.28), out = smooth((a - end) / 0.35);
    const ZF = 1.4, z = -40 + (40 + ZF) * fly + out * 3;
    const Wd = Math.min(VW * 0.84, VH * 0.95) * (D - ZF) / D, Ht = Wd / h.aspect;
    const y = -VH * 0.2 * (D - ZF) / D, x = 0;                            // lower third: readable in wide shots and close-ups
    const sc = (1 + 0.3 * Math.exp(-Math.max(a - 0.28, 0) * 10)) * (1 + out * 0.8) * (1 + 0.03 * Math.sin(t * 2.3));
    const op = (1 - out) * smooth(a / 0.06);
    const split = (a > 0.28 ? Math.exp(-(a - 0.28) * 14) : 1) * 0.05 + 0.006 * pl;
    [[h.main, 0], [h.red, -split], [h.cyan, split]].forEach(([s, dx]) => {
      s.position.set(x + dx * Wd, y, z); s.scale.set(Wd * sc, Ht * sc, 1); s.material.opacity = op * (s === h.main ? 0.92 : 0.5 * Math.min(1, split * 30));
    });
    const r = clamp((a - 0.28) / 0.6, 0, 1);                               // shockwave ring
    h.ring.position.set(p.x, p.top - (p.top - p.neck) * 0.45, -1.4); h.ring.scale.setScalar(0.3 + Math.min(VW, VH * 0.6) * 0.75 * easeOut(r));   // halo shockwave behind the head h.ring.material.opacity = a > 0.28 ? (1 - r) * 0.9 : 0;
    h.shards.forEach((s, i) => {                                           // sparks blown out from the impact
      const ang = rnd(i, n + 2) * Math.PI * 2, v = 2 + 5 * rnd(i, 5), q = Math.max(a - 0.28, 0);
      s.position.set(x + Math.cos(ang) * v * q, y + Math.sin(ang) * v * q * 0.6, z + 0.1);
      s.material.opacity = a > 0.28 ? (1 - smooth(q / 0.7)) : 0;
    });
  });
});
