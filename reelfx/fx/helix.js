// DNA HELIX — two continuous ribbons of light twist around the speaker, behind the head and in front of the body.
// The front half fades away over the face, so it never covers the eyes. Hero words make the helix flare in that
// word's colour, spin hard and zip its rungs; between heroes it breathes slowly. Dust drifts up between the strands.
import { THREE, FX, scene, run, person, sprite, glowTexture, kicks, pulse, smooth, rnd, VH, VW, clamp } from "./core.js";

const A = new THREE.Color(FX.colors[0]), B = new THREE.Color(FX.colors[1]), WHITE = new THREE.Color(0xffffff);
const N = 1000, TURNS = 2.6, T0 = FX.intro;              // samples per strand (dense = a continuous ribbon)
const HB = (FX.heroes || []).map((h) => h.t), JUMPS = HB.length ? HB : FX.beats;
const glow = glowTexture();
const strands = [[], []], rungs = [], dust = [];
for (let s = 0; s < 2; s++) for (let i = 0; i < N; i++) {
  const sp = sprite(glow, 0.15, s ? B : A, true, 0.4); scene.add(sp); strands[s].push(sp);
  const core = sprite(glow, 0.07, 0xffffff, true, 0.9); scene.add(core); sp.userData.core = core;
}
const RS = 14;                                           // sprites per rung
for (let i = 20; i < N; i += 50) for (let k = 1; k < RS; k++) {
  const m = sprite(glow, 0.05, k < RS / 2 ? A : B, true, 0.6); m.userData = { i, k }; scene.add(m); rungs.push(m);
}
for (let i = 0; i < 90; i++) { const d = sprite(glow, 0.04 + 0.05 * rnd(i, 7), i % 2 ? B : A, true, 0.7); d.userData.i = i; scene.add(d); dust.push(d); }
const TC = new THREE.Color();
// backdrop: soft coloured nebula + far stars behind the speaker (gives the black stage depth)
const hz = (c, a) => glowTexture(`rgba(${c.r * 255 | 0},${c.g * 255 | 0},${c.b * 255 | 0},${a})`, `rgba(${c.r * 255 | 0},${c.g * 255 | 0},${c.b * 255 | 0},0)`);
const neb = [[A, 9, -2.6, 1.5], [B, 8, 2.8, -1.2], [A, 6, 1.5, 3.2], [B, 7, -2.0, -3.4]].map(([c, sz, x, y], k) => {
  const h = sprite(hz(c, 0.5), sz, 0xffffff, true, 0.3); h.position.set(x, y, -9); h.userData = { k, x, y }; scene.add(h); return h;
});
const stars = [];
for (let i = 0; i < 160; i++) { const st = sprite(glow, 0.05 + 0.07 * rnd(i, 11), rnd(i, 12) < 0.5 ? A : WHITE, true, 0.5); st.position.set((rnd(i, 13) - 0.5) * VW * 2.2, (rnd(i, 14) - 0.5) * VH * 2.2, -12); st.userData.i = i; scene.add(st); stars.push(st); }

run((t) => {
  const p = person(t);
  const grow = smooth((t - T0) / 1.4);                          // the helix grows up from the bottom
  const kick = kicks(t, JUMPS, 0.9), pl = pulse(t, JUMPS, 0.6);
  let hk = -1; JUMPS.forEach((b, k) => { if (t >= b - 0.05) hk = k; });
  const tint = hk < 0 ? null : (hk % 2 ? B : A), tintA = hk < 0 ? 0 : 0.7 * pulse(t, [JUMPS[hk]], 1.4);
  const phase = t * 0.55 + kick * Math.PI * 1.6;
  const headR = Math.max(p.w * 0.5, (p.top - p.neck) * 0.62);
  const R = clamp(Math.max(p.w * 0.62, headR * 1.35), 0.6, VW * 0.48) * (1 + 0.1 * pl);
  const y0 = p.bottom - 0.4, y1 = p.top + Math.max(VH * 0.06, headR * 0.5), cx = p.x;
  const hx = p.x, hy = (p.top + p.neck) / 2, hr = headR * 1.15;  // face guard
  const pos = (s, u) => {
    const a = u * TURNS * Math.PI * 2 + phase + s * Math.PI;
    return [cx + Math.sin(a) * R, y0 + (y1 - y0) * u, Math.cos(a) * R * 0.85];
  };
  // a bright surge runs up the helix on every hero word
  const surge = (u) => { let v = 0; for (const b of JUMPS) { const x = (t - b) / 0.9; if (x > 0 && x < 1.2) v = Math.max(v, Math.exp(-Math.pow(u - x, 2) / 0.004) * (1 - x / 1.2)); } return v; };
  neb.forEach((h) => { const d = h.userData; h.position.set(d.x + Math.sin(t * 0.2 + d.k) * 0.6, d.y + Math.cos(t * 0.17 + d.k) * 0.5, -9); h.material.opacity = grow * (0.28 + 0.25 * pl); });
  stars.forEach((st) => { st.material.opacity = grow * 0.5 * (0.5 + 0.5 * Math.sin(t * 2 + st.userData.i)); });
  const guard = (x, y, z) => z <= 0 ? 1 : smooth((Math.hypot(x - hx, (y - hy) * 0.85) / hr - 0.85) / 0.5);
  for (let s = 0; s < 2; s++) {
    const base = s ? B : A;
    strands[s].forEach((sp, i) => {
      const u = i / (N - 1), [x, y, z] = pos(s, u);
      const sg = surge(u), vis = smooth((grow * 1.15 - u) * 10) * guard(x, y, z);
      const depth = 0.7 + 0.35 * (z / R);                      // nearer = bigger and brighter
      sp.position.set(x, y, z); sp.material.opacity = Math.min(vis * (0.22 + 0.2 * depth) * (1 + 0.6 * pl + 2.5 * sg), 1);
      sp.scale.setScalar(0.17 * depth * (1 + 0.4 * pl + 1.2 * sg));
      TC.copy(base); if (tint) TC.lerp(tint, tintA); sp.material.color.copy(TC);
      const c = sp.userData.core; c.position.set(x, y, z + 0.001); c.material.opacity = vis * (0.75 + 0.25 * pl); c.scale.setScalar(0.07 * depth * (1 + 0.8 * sg));
    });
  }
  rungs.forEach((m) => {
    const u = m.userData.i / (N - 1), a = pos(0, u), b = pos(1, u), f = m.userData.k / RS;
    const zip = Math.max(smooth((t - T0 - 0.4 - u * 1.0) * 2.5) * 0.35, pl);   // faint at rest, full zip on a hero
    const ff = 0.5 + (f - 0.5) * zip;
    const x = a[0] + (b[0] - a[0]) * ff, y = a[1] + (b[1] - a[1]) * ff, z = a[2] + (b[2] - a[2]) * ff;
    m.position.set(x, y, z);
    m.material.opacity = 0.6 * smooth((grow * 1.15 - u) * 10) * zip * guard(x, y, z);
    TC.copy(f < 0.5 ? A : B); if (tint) TC.lerp(WHITE, 0.4 * pl); m.material.color.copy(TC);
  });
  dust.forEach((d) => {                                         // light dust rising inside the helix
    const i = d.userData.i, u = ((rnd(i) + t * 0.04 * (0.5 + rnd(i, 2))) % 1);
    const a = rnd(i, 3) * Math.PI * 2 + t * 0.3, r = R * (0.3 + 0.9 * rnd(i, 4));
    const x = cx + Math.sin(a) * r, y = y0 + (y1 - y0) * u, z = Math.cos(a) * r * 0.85;
    d.position.set(x, y, z);
    d.material.opacity = 0.6 * grow * smooth(u * 5) * smooth((1 - u) * 5) * guard(x, y, z) * (0.5 + 0.5 * Math.sin(t * 3 + i));
  });
});
