/* the scenes. A scene with nothing to show (no project, no pictures) is left out; the seed picks the rooms, their order and the first pose. */
const N = BLANKS, SEED = N.seed || 0, one = (list, k) => list[Math.floor(rnd(SEED * 7 + k) * list.length)];
const mixed = (list, k) => list.map((x, i) => [rnd(SEED * 13 + k * 31 + i), x]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
const HE = { he: ['he', 'his', 'does he have'], she: ['she', 'her', 'does she have'], they: ['they', 'their', 'do they have'] }[N.who] || ['they', 'their', 'do they have'];
const svg = (w, h, s) => `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" fill="none">${s}</svg>`;
const cut = (s, d, c) => svg(s, s, `<path transform="scale(${s / 100})" d="${d}" fill="${c}" stroke="#fff" stroke-width="9" stroke-linejoin="round" paint-order="stroke"/>`);
const heart = (s, c) => cut(s, 'M50 88 C10 58 6 38 12 25 C20 8 42 8 50 28 C58 8 80 8 88 25 C94 38 90 58 50 88Z', c);
const star = (s, c) => cut(s, 'M50 8 L61 38 L93 39 L67 58 L77 90 L50 71 L23 90 L33 58 L7 39 L39 38Z', c);
const flower = (s, c) => svg(s, s, `<g transform="scale(${s / 100})">${[0, 72, 144, 216, 288].map(a => `<circle cx="50" cy="27" r="19" fill="${c}" stroke="#fff" stroke-width="9" paint-order="stroke" transform="rotate(${a} 50 50)"/>`).join('')}${[0, 72, 144, 216, 288].map(a => `<circle cx="50" cy="27" r="19" fill="${c}" transform="rotate(${a} 50 50)"/>`).join('')}<circle cx="50" cy="50" r="13" fill="#ffd84d"/></g>`);
const cloud = (w) => svg(w, w * .56, `<g transform="scale(${w / 200})" fill="#fff"><circle cx="52" cy="70" r="34"/><circle cx="92" cy="48" r="42"/><circle cx="140" cy="66" r="36"/><rect x="30" y="66" width="140" height="38" rx="19"/></g>`);
const line = (w, h, d, c, sw = 9) => svg(w, h, `<path d="${d}" stroke="${c}" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round"/>`);
const tag = (t, c, most = 310) => `<span data-fit="${most}"><b class="tag" style="background:${c}">${esc(t)}</b></span>`;
const PAPERS = ['#ffd84d', '#ff9fc4', '#8fc7ff', '#a6e38f', '#ffb366'], tint = i => PAPERS[(i + SEED) % 5];
const mug = svg(170, 170, `<path d="M112 62 h22 q24 0 24 28 t-34 28 h-14" stroke="#fff" stroke-width="26"/><path d="M112 62 h22 q24 0 24 28 t-34 28 h-14" stroke="#e2574c" stroke-width="13"/><path d="M24 44 h94 v72 q0 30 -30 30 h-34 q-30 0 -30 -30Z" fill="#e2574c" stroke="#fff" stroke-width="12" paint-order="stroke" stroke-linejoin="round"/><path d="M52 26 q-10 -10 0 -20 M78 26 q-10 -10 0 -20" stroke="#fff" stroke-width="6" stroke-linecap="round"/>`);
const LIGHT = mixed(['burst', 'grid', 'gingham', 'sky', 'yellow', 'mint', 'lilac', 'stripes'], 1), DARK = mixed(['denim', 'night', 'board', 'plum'], 2);
const HOME = LIGHT[0], TITLE = one(['red', 'blue', 'pink'], 5), bits = one([[star, heart], [flower, star], [heart, flower]], 9);

const hello = () => scene(6, HOME, 0, (add, who) => {
  add(...words('this is', 'hand ink', 330, { at: -1 }));
  add(...words(N.name + '.', `bubble ${TITLE} big`, 500, { at: .5, cue: 'title' }));
  who(540, 1130, [[0, 'stand'], [1.8, 'wave'], [2.3, 'wave2'], [2.8, 'wave'], [3.3, 'wave2'], [3.8, 'wave'], [4.5, one(['hips', 'shrug', 'point'], 3)]], { at: -.75, size: 1.12, z: 4, who: 0 });
  add(bits[0](130, '#ffcf3f'), 190, 760, { at: 2, r: -12, cue: 'tick' }); add(bits[1](120, '#ff4d6d'), 900, 860, { at: 2.5, r: 12, cue: 'tick' }); add(bits[0](90, '#4aa3ff'), 860, 1330, { at: 3, r: 18, cue: 'tick' }); add(bits[1](80, '#ff8fb3'), 200, 1300, { at: 3.5, r: -14, cue: 'tick' });
  add(line(430, 40, 'M8 26 Q110 4 215 22 T422 14', '#2b4ea2'), 540, 632, { at: 2, how: 'draw', z: 9, wig: 0 });
});
const does = () => scene(6, LIGHT[1], 1, (add, who) => {
  add(...words(N.title, 'bubble blue mid', 430, { at: .3, cue: 'title' }));
  add(...words(N.line, 'serif dark', 575, { at: 1.8 }));
  who(540, 1180, Array.from({ length: 12 }, (_, i) => [i / 2, i % 2 ? 'sit2' : 'sit']), { at: 0, size: 1.3, laptop: 1, z: 4, who: 1, cue: 'type' });
  N.tags.forEach((t, i) => t && add(tag(t, i === 3 ? '#fff' : tint(i), 345), [200, 880, 865, 215][i], [800, 780, 1090, 1080][i], { at: 1 + i * .6, r: [-10, 9, -7, 8][i], cue: 'tick', z: 6 }));
  add(mug, 905, 1390, { at: 3.6, cue: 'sparkle' });
});
const made = () => N.made && scene(8, LIGHT[2], 2, (add, who, s) => {
  add(...words(`so ${HE[0]} made`, 'hand ink', 300, { at: 0 })); add(...words(N.made, `bubble ${TITLE} big`, 450, { at: 1, cue: 'title' }));
  who(800, 850, [[0, 'pointl'], [3, 'hips'], [4.5, 'pointl']], { at: 1.5, size: .66, z: 3, who: 1, cue: 'arrive' });
  const inside = N.shot ? `<img src="${N.shot}">` : `<p><em>${esc(N.made)}</em></p>`;
  const win = add(`<div class="win"><i></i><i></i><i></i><div>${inside}</div></div>`, 540, 1165, { at: 1, how: 'up', w: 880, r: -1.5, wig: .25, z: 4 }), pic = win.querySelector('img');
  if (pic) s.live = t => { pic.style.transform = `scale(${1.02 + .1 * clamp(t / s.d)})`; };
  N.madeTags.forEach((t, i) => t && add(tag(t, tint(i)), [190, 470, 770][i], [1480, 1510, 1490][i], { at: 3 + i * .5, r: [-8, 4, -5][i], z: 7, cue: 'tick' }));
  add(...words(N.about, 'serif dark', 1640, { at: 4.8, cue: 'type' }));
});
const ideas = () => scene(7, DARK[0], 3, (add) => {
  add(...words(`${HE[1]} brain:`, 'hand cream', 330, { at: 0 }));
  const f = face(2); add(`<img src="${f.src}" width="${Math.min(600, 700 * f.size[0] / f.size[1])}">`, 540, 960, { at: .5, how: 'up', z: 3, wig: .6, cue: 'arrive' });
  const spot = [[215, 700], [855, 660], [190, 1010], [890, 990], [270, 1290], [815, 1300], [530, 1400], [540, 640]];
  N.ideas.filter(Boolean).slice(0, 8).forEach((w, i) => add(`<div class="note" style="background-color:${tint(i)}"><span data-fit="230">${esc(w)}</span></div>`, ...spot[i], { at: 1.3 + i * .42, how: 'slap', r: (rnd(i + SEED) - .5) * 26, z: 5 + i, wig: .5, cue: 'tick' }));
  add(...words('one more idea', 'bubble gold mid', 440, { at: 4.8, z: 20, cue: 'title' }));
});
const habit = () => N.habit[0] && scene(7, DARK[1], 0, (add, who) => {
  add(...words(N.habit[0], 'bubble gold mid', 330, { at: 0, cue: 'title' })); add(...words(N.habit[1], 'serif cream', 465, { at: 1.2 }));
  add(svg(170, 170, '<path d="M112 14 A72 72 0 1 0 156 112 A58 58 0 1 1 112 14Z" fill="#ffe9a3" stroke="#fff" stroke-width="8" paint-order="stroke"/>'), 180, 640, { at: .3, r: -8 });
  who(300, 1270, [[0, 'sit'], [2, 'sit2'], [3, 'sit'], [4, 'sit2'], [5.4, 'sit']], { at: .2, size: 1.02, laptop: 1, who: 3, z: 4 });
  N.chat.filter(Boolean).slice(0, 5).forEach((x, i, l) => { const me = i !== 1 && i < l.length - 1; add(`<span data-fit="${me ? 610 : 700}"><div class="chat ${me ? 'me' : 'ai'}">${esc(x)}</div></span>`, me ? 745 : 700, 690 + i * 138, { at: 1.5 + i * .85, wig: .3, z: 6, cue: me ? 'tick' : 'arrive' }); });
});
const work = () => N.posts.length && scene(7, LIGHT[3], 1, (add, who) => {
  add(cloud(330), 190, 700, { how: 'left', at: 0, z: 1 }); add(cloud(260), 930, 560, { how: 'right', at: .2, z: 1 }); add(cloud(420), 860, 1500, { how: 'right', at: .3, z: 1 });
  add(...words(N.who === 'they' ? 'also make' : 'also makes', 'hand ink', 310, { at: 0 })); add(...words(N.work, `bubble ${TITLE} mid`, 440, { at: 1, cue: 'title' }));
  const n = N.posts.length, X = { 1: [540], 2: [340, 740], 3: [240, 540, 840] }[n];
  N.posts.forEach((p, i) => add(`<div class="pol"><img src="${p}"></div>`, X[i], n === 3 && i === 1 ? 760 : 800, { at: 1.5 + i * .7, how: 'slap', r: n === 1 ? -2 : [-8, 1, 8][n === 2 ? i * 2 : i], z: 3 + (i === 1), wig: .4, cue: 'photo' }));
  who(540, 1330, [[0, 'stand'], [3.6, 'cheer'], [4.2, 'hips'], [4.7, 'cheer'], [5.3, 'hips'], [5.8, 'cheer']], { at: 3, how: 'up', size: .74, z: 6, who: 1, cue: 'arrive' });
  [[180, 1210], [900, 1190], [250, 1420], [820, 1400]].forEach(([x, y], i) => add(heart(90 + i % 2 * 40, i % 2 ? '#ff8fb3' : '#ff4d6d'), x, y, { at: 3.7 + i * .3, r: (i - 1.5) * 9, z: 5, cue: 'sparkle' }));
});
const plan = () => scene(6, LIGHT[4], 2, (add, who) => {
  add(...words(N.question || `${HE[2]} a plan?`, 'serif dark', 380, { at: 0 }));
  who(540, 1090, [[0, 'think'], [2.5, 'shrug'], [3.2, 'shrug2'], [3.9, 'shrug'], [4.6, 'shrug2']], { at: .2, size: 1.12, who: 1, z: 4, cue: 'arrive' });
  add(line(150, 200, 'M30 60 Q34 14 78 14 Q124 16 120 62 Q116 96 78 112 V140 M78 178 v2', '#2b4ea2', 20), 880, 700, { at: 1, how: 'draw', r: 10, cue: 'knob' });
  add(...words(N.answer || 'absolutely not.', `bubble ${TITLE} mid`, 520, { at: 2.5, cue: 'title' }));
});
const bye = () => scene(9, HOME, 3, (add, who) => {
  add(...words("that's", 'hand ink', 300, { at: 0 })); add(...words(N.name + '.', `bubble ${TITLE} big`, 460, { at: .6, cue: 'title' }));
  who(215, 1130, [[0, 'stand'], [2.6, 'hips'], [5.5, 'cheer'], [6.1, 'hips'], [6.6, 'cheer'], [7.2, 'hips']], { at: 1.6, size: .72, z: 3, who: 3, cue: 'arrive' });
  who(865, 1130, [[0, 'stand'], [3, 'shrug'], [5.5, 'cheer'], [6.1, 'shrug'], [6.6, 'cheer'], [7.2, 'shrug']], { at: 2, size: .72, z: 3, who: 2, cue: 'arrive' });
  who(540, 1060, [[0, 'stand'], [2, 'wave'], [2.5, 'wave2'], [3, 'wave'], [3.5, 'hips'], [5.5, 'cheer'], [6.1, 'hips'], [6.6, 'cheer'], [7.2, 'wave']], { at: 1, size: .98, z: 4, who: 1, cue: 'arrive' });
  N.ends.forEach((t, i) => t && add(tag(t, tint(i)), [190, 520, 860][i], [1475, 1500, 1475][i], { at: 2.4 + i * .35, r: [-4, 2, 4][i], z: 8, cls: 'small', cue: 'tick' }));
  add(...words(N.bye, 'serif dark', 1625, { at: 3.7, cue: 'key' }));
  [[150, 700, 5.5], [930, 690, 5.8], [110, 900, 6.6], [975, 880, 6.9], [180, 560, 7.6]].forEach(([x, y, at], i) => add(bits[i % 2](90 + i % 3 * 16, ['#ffcf3f', '#ff4d6d', '#4aa3ff'][i % 3]), x, y, { at, r: (i - 2) * 8, z: 2, cue: i % 2 ? 'tick' : 'sparkle' }));
});
hello(); does(); mixed([made, ideas, habit, work], 3).forEach(f => f()); plan(); bye();
const LENGTH = Math.round((start - .55 * B) * 30) / 30;
