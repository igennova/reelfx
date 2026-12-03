// SPLIT WORLD — a glowing seam tears open right behind the speaker's head. Left of it: a calm, warm, cosy world
// (golden light, soft bokeh, drifting lanterns). Right of it: a glitchy neon world (speed streaks, glitch blocks,
// neon shards flying past, some in front of the speaker). On each hero word the matching world surges across the frame.
import { THREE, FX, scene, run, person, sprite, glowTexture, smooth, easeOut, rnd, VH, VW, D, W, H, clamp } from "./core.js";

const heroes = FX.heroes || [];
// side of each hero: -1 = familiar (warm, left), +1 = surprising (neon, right). First hero word is "familiar" unless told.
const sideOf = (w) => (FX.sides && FX.sides[w] !== undefined ? FX.sides[w] : (w === (heroes[0] || {}).word ? -1 : 1));
const REVEAL = FX.reveal ?? Math.max((heroes[0] ? heroes[0].t : 1) - 0.55, 0.15);

// ---------------- the two worlds: one full-screen shader quad behind the speaker ----------------
const ZW = -7, cover = (D - ZW) / D * 1.15;
const uni = { uTime: { value: 0 }, uRes: { value: new THREE.Vector2(W, H) }, uSeam: { value: 0.5 }, uReveal: { value: 0 },
  uFlash: { value: 0 }, uKick: { value: 0 }, uTilt: { value: 0.08 } };
const FRAG = `
    
    uniform float uTime, uSeam, uReveal, uFlash, uKick, uTilt; uniform vec2 uRes;
    float h1(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
      return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + 1.), f.x), f.y); }
    vec3 warm(vec2 uv, float t) {                       // golden hour room: gradient, soft bokeh, slow light rings
      vec3 c = mix(vec3(0.22, 0.07, 0.03), vec3(1.0, 0.70, 0.36), smoothstep(-0.1, 1.05, uv.y));
      c = mix(c, vec3(1.0, 0.86, 0.62), 0.55 * exp(-6. * length((uv - vec2(uSeam - 0.12, 0.62)) * vec2(1.6, 1.))));
      for (int k = 0; k < 3; k++) {
        float s = 5. + float(k) * 4.; vec2 g = uv * vec2(s * uRes.x / uRes.y, s) + vec2(0., t * (0.05 + 0.04 * float(k)));
        vec2 id = floor(g), f = fract(g) - 0.5; vec2 o = vec2(h1(id), h1(id + 7.)) - 0.5;
        float r = 0.18 + 0.2 * h1(id + 3.), d = length(f - o * 0.5);
        float b = smoothstep(r, r * 0.6, d) * step(0.45, h1(id + 11.)) * (0.5 + 0.5 * sin(t * 1.3 + h1(id) * 6.));
        c += vec3(1.0, 0.78, 0.48) * b * (0.22 - 0.05 * float(k));
      }
      c *= 0.92 + 0.08 * sin(length(uv - vec2(uSeam, 0.6)) * 26. - t * 1.2);
      return c;
    }
    vec3 neon(vec2 uv, float t) {                       // glitch world: dark violet, speed streaks, glitch blocks, scanlines
      vec3 c = mix(vec3(0.02, 0.0, 0.05), vec3(0.10, 0.0, 0.16), uv.y);
      float row = floor(uv.y * 70.); float sp = 3. + 9. * h1(vec2(row, 1.)) + 10. * uKick;
      float s = fract(uv.x * 2.5 - t * sp * 0.15 + h1(vec2(row, 2.)) * 10.);
      float streak = smoothstep(0.86, 1.0, s) * step(0.55, h1(vec2(row, 3.)));
      c += mix(vec3(0.0, 0.95, 1.0), vec3(1.0, 0.15, 0.85), h1(vec2(row, 4.))) * streak * 1.4;
      vec2 b = floor(uv * vec2(14., 26.)); float gl = step(0.94 - 0.08 * uKick, h1(b + floor(t * 9.)));
      c += gl * mix(vec3(1.0, 0.1, 0.7), vec3(0.1, 1.0, 0.9), h1(b + 5.)) * 0.55;
      vec2 gp = abs(fract(vec2(uv.x * 16. * uRes.x / uRes.y, uv.y * 16.) + vec2(0., t * 0.4)) - 0.5);
      c += vec3(0.5, 0.1, 0.9) * smoothstep(0.47, 0.5, max(gp.x, gp.y)) * 0.35;
      c *= 0.85 + 0.15 * step(0.5, fract(uv.y * uRes.y / 4.));
      c += vec3(0.9, 0.2, 1.0) * noise(uv * 6. + t) * 0.06;
      return c;
    }
    vec4 splitColor() {
      vec2 uv = gl_FragCoord.xy / uRes; float t = uTime;
      float jag = 0.006 * sin(uv.y * 47. + t * 9.) + 0.004 * sin(uv.y * 131. - t * 13.) + (noise(vec2(uv.y * 30., t * 6.)) - 0.5) * 0.01;
      float x = uv.x + uTilt * (uv.y - 0.5) + jag;
      float side = smoothstep(uSeam - 0.0015, uSeam + 0.0015, x);           // 0 = warm, 1 = neon
      vec2 ab = vec2(0.004 + 0.01 * uKick, 0.);                              // chromatic split on the neon side
      vec3 nz = vec3(neon(uv + ab, t).r, neon(uv, t).g, neon(uv - ab, t).b);
      vec3 col = mix(warm(uv, t), nz, side);
      float d = abs(x - uSeam);                                              // the seam: white-hot with warm/cold fringes
      col += vec3(1.0) * exp(-d * 900.) * 1.4 + mix(vec3(1.0, 0.6, 0.2), vec3(0.2, 0.9, 1.0), side) * exp(-d * 120.) * (0.7 + 1.2 * uFlash);
      float open = clamp(uReveal * 2.2 - d * 2.6, 0., 1.);                   // worlds tear open outward from the seam
      float line = step(1. - uv.y, uReveal * 3.);                            // the seam draws top to bottom first
      float a = max(open, line * exp(-d * 400.));
      col = mix(col, vec3(1.), uFlash * 0.25);
      return vec4(col, a);
    }`;
const mat = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, toneMapped: false });
// the two worlds are a fragment program injected into a built-in material, so the renderers' clipping planes apply
mat.onBeforeCompile = (sh) => {
  Object.assign(sh.uniforms, uni);
  sh.fragmentShader = sh.fragmentShader
    .replace("#include <common>", `#include <common>
${FRAG}`)
    .replace("vec4 diffuseColor = vec4( diffuse, opacity );", "vec4 diffuseColor = splitColor();");
};
const quad = new THREE.Mesh(new THREE.PlaneGeometry(VW * cover, VH * cover), mat);
quad.position.z = ZW; scene.add(quad);

// ---------------- 3D life in each world ----------------
const glow = glowTexture();
const lanterns = []; for (let i = 0; i < 26; i++) { const s = sprite(glow, 0.5, new THREE.Color(1, 0.62 + 0.2 * rnd(i), 0.3), true, 0.7); scene.add(s); lanterns.push(s); }
const shapes = [new THREE.TetrahedronGeometry(1), new THREE.OctahedronGeometry(1), new THREE.IcosahedronGeometry(1, 0)].map((g) => new THREE.EdgesGeometry(g));
const shards = [];
for (let i = 0; i < 34; i++) {
  const m = new THREE.LineSegments(shapes[i % 3], new THREE.LineBasicMaterial({ color: i % 2 ? 0x22f0ff : 0xff2bd6, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }));
  const core = new THREE.Mesh(new THREE.TetrahedronGeometry(0.6), new THREE.MeshBasicMaterial({ color: 0x0b0014, transparent: true, opacity: 0.85 }));
  m.add(core); scene.add(m); shards.push(m);
}
const sparks = []; for (let i = 0; i < 40; i++) { const s = sprite(glow, 0.1, i % 2 ? 0xffffff : 0xffc070, true, 1); scene.add(s); sparks.push(s); }

// seam position over time: rests behind the head, surges toward the far edge when a hero word lands
function surge(t) {
  let s = 0, flash = 0, kick = 0;
  heroes.forEach((h, k) => {
    const a = t - h.t, next = heroes[k + 1], hold = next ? next.t - h.t : 99;
    if (a < 0) return;
    const sd = sideOf(h.word);
    const inn = easeOut(a / 0.35), back = a > hold - 0.1 ? 0 : 1;
    if (a < hold) s = sd * (0.62 * inn - 0.32 * smooth((a - 0.9) / 0.8)) * back;   // surge, then settle part-way back
    flash = Math.max(flash, Math.exp(-a * 7));
    if (sd > 0) kick = Math.max(kick, Math.exp(-a * 3));
  });
  return { s, flash, kick };
}

run((t) => {
  const p = person(t), sv = surge(t);
  const head = clamp(0.5 + (p.x + 0.35 * (p.top - p.neck)) / VW, 0.12, 0.88);     // a little behind the head
  // surge: s<0 pushes the seam right (warm floods in), s>0 pushes it left (neon floods in)
  const seam = sv.s < 0 ? head + (1.05 - head) * -sv.s : head - (head + 0.05) * sv.s;
  uni.uTime.value = t; uni.uSeam.value = seam; uni.uReveal.value = smooth((t - REVEAL) / 0.6);
  uni.uFlash.value = sv.flash; uni.uKick.value = sv.kick;
  const rv = uni.uReveal.value;
  const seamAt = (z) => (seam - 0.5) * VW * (D - z) / D;                         // world x of the seam at depth z
  lanterns.forEach((l, i) => {                                                    // warm side: lanterns drift up slowly
    const z = -5.5 + 4 * rnd(i, 1), u = (rnd(i, 2) + t * (0.03 + 0.03 * rnd(i, 3))) % 1;
    const span = VW * (D - z) / D, x = seamAt(z) - (0.06 + rnd(i, 4) * 0.9) * span;
    l.position.set(x, (u - 0.5) * VH * (D - z) / D, z); l.scale.setScalar(0.35 + 0.5 * rnd(i, 5));
    l.material.opacity = 0.6 * rv * smooth(u * 6) * smooth((1 - u) * 6);
  });
  shards.forEach((m, i) => {                                                      // neon side: shards rush past, some in front
    const sp = 0.18 + 0.2 * rnd(i, 1) + 0.25 * sv.kick, u = (rnd(i, 2) + t * sp) % 1;
    const z = -28 + 31 * u, span = VW * (D - Math.min(z, 2)) / D;
    const x = seamAt(Math.min(z, 0)) + (0.08 + 0.55 * rnd(i, 3)) * span * 0.5;
    m.position.set(x, (rnd(i, 4) - 0.45) * VH * (D - Math.min(z, 2)) / D * 0.8, z);
    m.rotation.set(t * (1 + rnd(i, 5) * 2), t * (0.7 + rnd(i, 6)), 0); m.scale.setScalar(0.18 + 0.35 * rnd(i, 7));
    m.material.opacity = rv * smooth(u * 5) * smooth((1 - u) * 8); m.children[0].material.opacity = 0.8 * m.material.opacity;
  });
  sparks.forEach((s, i) => {                                                      // sparks spray off the seam on every surge
    const a = sv.flash > 0.02 ? -Math.log(sv.flash) / 7 : 9, dir = rnd(i, 1) < 0.5 ? -1 : 1;
    const x0 = seamAt(-0.6), y0 = (rnd(i, 2) - 0.5) * VH * 0.9;
    s.position.set(x0 + dir * (1 + 3 * rnd(i, 3)) * a, y0 - 2 * a * a, -0.6); s.material.opacity = sv.flash * rv;
  });
});
