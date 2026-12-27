/* "Meet me": one photo and a few filled-in blanks -> a paper-sticker intro reel. No AI, nothing downloaded.
   BLANKS (blanks.js, written by meet.py) is all a person fills in. Rooms, bodies, clothes and stickers are drawn here, and everything on
   screen is a function of the time t, so the preview in the app and the finished video are the same. */
const B = 60 / 112;                                       // one beat, seconds
const NS = 'http://www.w3.org/2000/svg';
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
const lerp = (a, b, k) => a + (b - a) * k, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const out3 = k => 1 - (1 - k) ** 3, io = k => k < .5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2;
const back = k => { const c = 1.9; return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2; };
const rnd = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const at = (t, a, d) => clamp((t - a) / d);

/* ------------------------------------------------ the paper body: joints -> thick strokes */
const P = (o) => Object.assign({ sl: [-58, 46], sr: [58, 46], el: [-104, 140], hl: [-92, 232], er: [104, 140], hr: [92, 232], hipl: [-34, 252], hipr: [34, 252],
  kl: [-42, 382], fl: [-48, 512], kr: [42, 382], fr: [48, 512], lean: 0, head: 0, y: 0, sit: 0 }, o);
const POSE = {
  stand: P({}),
  wave: P({ er: [152, 12], hr: [212, -84], el: [-122, 146], hl: [-52, 214], head: 5 }),
  wave2: P({ er: [156, 20], hr: [256, -44], el: [-122, 146], hl: [-52, 214], head: 8 }),
  hips: P({ el: [-128, 146], hl: [-54, 222], er: [128, 146], hr: [54, 222], head: -4 }),
  point: P({ er: [150, 52], hr: [236, -18], el: [-124, 146], hl: [-52, 216], head: 6, lean: 3 }),
  pointl: P({ el: [-150, 52], hl: [-236, -18], er: [124, 146], hr: [52, 216], head: -6, lean: -3 }),
  cheer: P({ el: [-156, 4], hl: [-206, -104], er: [156, 4], hr: [206, -104], kl: [-78, 366], fl: [-60, 480], kr: [78, 366], fr: [60, 480], y: -26, head: 0 }),
  shrug: P({ el: [-120, 134], hl: [-190, 62], er: [120, 134], hr: [190, 62], head: 10 }),
  shrug2: P({ sl: [-60, 36], sr: [60, 36], el: [-124, 118], hl: [-198, 40], er: [124, 118], hr: [198, 40], head: -10 }),
  think: P({ er: [112, 142], hr: [44, 58], el: [-88, 158], hl: [34, 172], head: 9 }),
  stepa: P({ kl: [-70, 372], fl: [-96, 500], kr: [66, 380], fr: [86, 512], el: [-92, 144], hl: [-30, 210], er: [100, 138], hr: [130, 226], lean: 4 }),
  stepb: P({ kl: [-20, 384], fl: [-14, 512], kr: [34, 372], fr: [8, 484], el: [-110, 134], hl: [-132, 226], er: [86, 144], hr: [32, 212], lean: 4 }),
  sit: P({ sit: 1, el: [-112, 142], hl: [-46, 226], er: [112, 142], hr: [46, 226], kl: [-168, 296], fl: [52, 326], kr: [168, 296], fr: [-52, 326] }),
  sit2: P({ sit: 1, el: [-114, 138], hl: [-58, 220], er: [110, 146], hr: [34, 230], kl: [-168, 296], fl: [52, 326], kr: [168, 296], fr: [-52, 326], head: 3 }),
};
const mix = (a, b, k) => { const o = {}; for (const j in a) o[j] = Array.isArray(a[j]) ? [lerp(a[j][0], b[j][0], k), lerp(a[j][1], b[j][1], k)] : lerp(a[j], b[j], k); return o; };
const limb = (a, b, c) => { const m = [b[0] * 1.5 - (a[0] + c[0]) * .25, b[1] * 1.5 - (a[1] + c[1]) * .25]; return `M${a} Q${m} ${c}`; };
/* clothes: a pattern or plain cloth, as SVG */
const TOPS = {
  flannel: c => ({ cloth: `<rect width="52" height="52" fill="${c}"/><rect x="6" width="13" height="52" fill="#fff" opacity=".58"/><rect y="6" width="52" height="13" fill="#fff" opacity=".58"/><rect x="34" width="3" height="52" fill="#fff" opacity=".65"/><rect y="34" width="52" height="3" fill="#fff" opacity=".65"/>`, open: 1, hood: '#1b1c20' }),
  hoodie: c => ({ cloth: `<rect width="52" height="52" fill="${c}"/><rect width="26" height="52" fill="#000" opacity=".035"/>`, hood: c, pocket: 1 }),
  tee: c => ({ cloth: `<rect width="52" height="52" fill="${c}"/><rect width="52" height="26" fill="#fff" opacity=".04"/>`, short: 1 }),
  stripes: c => ({ cloth: `<rect width="52" height="52" fill="#fbf8f0"/><rect y="4" width="52" height="20" fill="${c}"/>` }),
};
/* a drawn head until there is a photo: four expressions */
const drawn = k => { const long = BLANKS.who === 'she' ? '<path d="M24 80 Q-6 190 34 232 Q100 250 166 232 Q206 190 176 80Z" fill="#33262a" stroke="#fff" stroke-width="20" paint-order="stroke"/>' : ''; const m = ['M70 150 Q100 182 130 150', 'M66 146 Q100 196 134 146Z', 'M84 150 a16 20 0 1 0 32 0 a16 20 0 1 0 -32 0', 'M76 160 Q100 150 124 160'][k % 4];
  return { chin: [.5, .93], w: .62, size: [230, 250], src: 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="460" height="500" viewBox="-15 -15 230 250"><g stroke-linejoin="round" stroke-linecap="round">${long}<path d="M30 95 Q20 215 100 218 Q180 215 170 95Z M14 100 Q-6 20 60 18 Q90 -8 130 12 Q206 10 186 104 Q176 60 100 62 Q24 60 14 100Z" fill="#fff" stroke="#fff" stroke-width="20"/><path d="M30 95 Q20 215 100 218 Q180 215 170 95 Q160 50 100 50 Q40 50 30 95Z" fill="#e8b48c"/><path d="M14 100 Q-6 20 60 18 Q90 -8 130 12 Q206 10 186 104 Q170 92 164 74 Q130 84 104 66 Q70 88 38 76 Q30 92 14 100Z" fill="#33262a"/>${k % 4 === 3 ? '<path d="M56 116 h26 M118 116 h26" stroke="#33262a" stroke-width="7" fill="none"/>' : '<circle cx="70" cy="114" r="9" fill="#33262a"/><circle cx="130" cy="114" r="9" fill="#33262a"/>'}<path d="M100 122 q8 12 -3 15" stroke="#c98d6c" stroke-width="5" fill="none"/><path d="${m}" stroke="#a33d3d" stroke-width="7" fill="${k % 4 === 0 || k % 4 === 3 ? 'none' : '#7d2b2f'}"/><circle cx="52" cy="142" r="11" fill="#f08a7a" opacity=".45"/><circle cx="148" cy="142" r="11" fill="#f08a7a" opacity=".45"/></g></svg>`) }; };
const FACES = BLANKS.faces.length ? BLANKS.faces : [0, 1, 2, 3].map(drawn), face = i => FACES[i % FACES.length], SKIN = BLANKS.skin || '#e0a981';
let uid = 0;
class Person {
  constructor(host, { who = 0, size = 1, laptop = 0, wear = BLANKS.wear }) {
    const id = 'p' + ++uid, f = face(who), top = (TOPS[wear.top] || TOPS.hoodie)(wear.color), skirt = wear.bottom === 'skirt';
    let w = clamp(183 / (f.w || .55), 250, 470); w = Math.min(w, 440 * f.size[0] / f.size[1]);
    const s = this.svg = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '-330 -420 660 1000'); s.setAttribute('class', 'person');
    s.style.width = 660 * size + 'px'; s.style.height = 1000 * size + 'px';
    const body = `<path class="ll" /><path class="lr" /><path class="sl" /><path class="sr" /><path class="to" /><path class="al" /><path class="ar" /><circle class="dl" r="27" /><circle class="dr" r="27" /><path class="tl" /><path class="tr" />`;
    s.innerHTML = `<defs>
      <pattern id="${id}t" width="52" height="52" patternUnits="userSpaceOnUse">${top.cloth}</pattern>
      <pattern id="${id}j" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><rect width="9" height="9" fill="${wear.legs}"/><rect width="4" height="9" fill="#fff" opacity=".07"/></pattern></defs>
      <g class="all"><g class="white">${body}</g><g class="legs"><path class="ll"/><path class="lr"/><path class="ll seam"/><path class="lr seam"/><path class="sl"/><path class="sr"/><path class="ol"/><path class="or"/></g>
      <g class="trunk"><path class="to"/><path class="tee"/><path class="lining"/><path class="hood"/><path class="cord"/></g>
      <path class="pocket"/><path class="skirt"/><g class="arms"><path class="al"/><path class="ar"/><path class="al sleeve"/><path class="ar sleeve"/><path class="tl"/><path class="tr"/><circle class="dl" r="27"/><circle class="dr" r="27"/></g>
      <g class="lap"></g><g class="hd"><image href="${f.src}" x="${-f.chin[0] * w}" y="${-f.chin[1] * w * f.size[1] / f.size[0] + 22}" width="${w}" height="${w * f.size[1] / f.size[0]}"/></g></g>`;
    const q = (c, g) => s.querySelectorAll(c.split(',').map(x => (g || '') + ' ' + x).join(',')), set = (n, o) => n.forEach(e => { for (const k in o) e.setAttribute(k, o[k]); });
    set(q('path,circle', '.white'), { fill: '#fff', stroke: '#fff', 'stroke-linejoin': 'round', 'stroke-linecap': 'round' });
    set(q('.ll,.lr', '.white'), { fill: 'none', 'stroke-width': 98 }); set(q('.al,.ar', '.white'), { fill: 'none', 'stroke-width': 82 }); set(q('.tl,.tr', '.white'), { 'stroke-width': 40 }); set(q('.tl,.tr', '.arms'), { fill: 'none', stroke: SKIN, 'stroke-width': 17, 'stroke-linecap': 'round' });
    set(q('.to,.sl,.sr,circle', '.white'), { 'stroke-width': 24 });
    set(q('.ll,.lr', '.legs'), { fill: 'none', stroke: `url(#${id}j)`, 'stroke-width': 74, 'stroke-linejoin': 'round', 'stroke-linecap': 'butt' });
    set(q('.seam', '.legs'), { stroke: '#fff', opacity: .28, 'stroke-width': 2.5, 'stroke-dasharray': '9 7' });
    set(q('.sl,.sr', '.legs'), { fill: '#f7f4ec', stroke: '#d8d2c4', 'stroke-width': 2 }); set(q('.ol,.or', '.legs'), { fill: '#1d1d22' });
    set(q('.to', '.trunk'), { fill: `url(#${id}t)` }); set(q('.tee'), { fill: '#17191f' }); set(q('.lining'), { fill: 'none', stroke: '#b9b6b1', 'stroke-width': 15, 'stroke-linecap': 'round' });
    set(q('.hood'), { fill: top.hood || wear.color }); set(q('.cord'), { fill: 'none', stroke: '#f3efe6', 'stroke-width': 5, 'stroke-linecap': 'round' });
    set(q('.al,.ar', '.arms'), { fill: 'none', stroke: `url(#${id}t)`, 'stroke-width': 58, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
    set(q('circle', '.arms'), { fill: SKIN }); set(q('.sleeve', '.arms'), { display: 'none' });
    set(q('.pocket'), { fill: '#000', opacity: .12, display: top.pocket ? '' : 'none', d: 'M-52 258 L-38 196 H38 L52 258Z' }); set(q('.skirt'), { fill: wear.legs, stroke: '#fff', 'stroke-width': 0, display: skirt ? '' : 'none' });
    if (!top.open) { set(q('.lining,.tee', '.trunk'), { display: 'none' }); set(q('.hood,.cord', '.trunk'), { display: top.pocket ? '' : 'none' }); if (top.pocket) set(q('.hood'), { stroke: '#0002', 'stroke-width': 4 }); } else { set(q('.hood'), { fill: top.hood }); }
    if (top.short) { set(q('.al,.ar', '.arms'), { stroke: SKIN, 'stroke-width': 44 }); set(q('.sleeve', '.arms'), { display: '', stroke: `url(#${id}t)`, 'stroke-width': 64, pathLength: 1, 'stroke-dasharray': '.34 2', 'stroke-linecap': 'round' }); }
    if (skirt) { set(q('.ll,.lr', '.legs'), { stroke: SKIN, 'stroke-width': 46 }); set(q('.ll,.lr', '.white'), { 'stroke-width': 70 }); } if (skirt) set(q('.seam', '.legs'), { display: 'none' }); this.skirt = skirt;
    if (laptop) s.querySelector('.lap').innerHTML = `<rect x="-112" y="146" width="224" height="146" rx="15" fill="#fff" stroke="#fff" stroke-width="22"/><rect x="-112" y="146" width="224" height="146" rx="14" fill="#c9ccd3"/><rect x="-112" y="146" width="224" height="146" rx="14" fill="url(#${id}j)" opacity=".12"/><rect x="-24" y="195" width="48" height="48" rx="12" fill="#fff"/><path d="M-7 206 L13 219 L-7 232Z" fill="#17171b"/>`;
    this.laptop = laptop; host.appendChild(s); this.q = q;
  }
  pose(p) {
    const set = (c, d) => this.q(c).forEach(e => e.setAttribute('d', d));
    const shoe = (f, dir) => p.sit ? `M${f[0] - 30} ${f[1] - 20} q44 -20 74 6 q12 26 -14 32 l-62 0 q-18 -18 2 -38Z` : `M${f[0] - 26} ${f[1] - 20} h52 q${dir > 0 ? 40 : 6} 12 ${dir > 0 ? 40 : 6} 40 h-98 q${dir > 0 ? -6 : -40} -28 ${dir > 0 ? 6 : 0} -40Z`;
    const sole = (f, dir) => p.sit ? '' : `M${f[0] - (dir > 0 ? 32 : 60)} ${f[1] + 14} h98 v7 h-98Z`;
    set('.ll', p.sit ? `M${p.hipl} L${p.kl} L${p.fl}` : limb(p.hipl, p.kl, p.fl)); set('.lr', p.sit ? `M${p.hipr} L${p.kr} L${p.fr}` : limb(p.hipr, p.kr, p.fr));
    set('.sl', shoe(p.fl, -1)); set('.sr', shoe(p.fr, 1)); set('.ol', sole(p.fl, -1)); set('.or', sole(p.fr, 1));
    if (this.skirt) { set('.skirt', p.sit ? 'M-84 236 H84 Q168 262 196 318 Q0 350 -196 318 Q-168 262 -84 236Z' : 'M-72 238 H72 Q88 330 118 404 Q0 428 -118 404 Q-88 330 -72 238Z'); }
    const [a, b] = p.sl, [c, d] = p.sr;
    set('.to', `M${a - 26} ${b + 10} Q${a} ${b - 34} 0 12 Q${c} ${d - 34} ${c + 26} ${d + 10} L${c + 24} 268 Q0 286 ${a - 24} 268Z`);
    set('.tee', `M-30 24 L30 24 Q42 150 34 276 Q0 281 -34 276 Q-42 150 -30 24Z`); set('.lining', `M-36 44 Q-48 160 -40 270 M36 44 Q48 160 40 270`);
    set('.hood', `M-74 34 Q-60 -14 0 -8 Q60 -14 74 34 Q56 78 34 84 Q44 40 0 40 Q-44 40 -34 84 Q-56 78 -74 34Z`); set('.cord', `M-34 82 q-6 34 2 62 M34 82 q8 30 0 54`);
    set('.al', limb(p.sl, p.el, p.hl)); set('.ar', limb(p.sr, p.er, p.hr));
    for (const [k, h, e, tk, side] of [['.dl', p.hl, p.el, '.tl', 1], ['.dr', p.hr, p.er, '.tr', -1]]) { const l = Math.hypot(h[0] - e[0], h[1] - e[1]) || 1; this.q(k).forEach(n => { n.setAttribute('cx', h[0] + (h[0] - e[0]) / l * 26); n.setAttribute('cy', h[1] + (h[1] - e[1]) / l * 26); }); const ux = (h[0] - e[0]) / l, uy = (h[1] - e[1]) / l; set(tk, `M${h[0] + ux * 26 - uy * 12 * side * -1} ${h[1] + uy * 26 + ux * 12 * side * -1} l${(ux * 16 + uy * 26 * side).toFixed(1)} ${(uy * 16 - ux * 26 * side).toFixed(1)}`); }
    this.svg.querySelector('.hd').setAttribute('transform', `rotate(${p.head} 0 10)`); this.svg.querySelector('.all').setAttribute('transform', `translate(0 ${p.y || 0}) rotate(${p.lean} 0 512)`);
  }
}
/* a person acts out a list of [time, pose]; on twelve steps a second, like paper moved by hand */
const act = (person, list, t) => {
  const s = Math.floor(t * 12) / 12; let i = 0; while (i < list.length - 1 && s >= list[i + 1][0]) i++;
  const k = i ? out3(at(s, list[i][0], .2)) : 1, a = POSE[list[Math.max(i - 1, 0)][1]], b = POSE[list[i][1]];
  const p = mix(a, b, k); p.sit = b.sit; p.head += Math.sin(s * 4.2) * 2.2; person.pose(p);
};

/* ------------------------------------------------ scenes */
const film = document.getElementById('film'), SC = [], FX = [];
let start = 0;
function scene(beats, room, enter, build) {
  const n = document.createElement('div'); n.className = 'scene'; n.innerHTML = `<div class="edge"></div><div class="room ${room}"><div class="cam"></div></div>`; film.appendChild(n);
  const s = { a: start, d: beats * B, n, edge: n.children[0], room: n.children[1], cam: n.children[1].children[0], items: [], enter }; start += s.d; SC.push(s);
  const add = (html, x, y, o = {}) => {
    const e = document.createElement('div'); e.className = 'it ' + (o.cls || ''); e.innerHTML = html; e.style.left = x + 'px'; e.style.top = y + 'px'; if (o.w) e.style.width = o.w + 'px'; e.style.zIndex = o.z ?? 5; s.cam.appendChild(e);
    s.items.push({ e, t: (o.at || 0) * B, how: o.how || 'pop', r: o.r || 0, out: o.out ? o.out * B : 0, wig: o.wig ?? 1, k: s.items.length, live: o.live });
    if (o.cue && s.a + (o.at || 0) * B > .05) FX.push([s.a + (o.at || 0) * B, o.cue]); return e;
  };
  const who = (x, y, list, o = {}) => { const e = add('', x, y, { how: 'drop', wig: 0, ...o }); const p = new Person(e, o); s.items.at(-1).live = t => act(p, list.map(([b, n]) => [b * B, n]), t); return e; };
  build(add, who, s); if (s.a) FX.push([s.a, 'swoosh']);
}
const words = (text, cls, y, o = {}) => [String(text).trim().split(/\s+/).map(w => `<span>${esc(w)}</span>`).join(' '), 540, y, { how: 'words', cls: 'line ' + cls, wig: 0, z: 9, ...o }];

/* torn paper edge, the same for every render */
const torn = (k, dir, extra) => {
  const pts = [], n = 26, p = lerp(-12, 112, k) + extra;
  for (let i = 0; i <= n; i++) { const j = p + (rnd(i * 3 + dir * 50) - .5) * 5 + Math.sin(i * .7 + dir) * 1.6, u = i / n * 100; pts.push(dir === 0 ? [u, 100 - j] : dir === 1 ? [j, u] : dir === 2 ? [u, j] : [100 - j, u]); }
  const c = { 0: [[100, 112], [0, 112]], 1: [[-12, 100], [-12, 0]], 2: [[100, -12], [0, -12]], 3: [[112, 100], [112, 0]] }[dir];
  return 'polygon(' + pts.concat(c).map(q => `${q[0].toFixed(2)}% ${q[1].toFixed(2)}%`).join(',') + ')';
};
/* long names and lines get smaller until they fit; measured once the letters are loaded */
let fitted = false;
function fit() {
  document.querySelectorAll('.line, [data-fit]').forEach(e => { const most = +e.dataset.fit || 940; const c = e.dataset.fit && e.firstElementChild, x = c && c.matches('.tag, .chat') ? c : e; x.style.fontSize = ''; const w = Math.max(e.scrollWidth, e.offsetWidth); if (w <= most) return; const g = getComputedStyle(x), pad = ['paddingLeft', 'paddingRight', 'borderLeftWidth', 'borderRightWidth'].reduce((n, k) => n + parseFloat(g[k]), 0); x.style.fontSize = parseFloat(g.fontSize) * (most - pad) / (w - pad) * .98 + 'px'; });
  fitted = document.fonts.status === 'loaded';
}
function draw(T) {
  if (!fitted) fit();
  SC.forEach((s, i) => {
    const t = T - s.a, last = i === SC.length - 1, on = t >= -.001 && (last || t < s.d + .4); s.n.style.visibility = on ? 'visible' : 'hidden'; if (!on) return;
    const k = i ? io(at(t, 0, .36)) : 1;
    s.room.style.clipPath = k < 1 ? torn(k, s.enter, 0) : 'none'; s.edge.style.clipPath = k < 1 ? torn(k, s.enter, 2.4) : 'none'; s.edge.style.opacity = k < 1 ? 1 : 0;
    s.cam.style.transform = `scale(${1 + .035 * clamp(t / s.d)})`; if (s.live) s.live(t);
    for (const it of s.items) {
      const u = t - it.t, e = it.e, st = Math.floor(T * 6); let x = 0, y = 0, z = 1, r = it.r, o = u >= 0 ? 1 : 0;
      if (it.how === 'pop') { const q = back(at(u, 0, .28)); z = Math.max(q, 0); r += (1 - at(u, 0, .28)) * 14; }
      if (it.how === 'drop') { const q = at(u, 0, .34); y = -(1 - out3(q)) * 900; const sq = Math.sin(at(u, .3, .26) * Math.PI) * .07; e.style.transformOrigin = '50% 100%'; it.sq = sq; }
      if (it.how === 'up') y = (1 - back(at(u, 0, .4))) * 900;
      if (it.how === 'left') x = -(1 - back(at(u, 0, .4))) * 1000; if (it.how === 'right') x = (1 - back(at(u, 0, .4))) * 1000;
      if (it.how === 'slap') { const q = out3(at(u, 0, .16)); z = lerp(1.9, 1, q); }
      if (it.how === 'words') [...e.children].forEach((w, j) => { const q = at(u, j * .13, .24); w.style.opacity = u >= j * .13 ? 1 : 0; w.style.transform = `translateY(${(1 - back(q)) * 46}px) rotate(${(1 - q) * -7}deg) scale(${lerp(.72, 1, back(q))})`; });
      if (it.how === 'draw') e.querySelectorAll('path').forEach(p => { p.setAttribute('pathLength', 1); p.style.strokeDasharray = '1 1'; p.style.strokeDashoffset = 1 - out3(at(u, 0, .45)); });
      if (it.out && t > it.out) { const q = at(t, it.out, .18); z *= 1 - q; if (q >= 1) o = 0; }
      if (it.wig) r += (rnd(st + it.k * 9) - .5) * 1.7 * it.wig;                 // paper on a table never lies quite still
      e.style.opacity = o; e.style.transform = `translate(-50%,-50%) translate(${x.toFixed(2)}px,${y.toFixed(2)}px) rotate(${r.toFixed(2)}deg) scale(${(z * (1 + (it.sq || 0))).toFixed(4)},${(z * (1 - (it.sq || 0))).toFixed(4)})`;
      if (it.live) it.live(t);
    }
  });
}
