/* Memory wall: draws second t of the video from WALL (reelfx/wall.py worked out where everything goes, and says how it moves). */
const $ = id => document.getElementById(id), { W, H, sec: D, P, cards, text: X } = WALL, H2 = H / W / 2;
const far = p => { let s = Math.min(p, WALL.stop); const a = WALL.stop - WALL.soft; if (s > a) { const u = (s - a) / WALL.soft; s = a + WALL.soft * (u - u * u / 2); } return Math.pow(WALL.end, s / (WALL.stop - WALL.soft / 2)); };
const ease = (a, b, x) => { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
const px = (x, y) => [(x + .5) * W, (y + H2) * W], films = [...document.querySelectorAll('video')], word = $('word'), line = $('line'), words = word.parentElement;
const BIG = 1.8;                                                    // cards are laid out at this many times their first size and scaled, so they stay sharp as they come near
cards.forEach((c, i) => { const s = $('c' + i).style, w = c.w * W * BIG; s.width = w + 'px'; s.height = c.h * W * BIG + 'px'; s.borderRadius = W * .02 * BIG * Math.min(1, c.w / .3 + .25) * (H > W ? 1 : .6) + 'px'; s.boxShadow = `0 ${w * .02}px ${w * .1}px rgba(0,0,0,.55)`; s.zIndex = 2 + i; });
word.textContent = X.word; line.textContent = X.line;
function fit() {                                                    // a long word gets smaller, so all of it stays in the picture
  const f = X.fs * W; word.style.fontSize = f + 'px'; line.style.fontSize = f * .4 + 'px'; const most = X.wide * W, k = Math.min(1, most / (word.offsetWidth || 1)), l = Math.min(1, most / (line.offsetWidth || 1));
  word.style.fontSize = f * k + 'px'; line.style.fontSize = f * .4 * l + 'px'; line.style.top = X.word ? f * (.5 * k + .32) + 'px' : 0;
  const half = Math.max(X.word ? word.offsetWidth : 0, X.line ? line.offsetWidth : 0) / W * (1 + .75 * (1 / WALL.end - 1)) / 2, room = Math.max(.46 - half, 0);      // as wide as it really is, it stays in the picture when it is biggest
  X.x1 = Math.max(-room, Math.min(room, X.ex)); X.x0 = P[0] + (X.x1 - P[0]) * WALL.end;
  word.style.textShadow = line.style.textShadow = `0 0 ${f * .28}px rgba(255,255,255,.35),0 ${f * .03}px ${f * .3}px rgba(0,0,0,.45)`;
}
function draw(t) {
  const p = t / D, d = far(p), g = 1 / d, go = (1 - d) / (1 - WALL.end), [cx, cy] = px(P[0], P[1]);
  $('room').style.transform = `translate(${cx - cx * g}px,${cy - cy * g}px) scale(${g})`; $('dim').style.opacity = .38 * (1 - ease(.1, .85, go));
  cards.forEach((c, i) => {
    const m = d - c.z > .004 ? (1 - c.z) / (d - c.z) : 999, s = $('c' + i).style, [x, y] = px(P[0] + (c.x - P[0]) * m, P[1] + (c.y - P[1]) * m), w = c.w * W * m, h = c.h * W * m;
    s.transform = m > 30 || x - w * .7 > W || x + w * .7 < 0 || y - h * .7 > H || y + h * .7 < 0 ? `translate(${-W * 3}px,0) scale(.01)` : `translate(${x - w / 2}px,${y - h / 2}px) scale(${m / BIG})`;
  });
  const [ax, ay] = px(X.x0, X.y0), [bx, by] = px(X.x1, X.y1), k = (g - 1) / (1 / WALL.end - 1); words.style.transform = `translate(${ax + (bx - ax) * k}px,${ay + (by - ay) * k}px) scale(${1 + .75 * (g - 1)})`;
  line.style.opacity = ease(11.6 / 15, 12.1 / 15, p);
}
fit(); draw(0);
if (new URLSearchParams(location.search).has('play')) {            // the app's preview: it scales itself to its frame; the clips follow the sound
  const root = $('root'), mix = $('mix'); document.documentElement.style.cssText = document.body.style.cssText = 'width:100%;height:100%'; root.style.transformOrigin = '0 0';
  const size = () => { root.style.transform = `scale(${innerWidth / W})`; }; addEventListener('resize', size); size();
  let t = Math.min(+new URLSearchParams(location.search).get('play') || 0, D - .1); mix.currentTime = t;
  const tell = () => parent.postMessage({ wall: 1, t, D, on: !mix.paused }, location.origin);
  const follow = on => films.forEach(v => { const end = (v.duration || D) - .04, at = Math.min(t, end); if (!on || t >= end) { if (!v.paused) v.pause(); if (Math.abs(v.currentTime - at) > .02 && !v.seeking) v.currentTime = at; } else { if (Math.abs(v.currentTime - at) > .15 && !v.seeking) v.currentTime = at; if (v.paused) v.play().catch(() => {}); } });
  const step = () => { if (!mix.paused) { t = mix.currentTime; draw(t); follow(true); tell(); requestAnimationFrame(step); } };
  const still = () => { draw(t); follow(false); tell(); };
  window.wall = { toggle() { if (!mix.paused) mix.pause(); else { if (t > D - .15) t = 0; mix.currentTime = t; mix.play().then(step).catch(() => {}); } }, seek(x) { t = Math.max(0, Math.min(D - .05, x)); mix.currentTime = t; still(); }, get t() { return t; } };
  mix.onpause = still; mix.onplay = tell; mix.onended = () => { t = D - .05; still(); }; document.body.onclick = () => wall.toggle();
  films.forEach(v => { v.onseeked = () => { if (mix.paused) follow(false); }; v.onloadedmetadata = () => follow(!mix.paused); });
  const up = films.map(v => v.readyState > 1 ? 0 : new Promise(k => { v.addEventListener('loadeddata', k, { once: true }); v.addEventListener('error', k, { once: true }); }));
  document.fonts.ready.then(() => { fit(); return Promise.race([Promise.all(up), new Promise(k => setTimeout(k, 4000))]); }).then(still);
} else {
  window.__timelines = window.__timelines || {}; const tl = gsap.timeline({ paused: true }), o = { t: 0 };
  document.fonts.ready.then(() => { fit(); draw(o.t); });
  tl.to(o, { t: D, duration: D, ease: 'none', onUpdate: () => draw(o.t) }); window.__timelines['main'] = tl;
}
