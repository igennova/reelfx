// SATIN RIBBON — a real 3D ribbon for the scenes look: a flat strip swept along a smooth 3D curve that loops
// behind the speaker's head and comes round in front of the body. The strip twists as it travels, so it is wide
// where it faces the camera and thin where it turns edge-on, and a satin matcap shades it from dark chocolate to
// bright copper. The 3D core splits it at the person's depth: behind the cutout / in front of it.
import { THREE, FX, scene, run, person, smooth, clamp, VH, VW } from "./core.js";

function satin() {                                  // matcap: chocolate rim -> copper body -> warm specular sheen
  const S = 256, c = document.createElement("canvas"); c.width = c.height = S; const g = c.getContext("2d");
  const r = g.createRadialGradient(S * 0.42, S * 0.36, S * 0.02, S * 0.5, S * 0.5, S * 0.52);
  [[0, "#fff1d6"], [0.12, "#e9b47a"], [0.38, "#b5763d"], [0.66, "#7a4620"], [0.88, "#45230d"], [1, "#2a1407"]].forEach(([o, col]) => r.addColorStop(o, col));
  g.fillStyle = r; g.fillRect(0, 0, S, S);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
const MAT = new THREE.MeshMatcapMaterial({ matcap: satin(), side: THREE.DoubleSide, toneMapped: false });
const SHADOW = new THREE.MeshBasicMaterial({ color: 0x2a1407, transparent: true, opacity: 0.07, side: THREE.DoubleSide, depthWrite: false });

const SEG = 420;
function strip(curve, width, twist, phase) {
  const pos = [], idx = [];
  const up = new THREE.Vector3(0, 0, 1), side = new THREE.Vector3(), nrm = new THREE.Vector3();
  for (let i = 0; i <= SEG; i++) {
    const u = i / SEG, p = curve.getPointAt(u), T = curve.getTangentAt(u);
    side.crossVectors(T, up).normalize();                       // flat-facing direction, then twist it round the tangent
    nrm.crossVectors(side, T).normalize();
    const a = phase + twist * Math.sin(u * Math.PI * 2.2 + phase * 0.7) + u * 1.4;
    const dir = side.clone().multiplyScalar(Math.cos(a)).addScaledVector(nrm, Math.sin(a));
    const w = width * (0.82 + 0.18 * Math.sin(u * Math.PI * 3.1 + phase)) * smooth(u * 18) ;
    pos.push(p.x + dir.x * w / 2, p.y + dir.y * w / 2, p.z + dir.z * w / 2, p.x - dir.x * w / 2, p.y - dir.y * w / 2, p.z - dir.z * w / 2);
    if (i < SEG) { const k = i * 2; idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  return g;
}

// one ribbon per entry in FX.ribbons: {t, end, stay}
const ribbons = (FX.ribbons || []).map((rb, n) => {
  const p = person(rb.t + 0.3);
  const hx = p.x, hy = p.neck + (p.top - p.neck) * 0.25, sw = Math.max(p.w, VW * 0.3);
  const s = n % 2 ? -1 : 1;                                     // alternate the direction of the swoop
  const P = (x, y, z) => new THREE.Vector3(x, y, z);
  const pts = [
    P(hx - s * VW * 0.12, VH * 0.62, 0.6),                       // enters from above the frame
    P(hx - s * VW * 0.42, VH * 0.26, 0.9),                       // big swing out to the side, in front
    P(hx - s * sw * 0.55, hy + VH * 0.02, -0.6),                 // dives behind the shoulder
    P(hx + s * sw * 0.1, hy + VH * 0.05, -1.4),                  // behind the head
    P(hx + s * VW * 0.46, hy - VH * 0.06, -0.4),                 // out to the far side
    P(hx + s * VW * 0.3, hy - VH * 0.2, 0.9),                    // turning back towards camera
    P(hx - s * sw * 0.1, hy - VH * 0.26, 1.6),                   // a band across the body, in front
    P(hx - s * VW * 0.75, hy - VH * 0.36, 0.3),                  // and away off frame
  ];
  const curve = new THREE.CatmullRomCurve3(pts, false, "centripetal", 0.5);
  const geo = strip(curve, VW * 0.11, 1.25, n * 1.7);
  const mesh = new THREE.Mesh(geo, MAT); scene.add(mesh);
  const sh = new THREE.Mesh(geo, SHADOW); sh.position.set(VW * 0.006, -VH * 0.006, -0.08); scene.add(sh);
  return { ...rb, mesh, sh, n: geo.index.count };
});

run((t) => {
  for (const r of ribbons) {
    const a = t - (r.t - 0.45);
    const grow = smooth(a / 0.75), gone = r.stay ? 0 : smooth((t - (r.t + 0.55)) / 0.6);
    const vis = a > 0 && t < r.end && grow > 0.001 && gone < 0.999;
    r.mesh.visible = r.sh.visible = vis;
    if (!vis) continue;
    const s0 = Math.floor(gone * r.n / 6) * 6, s1 = Math.floor(grow * r.n / 6) * 6;   // draws in from the top, peels off the same way
    r.mesh.geometry.setDrawRange(s0, Math.max(s1 - s0, 0));
    r.sh.visible = FX.paperAt ? FX.paperAt.some(([x, y]) => t >= x && t < y) : false;      // the soft shadow only shows on paper
  }
});
