// WARP TUNNEL — the room drops away and the speaker flies through a tunnel of light streaks and rings.
// Streaks rush past in front of the body too. Hyper-jumps (speed + roll bursts) on every beat.
import { THREE, FX, scene, camera, run, person, sprite, glowTexture, kicks, pulse, smooth, easeOut, rnd, VH, VW, D } from "./core.js";

const C1 = new THREE.Color(FX.colors[0]), C2 = new THREE.Color(FX.colors[1]), WHITE = new THREE.Color(0xffffff);
const S = FX.swap, L = 160, NS = 1500;
const HB = (FX.heroes || []).map((h) => h.t);           // hero words: each one is a hyperjump
const JUMPS = HB.length ? HB : FX.beats;
const tunnel = new THREE.Group(); scene.add(tunnel);
// streaks: instanced thin cylinders pointing along z
const geo = new THREE.CylinderGeometry(1, 0.12, 1, 6, 1, true); geo.rotateX(Math.PI / 2);
const mat = new THREE.MeshBasicMaterial({ transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false });
const streaks = new THREE.InstancedMesh(geo, mat, NS); tunnel.add(streaks);
const S0 = [], COL = [];
for (let i = 0; i < NS; i++) {
  const a = rnd(i, 1) * Math.PI * 2, r = 0.9 + 3.6 * Math.pow(rnd(i, 2), 0.7);
  S0.push({ a, r, z: rnd(i, 3) * L, w: 0.008 + 0.022 * Math.pow(rnd(i, 4), 2), sp: 0.7 + 0.6 * rnd(i, 5) });
  const c = rnd(i, 6) < 0.5 ? C1 : (rnd(i, 6) < 0.8 ? C2 : WHITE);
  streaks.setColorAt(i, c); COL.push(c.clone());
}
// shockwave rings that blast out of the vanishing point on every hero word
const waves = JUMPS.map((t, k) => {
  const m = new THREE.Mesh(new THREE.TorusGeometry(1, 0.035, 8, 200),
    new THREE.MeshBasicMaterial({ color: k % 2 ? C2 : C1, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }));
  m.userData.t = t; tunnel.add(m); return m;
});
// rings
const rings = [];
for (let i = 0; i < 22; i++) {
  const m = new THREE.Mesh(new THREE.TorusGeometry(1, 0.012, 8, 160),
    new THREE.MeshBasicMaterial({ color: i % 2 ? C1 : C2, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }));
  m.userData.z = (i / 22) * L; tunnel.add(m); rings.push(m);
}
const core = sprite(glowTexture("rgba(200,230,255,0.9)"), 6, 0xffffff, true, 1); core.position.z = -L + 10; tunnel.add(core);
const hz = (c, a) => glowTexture(`rgba(${c.r * 255 | 0},${c.g * 255 | 0},${c.b * 255 | 0},${a})`, `rgba(${c.r * 255 | 0},${c.g * 255 | 0},${c.b * 255 | 0},0)`);
const hazes = [[C2, 70, -0.85, -12, 8], [C1, 55, -0.6, 14, -6], [C2, 40, -0.4, -6, -12], [C1, 30, -0.25, 8, 10]].map(([c, sz, zf, x, y], k) => {
  const h = sprite(hz(c, 0.55), sz, 0xffffff, true, 0.6); h.position.set(x, y, L * zf); h.userData.k = k; tunnel.add(h); return h;
});
const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), V = new THREE.Vector3(), SC = new THREE.Vector3();

// travelled distance: smooth acceleration into the jump, bursts on beats
const dist = (t) => {
  const u = t - S + 0.6; if (u <= 0) return 0;
  let d = 22 * u + 14 * u * u / (1 + u);
  for (const b of JUMPS) if (t > b) { const x = t - b; d += 30 * (x - (1 - Math.exp(-x * 3)) / 3) * Math.exp(-x * 0.5) + 6 * Math.min(x, 1.2); }
  return d;
};

run((t) => {
  const p = person(t);
  const on = smooth((t - S + 0.6) / 0.7), pl = pulse(t, JUMPS, 0.5);
  let hk = -1; JUMPS.forEach((b, k) => { if (t >= b - 0.05) hk = k; });       // current hero -> tunnel leans to its colour
  const tintC = hk < 0 ? null : (hk % 2 ? C2 : C1), tintA = hk < 0 ? 0 : 0.55 * smooth((t - JUMPS[hk] + 0.05) / 0.4);
  // face guard: streaks in front of the person plane fade out around the head
  const hx = p.x, hy = (p.top + p.neck) / 2, hr = Math.max(p.w * 0.55, (p.top - p.neck) * 0.95);
  const cr = Math.cos(tunnel.rotation.z), sr = Math.sin(tunnel.rotation.z), TC = new THREE.Color();
  const d = dist(t), v = Math.max(dist(t + 1 / 30) - d, 0) * 30;     // speed (units/s) -> streak length
  tunnel.position.set(p.x * 0.6, p.top - VH * 0.12, 0);
  tunnel.rotation.z = t * 0.12 + kicks(t, JUMPS, 1.0) * 0.9;
  for (let i = 0; i < NS; i++) {
    const s = S0[i], z = ((s.z + d * s.sp) % L) - L + D - 1;
    const len = 0.3 + v * 0.07 * s.sp;
    V.set(Math.cos(s.a) * s.r, Math.sin(s.a) * s.r, z - len / 2);
    SC.set(s.w * (1 + pl), s.w * (1 + pl), len);
    M.compose(V, Q, SC); streaks.setMatrixAt(i, M);
    let f = 1;
    if (z > -len) {                                              // in front: project to the person plane, dim near the face
      const zz = Math.min(z, D - 1.5), k = D / (D - zz);
      const wx = (tunnel.position.x + V.x * cr - V.y * sr) * k, wy = (tunnel.position.y + V.x * sr + V.y * cr) * k;
      const dd = Math.hypot(wx - hx, (wy - hy) * 0.8) / hr;
      f = smooth((dd - 1.05) / 0.8) * (1 - 0.6 * smooth(len / 6));   // long near-camera streaks stay faint
    }
    TC.copy(COL[i]); if (tintC) TC.lerp(tintC, tintA);
    streaks.setColorAt(i, TC.multiplyScalar(f));
  }
  streaks.instanceMatrix.needsUpdate = true; streaks.instanceColor.needsUpdate = true;
  waves.forEach((m) => {
    const x = (t - m.userData.t) / 0.9;
    m.visible = x > 0 && x < 1; if (!m.visible) return;
    m.position.z = -L * 0.55 + (L * 0.55 - 1) * easeOut(x);
    m.scale.setScalar(1.5 + 3 * x); m.material.opacity = 0.9 * (1 - x) * on;
  });
  mat.opacity = on * 0.95;
  rings.forEach((m) => {
    const z = ((m.userData.z + d) % L) - L + D - 1;
    m.position.z = z; m.scale.setScalar(3.9 + 0.3 * Math.sin(z * 0.1));
    m.material.opacity = on * 0.28 * smooth((z + L) / 30) * (1 - smooth((z - 4) / 4));
  });
  core.material.opacity = on; core.scale.setScalar(6 + 3 * pl);
  hazes.forEach((h) => { h.material.opacity = on * (0.5 + 0.2 * Math.sin(t * 0.7 + h.userData.k)); h.material.rotation = t * 0.1 * (h.userData.k % 2 ? 1 : -1); });
  camera.position.x = Math.sin(t * 7.3) * 0.02 * pl; camera.position.y = Math.cos(t * 8.1) * 0.02 * pl;
});
