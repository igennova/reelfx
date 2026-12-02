// DNA HELIX — a double helix of light (particles, rungs and drifting code glyphs) twisting around the body,
// passing in front of and behind it. Spins harder and flares on every beat.
import { THREE, FX, scene, run, person, sprite, glowTexture, textTexture, kicks, pulse, smooth, rnd, VH, VW, clamp } from "./core.js";

const A = new THREE.Color(FX.colors[0]), B = new THREE.Color(FX.colors[1]);
const N = 190, TURNS = 3.0, T0 = FX.intro;           // points per strand, turns over the height, start time
const glow = glowTexture();
const strands = [[], []], rungs = [], glyphs = [];
for (let s = 0; s < 2; s++) for (let i = 0; i < N; i++) {
  const sp = sprite(glow, 0.2, s ? B : A, true, 0.5); scene.add(sp); strands[s].push(sp);
  const core = sprite(glow, 0.055, 0xffffff); scene.add(core); sp.userData.core = core;
}
const RS = 9;                                        // sprites per rung
for (let i = 4; i < N; i += 9) for (let k = 1; k < RS; k++) {
  const m = sprite(glow, 0.07, k < RS / 2 ? A : B, true, 0.6); m.userData = { i, k, base: 0.07 }; scene.add(m); rungs.push(m);
}
const CH = (FX.glyphs || "01").split("");
for (let i = 0; i < 22; i++) {
  const tex = textTexture(CH[i % CH.length], { font: "700 90px Montserrat, monospace", color: "#ffffff" });
  const g = sprite(tex, 0.3, i % 2 ? B : A, true, 0.9); g.userData.i = i; scene.add(g); glyphs.push(g);
}
const up = new THREE.Vector3(0, 1, 0), tmp = new THREE.Vector3();

run((t) => {
  const p = person(t);
  const grow = smooth((t - T0) / 1.6);                         // helix grows up from the bottom
  const kick = kicks(t, FX.beats, 0.7), pl = pulse(t, FX.beats, 0.45);
  const phase = t * 1.1 + kick * Math.PI * 1.2;
  const R = clamp(p.w * 0.5 * 1.08, 0.35, VW * 0.47) * (1 + 0.12 * pl);
  const y0 = p.bottom - 0.3, y1 = p.top + VH * 0.1, cx = p.x;
  const pos = (s, u) => {
    const a = u * TURNS * Math.PI * 2 + phase + s * Math.PI;
    return [cx + Math.sin(a) * R, y0 + (y1 - y0) * u, Math.cos(a) * R * 0.9];
  };
  for (let s = 0; s < 2; s++) strands[s].forEach((sp, i) => {
    const u = i / (N - 1), [x, y, z] = pos(s, u);
    const vis = smooth((grow * 1.15 - u) * 8);
    const depth = 0.75 + 0.35 * (z / R);                         // nearer = bigger and brighter
    sp.position.set(x, y, z); sp.material.opacity = vis * (0.35 + 0.3 * depth);
    sp.scale.setScalar(sp.userData.base * depth * (1 + 0.6 * pl));
    const c = sp.userData.core; c.position.set(x, y, z + 0.001); c.material.opacity = vis; c.scale.setScalar(0.05 * depth);
  });
  rungs.forEach((m) => {
    const u = m.userData.i / (N - 1), a = pos(0, u), b = pos(1, u), f = m.userData.k / RS;
    const grow2 = smooth((t - T0 - 0.5 - u * 1.2) * 2.5);
    const ff = 0.5 + (f - 0.5) * grow2;                         // rungs zip outward from the middle
    m.position.set(a[0] + (b[0] - a[0]) * ff, a[1] + (b[1] - a[1]) * ff, a[2] + (b[2] - a[2]) * ff);
    m.material.opacity = 0.55 * smooth((grow * 1.15 - u) * 8) * grow2 * (0.6 + 0.8 * pl);
  });
  glyphs.forEach((g) => {                                        // code glyphs drift up the helix, between the strands
    const i = g.userData.i, u = ((i / glyphs.length) + t * 0.05 * (0.6 + rnd(i))) % 1;
    const a = u * TURNS * Math.PI * 2 + phase + Math.PI / 2 + rnd(i, 2) * 0.6;
    const r = R * (0.75 + 0.5 * rnd(i, 3));
    g.position.set(cx + Math.sin(a) * r, y0 + (y1 - y0) * u, Math.cos(a) * r * 0.9);
    g.material.opacity = 0.85 * smooth((grow * 1.15 - u) * 8) * smooth(u * 6) * smooth((1 - u) * 6);
  });
});
