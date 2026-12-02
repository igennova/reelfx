// ORBIT — tilted rings, planets with light trails and the clip's own key words circling the speaker's head
// in real 3D: everything passes behind the head and in front of the face. Speeds up and pulses on beats.
import { THREE, FX, scene, run, person, sprite, glowTexture, textTexture, kicks, pulse, smooth, easeOutBack, rnd, VH, VW, clamp } from "./core.js";

const C1 = new THREE.Color(FX.colors[0]), C2 = new THREE.Color(FX.colors[1]);
scene.add(new THREE.HemisphereLight(0xdfeaff, 0x3a2a1a, 1.6));
const key = new THREE.DirectionalLight(0xffffff, 2.6); key.position.set(-3, 4, 6); scene.add(key);
const glow = glowTexture();

// three orbits: [radius factor, tilt about X (rad), roll about Z (rad), speed, colour]
const ORB = [[1.0, 1.28, 0.32, 0.9, C1], [1.32, 1.12, -0.42, -0.65, C2], [1.62, 1.42, 0.12, 0.45, new THREE.Color(0xffffff)]];
const rings = ORB.map(([rf, tilt, roll, sp, col], k) => {
  const g = new THREE.Group(); g.rotation.set(tilt, 0, roll); scene.add(g);
  const torus = new THREE.Mesh(new THREE.TorusGeometry(1, k === 2 ? 0.004 : 0.012, 12, 240),
    new THREE.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: 1.6, metalness: 0.3, roughness: 0.3, transparent: true }));
  g.add(torus);
  const dots = [];                                     // fine particle dust riding each ring
  for (let i = 0; i < 70; i++) { const d = sprite(glow, 0.035, col, false, 0.9); g.add(d); dots.push(d); }
  return { g, torus, dots, rf, sp, k };
});
// planets: [orbit index, size, colour, phase]
const PL = [[0, 0.11, 0xffc24b, 0], [1, 0.15, 0x5ce1ff, 2.1], [0, 0.07, 0xffffff, 3.6], [1, 0.08, 0xff7ab8, 5.0]];
const planets = PL.map(([o, sz, col, ph]) => {
  const m = new THREE.Mesh(new THREE.SphereGeometry(sz, 48, 32), new THREE.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: 0.35, roughness: 0.45, metalness: 0.1 }));
  const halo = sprite(glow, sz * 6, col, false, 0.35); m.add(halo);
  const trail = []; for (let i = 0; i < 14; i++) { const s = sprite(glow, sz * 1.6, col, false, 0.5); rings[o].g.add(s); trail.push(s); }
  rings[o].g.add(m); return { m, trail, o, ph, sz };
});
// the clip's key words join the outer orbit as they are spoken
const words = (FX.words || []).slice(0, 6).map((w, i) => {
  const s = sprite(textTexture(w.word, { font: "900 110px Montserrat, sans-serif", color: "#ffffff", stroke: FX.colors[i % 2] }), 0.46, 0xffffff, false, 1);
  rings[2].g.add(s); return { s, t: w.t, i };
});

run((t) => {
  const p = person(t);
  const hx = p.x, hy = p.top - Math.min(p.w * 0.28, 0.55);     // head centre
  const base = clamp(p.w * 0.62, 0.7, VW * 0.42);
  const kick = kicks(t, FX.beats, 0.8), pl = pulse(t, FX.beats, 0.4);
  rings.forEach((r, k) => {
    const grow = easeOutBack((t - FX.intro - k * 0.25) / 0.9, 1.4);
    const R = base * r.rf * Math.max(grow, 0.0001) * (1 + 0.08 * pl);
    r.g.position.set(hx, hy, 0);
    r.g.rotation.y = 0.15 * Math.sin(t * 0.4 + k);
    r.torus.scale.setScalar(R); r.torus.visible = grow > 0.01;
    r.torus.material.opacity = 0.85;
    const a0 = (t + kick * 0.9) * r.sp;
    r.dots.forEach((d, i) => {
      const a = a0 * 1.3 + (i / r.dots.length) * Math.PI * 2 + rnd(i, k) * 0.2, rr = R * (1 + 0.04 * (rnd(i, k + 5) - 0.5));
      d.position.set(Math.cos(a) * rr, 0.02 * (rnd(i, k + 9) - 0.5), Math.sin(a) * rr); d.visible = grow > 0.05;
    });
    r.R = R; r.a0 = a0;
  });
  planets.forEach((q) => {
    const r = rings[q.o], at = (a) => new THREE.Vector3(Math.cos(a) * r.R, 0, Math.sin(a) * r.R);
    const a = r.a0 * 1.6 + q.ph;
    q.m.position.copy(at(a)); q.m.visible = r.R > 0.05;
    q.m.scale.setScalar(smooth((t - FX.intro - 0.6) / 0.5) * (1 + 0.3 * pl));
    q.trail.forEach((s, i) => { s.position.copy(at(a - Math.sign(r.sp) * (i + 1) * 0.06)); s.material.opacity = 0.45 * (1 - i / q.trail.length) * q.m.scale.x; });
  });
  words.forEach((w) => {
    const r = rings[2], e = smooth((t - w.t) / 0.5);
    const a = r.a0 * 1.2 + w.i * (Math.PI * 2 / Math.max(words.length, 1));
    const fly = 1 + 3.5 * (1 - e);                              // flies in from far away, then rides the orbit
    w.s.position.set(Math.cos(a) * r.R * fly, 0.05, Math.sin(a) * r.R * fly);
    w.s.material.opacity = e; w.s.visible = e > 0.01;
    const sc = 0.46 * (0.6 + 0.4 * e) * (1 + 0.25 * pl);
    w.s.scale.set(sc * w.s.material.map.userData.aspect, sc, 1);
  });
});
