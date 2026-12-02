// HOLOGRAM GRID — the room de-rezzes into a neon holodeck: a scrolling grid floor to the horizon, a grid wall,
// floating wireframe solids, a horizon glow, and a laser scan sweeping through the speaker on every beat.
import { THREE, FX, scene, camera, run, person, sprite, glowTexture, kicks, pulse, smooth, easeOut, rnd, VH, VW, D } from "./core.js";

const C1 = new THREE.Color(FX.colors[0]), C2 = new THREE.Color(FX.colors[1]);
const S = FX.swap, PITCH = 0.14, OFF = -D * Math.tan(PITCH);   // look down so the floor fills the lower frame
camera.rotation.x = -PITCH;
const lineMat = (c, o = 1) => new THREE.LineBasicMaterial({ color: c, transparent: true, opacity: o, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false });

// grid floor: lines along x (scroll toward camera) and lines along z (fan to the horizon)
const FLOOR = -VH * 0.24, CELL = 0.9, NZ = 70, NX = 41;
const floor = new THREE.Group(); scene.add(floor);
const across = [];
for (let i = 0; i < NZ; i++) {
  const g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-40, 0, 0), new THREE.Vector3(40, 0, 0)]);
  const l = new THREE.Line(g, lineMat(C1, 0.9)); l.userData.i = i; floor.add(l); across.push(l);
}
const along = [];
for (let i = 0; i < NX; i++) {
  const x = (i - (NX - 1) / 2) * CELL;
  const g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(x, 0, -0.4), new THREE.Vector3(x, 0, -NZ * CELL)]);
  const l = new THREE.Line(g, lineMat(C1, 0.75)); floor.add(l); along.push(l);
}
floor.position.y = FLOOR;
// back wall grid far away
const wall = new THREE.Group(); wall.position.set(0, 0, -NZ * CELL * 0.75); scene.add(wall);
for (let i = 0; i < 26; i++) {
  const y = i * 2.2; const g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-60, y, 0), new THREE.Vector3(60, y, 0)]);
  wall.add(new THREE.Line(g, lineMat(C2, 0.35)));
}
for (let i = 0; i < 40; i++) {
  const x = (i - 19.5) * 3; const g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(x, 0, 0), new THREE.Vector3(x, 60, 0)]);
  wall.add(new THREE.Line(g, lineMat(C2, 0.35)));
}
wall.position.y = FLOOR;
// horizon glow + fog band
const hz = (c, a) => glowTexture(`rgba(${c.r * 255 | 0},${c.g * 255 | 0},${c.b * 255 | 0},${a})`, `rgba(${c.r * 255 | 0},${c.g * 255 | 0},${c.b * 255 | 0},0)`);
const horizon = sprite(hz(C1, 0.9), 1, 0xffffff, true, 1); horizon.scale.set(140, 16, 1); horizon.position.set(0, FLOOR + 2, -NZ * CELL * 0.7); scene.add(horizon);
const bloom = sprite(hz(C2, 0.45), 1, 0xffffff, true, 0.6); bloom.scale.set(60, 26, 1); bloom.position.set(0, FLOOR + 6, -NZ * CELL * 0.72); scene.add(bloom);
// floating wireframe solids
const shapes = [new THREE.IcosahedronGeometry(1, 0), new THREE.OctahedronGeometry(1, 0), new THREE.TorusKnotGeometry(0.7, 0.18, 64, 8), new THREE.BoxGeometry(1.3, 1.3, 1.3), new THREE.DodecahedronGeometry(1, 0)]
  .map((g, i) => {
    const m = new THREE.LineSegments(new THREE.EdgesGeometry(g), lineMat(i % 2 ? C2 : C1, 0.95));
    const x = [-1, 1, -1, 1, 0][i] * (VW * (0.8 + 0.5 * rnd(i))), y = 1.2 + 2.2 * rnd(i, 2), z = -4 - 9 * rnd(i, 3);
    m.userData = { x, y, z, s: 0.35 + 0.35 * rnd(i, 4) }; scene.add(m); return m;
  });
// scan plane: a thin glowing horizontal slab that sweeps down through the speaker (front + back halves)
const scan = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: hz(C1, 1), color: 0xffffff, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, toneMapped: false }));
scan.rotation.x = -Math.PI / 2; scene.add(scan);
const scanLine = new THREE.Mesh(new THREE.TorusGeometry(1, 0.01, 6, 120), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, blending: THREE.AdditiveBlending, toneMapped: false }));
scanLine.rotation.x = Math.PI / 2; scene.add(scanLine);
// data motes rising
const motes = []; for (let i = 0; i < 90; i++) { const m = sprite(glowTexture(), 0.06, i % 3 ? C1 : C2, true, 0.8); scene.add(m); motes.push(m); }

run((t) => {
  const p0 = person(t), p = { ...p0, top: p0.top + OFF, bottom: p0.bottom + OFF };
  const on = smooth((t - S + 0.15) / 0.3), build = easeOut((t - S) / 1.4), pl = pulse(t, FX.beats, 0.4);
  const scroll = (t * 2.2 + kicks(t, FX.beats, 0.8) * 3) % CELL;
  across.forEach((l) => {
    const z = D - l.userData.i * CELL + scroll;
    l.position.z = z; l.visible = z < -0.4;
    const far = l.userData.i / NZ;
    l.material.opacity = on * (far < build ? 1 : 0) * (0.25 + 0.75 * (1 - far)) * (1 + 0.6 * pl);
  });
  along.forEach((l, i) => { l.material.opacity = on * 0.7 * smooth(build * 1.6 - Math.abs(i - (NX - 1) / 2) / ((NX - 1) / 2)); });
  wall.children.forEach((l) => (l.material.opacity = 0.3 * on * smooth((t - S - 0.5) / 0.8)));
  horizon.material.opacity = on * (0.8 + 0.2 * pl); bloom.material.opacity = 0.55 * on;
  shapes.forEach((m, i) => {
    const u = m.userData, e = easeOut((t - S - 0.4 - i * 0.15) / 0.8);
    m.position.set(u.x, u.y + Math.sin(t * 0.9 + i) * 0.25, u.z);
    m.rotation.set(t * 0.4 + i, t * 0.6 + i * 2, 0); m.scale.setScalar(u.s * e * (1 + 0.25 * pl));
    m.material.opacity = 0.95 * on;
  });
  // the scan sweeps top->bottom at the swap and on every beat
  let sc = -1; for (const b of [S, ...FX.beats.filter((x) => x > S)]) { const x = (t - b) / 0.9; if (x >= 0 && x < 1) sc = x; }
  const sy = p.top + VH * 0.08 - (p.top + VH * 0.08 - p.bottom) * easeOut(Math.max(sc, 0));
  const R = Math.max(p.w * 0.62, 0.6);
  scan.position.set(p.x, sy, 0); scan.scale.set(R * 2.6, R * 1.4, 1); scan.material.opacity = sc >= 0 ? 0.55 * (1 - sc * 0.6) : 0;
  scanLine.position.set(p.x, sy, 0); scanLine.scale.set(R, R * 0.55, 1); scanLine.material.opacity = sc >= 0 ? 0.95 * (1 - sc * 0.5) : 0;
  motes.forEach((m, i) => {
    const u = (rnd(i, 1) + t * (0.04 + 0.05 * rnd(i, 2))) % 1;
    const a = rnd(i, 3) * Math.PI * 2, r = R * (0.9 + 1.2 * rnd(i, 4));
    m.position.set(p.x + Math.cos(a + t * 0.3) * r, p.bottom + (p.top - p.bottom + 1.5) * u, Math.sin(a + t * 0.3) * r * 0.8);
    m.material.opacity = on * 0.8 * smooth(u * 5) * smooth((1 - u) * 5);
  });
});
