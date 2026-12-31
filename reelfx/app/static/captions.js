/* The Captions tab: a style, its colours, its size and its place, for the whole video or for one part of it, and the captions drawn live on the
   video, where you can drag them. The export draws the same thing in reelfx/looks/textfx.py: keep the two in step. Uses $, S, esc, snap, drawTl … from the page. */
const CAP = {                 // id: [letters' size, how wide a letter is, words and letters at a time, top, text colour, second colour, what the second colour is]
  big:[200, .52, 5, 28, .56, '#ffffff', '#4fc41b', 'Big word'], shine:[165, .6, 5, 28, .56, '#ffffff', '#ffe812', 'Big word'], solid:[205, .54, 5, 28, .56, '#ffffff', '#ff7a1a', 'Big word'],
  chrome:[205, .54, 5, 28, .56, '#ffffff', '#c3ccd6', 'Metal'], serif:[84, .56, 5, 28, .72, '#ffffff', '#ffffff', 'Italic word'], sticker:[160, .62, 5, 28, .56, '#ffffff', '#ff2a44', 'Big word'],
  plain:[54, .64, 4, 24, .76, '#ffffff'], bold:[74, .8, 4, 24, .72, '#ffffff', '#ffd400', 'Spoken word'], glow:[66, .68, 4, 24, .70, '#ffffff', '#2ec4ff', 'Glow'],
  curve:[74, .8, 4, 20, .68, '#ffffff', '#ffd400', 'Spoken word'], marker:[92, .5, 4, 24, .70, '#ffffff', '#ffd400', 'Hero word'], bubble:[84, .6, 4, 24, .70, '#ffffff', '#ff4f9a', 'Outline'],
  highlight:[64, .8, 4, 24, .72, '#ffffff', '#7c5cff', 'Pill'], gradient:[72, .8, 4, 24, .70, '', '', 'Second colour'], neon:[76, .8, 4, 24, .66, '#ffffff', '', 'Glow'],
  studio:[44, .86, 4, 24, .80, '#ffffff'], cinema:[44, .6, 4, 24, .86, '#ffffff'], boxed:[52, .66, 4, 24, .74, '#ffffff', '#ffd400', 'Spoken word'], pop:[62, .95, 4, 24, .66, '#111111', '', 'Pills'],
  colorbox:[66, .8, 3, 18, .70, '#ffffff', '', 'Box'], creator:[60, .96, 4, 24, .78, '#ffffff', '#ffffff', 'Hero word box'], signature:[78, .5, 4, 24, .70, '#f7f4ef', '#ff2a44', 'Hero word'],
  story:[70, .62, 6, 30, .70, '#ffffff', '#ffffff', 'Cursor'], typewriter:[50, .6, 5, 26, .72, '#ffffff', '#3df0c6', 'Cursor'], bounce:[66, .8, 4, 24, .70, '#ffffff', '#3df0c6', 'Hero word'],
  slide:[60, .66, 4, 24, .72, '#ffffff', '#ffd400', 'Hero word'], zoom:[150, .8, 1, 14, .60, '#ffffff', '#ffd400', 'Hero word'], outline:[78, .8, 4, 24, .70, '#ffffff', '#ffffff', 'Fill'], glitch:[68, .8, 4, 24, .70, '#ffffff'] };
const DUO = ['big', 'shine', 'solid', 'chrome', 'serif', 'sticker'];      // two sizes, drawn by duo.css
const LINE = { big:.25, shine:.21, solid:.19, chrome:.19, serif:.53, sticker:.2 };
const INKS = ['#ffffff', '#111111', '#ffd400', '#ff7a1a', '#ff2a44', '#ff4f9a', '#a56bff', '#2ec4ff', '#3df0c6', '#b6ff2b'];
const PLACE_Y = { Top:.2, Middle:.5, Bottom:.72 };
const capName = (id) => (TEXT.find(t => t[0] === id) || [0, id])[1];
const inkOn = (h) => { const [r, g, b] = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)); return .299 * r + .587 * g + .114 * b > 150 ? '#111111' : '#ffffff'; };
const capOpen = () => S.lib === 'cap' && document.body.dataset.mode !== 'ai';
S.capLook = {}; S.capMore = false;

// ---- drawing a caption: the same numbers as textfx.py
const frameSize = () => { const [a, b] = S.format.split(':').map(Number), m = 1080 / Math.min(a, b); return [a * m, b * m]; };
const capPlain = (w) => w.toLowerCase().replace(/[^\p{L}\p{M}\p{N}]/gu, ''), capBare = (w) => w.trim().replace(/^[,.;:"]+|[,.;:"]+$/g, '') || w.trim();
const SMALL = new Set(`a an the and or but so if of to in on at for from with by as is are am was were be been do did does have has had it its this that these those there
i im ive you your youre he she we they me my him her his our us them their what when where which who how why not no yes just really very also then than because about into
will would can could should going like hai hain tha thi the ho hoga ka ki ke ko se me mein main aur ya par pe toh to bhi hi ye yeh wo woh jo kya ek nahi`.split(/\s+/));
const BEFORE = ['rs', 'inr', 'usd', 'eur', 'top', 'number', 'no'], AFTER = ['k', 'lakh', 'lakhs', 'crore', 'crores', 'percent', 'thousand', 'million', 'billion', 'dollars', 'rupees', 'x'];
const capHere = (p) => p.map((w, i) => `${p[i - 1] || ''} ${w} ${p[i + 1] || ''}`);      // a word and the ones beside it: the same word in another caption is another one
function capSplit(words, big = []) {                     // the huge words of a caption -> [from, to]: split() in textfx.py
  const p = words.map(capPlain), here = capHere(p); let own = here.findIndex(w => big.includes(w)); if (own < 0) own = p.findIndex(w => w && big.includes(w)); if (own >= 0) return [own, own + 1];
  let best = -1, at = 0; p.forEach((w, i) => { const n = /\p{Nd}/u.test(w) ? 100 : SMALL.has(w) ? 0 : [...w].length; if (n >= best) { best = n; at = i; } });
  let a = at, z = at + 1; if (best === 100) { if (a && BEFORE.includes(p[a - 1])) a--; if (z < p.length && AFTER.includes(p[z])) z++; } return [a, z];
}
const capPx = (style) => CAP[style][0] * (DUO.includes(style) && S.format === '16:9' ? .72 : 1);
function capBox(style, look) {                           // where it goes -> [css, how wide it may be]
  const [W, H] = frameSize(), reel = H > W * 1.5;
  if (look.x != null) { const half = Math.min(look.x, 1 - look.x) - .04, tall = Math.min(look.y, 1 - look.y);
    return [`left:${(look.x - half) * 100}%;width:${half * 200}%;top:${(look.y - tall) * 100}%;height:${tall * 200}%;display:flex;flex-direction:column;justify-content:center`, half * 2 * W]; }
  const side = reel ? .115 : .06; let top = H > W ? CAP[style][4] : Math.min(CAP[style][4] + .06, .88);
  if (DUO.includes(style)) top = Math.max(Math.min(top, .97 - 2.5 * capPx(style) * (look.size || 1) / H), .03);
  return [`left:${side * 100}%;right:${side * 100}%;` + (reel && top >= .68 ? 'bottom:23.5%' : `top:${top * 100}%`), W * (1 - 2 * side)];
}
function capArc(text, fs, wide, bend) {
  const n = [...text].reduce((s, c) => s + (c === ' ' ? .4 : .78), 0) || 1, turn = Math.max(Math.abs(bend), 1) * 1.7 * Math.PI / 180, chord = n * Math.sin(turn / 2) / (turn / 2);
  fs = Math.min(fs, wide / (chord + .8));
  const r = n * fs / turn, half = Math.min(turn / 2 * 1.35 + .02, 3), sag = r * (1 - Math.cos(turn / 2)), dx = r * Math.sin(half), dy = r * (1 - Math.cos(half)), up = bend >= 0, y = up ? fs * 1.05 + dy : fs * 1.05 + sag - dy;
  return [`M ${wide / 2 - dx} ${y} A ${r} ${r} 0 ${+(half > Math.PI / 2)} ${+up} ${wide / 2 + dx} ${y}`, sag + fs * 1.4, fs];
}
function capVars(style, look) {
  const d = CAP[style], a = look.accent || d[6], c = look.color || d[5];
  const preset=window.packLibrary?.preset(style);
  if(preset)return 'color:'+c+';--ink:'+a+';font-family:'+preset.font+';font-size:calc('+preset.size*(look.size||1)+' * var(--k));';
  return (c ? `--c:${c};` : '') + (a ? `--a:${a};--ia:${inkOn(a)};` : '') + (look.size ? `--k:calc(var(--k1) * ${look.size});` : '');
}
const capCls = (style, look) => window.packLibrary?.preset(style) ? 'lc packCap '+window.packLibrary.preset(style).effect : `lc ${DUO.includes(style) ? 'duo ' : ''}${style}${look.accent ? ' one' : ''}${look.color ? ' ink' : ''}`;
function capHtml(style, look, ws, i, id) {               // ws: [{w, said, on, k}]
  const d = CAP[style], size = look.size || 1, [box, wide] = capBox(style, look), svg = style === 'curve', long = Math.max(...ws.map(w => w.w.trim().length));
  const words = ws.map((w, n) => `<${svg ? 'tspan' : 'span'} class="w ${w.said ? 'said' : ''} ${w.on ? 'on' : ''} ${w.k ? 'k' : ''} c${n % (style === 'pop' ? 4 : 3)}">${esc(w.w.trim())}</${svg ? 'tspan' : 'span'}>`).join(' ');
  let inner = words, fit = '';
  if (DUO.includes(style)) { const [a, z] = capSplit(ws.map(w => w.w), look.big), f = Math.min(style === 'serif' ? 1 : 1.3, wide / (([...ws.slice(a, z).map(w => capBare(w.w)).join(' ')].length + .6) * d[1] * capPx(style) * size));
    const line = (cls, part) => part.length ? `<div class="${cls}">${part.map(w => { const t = esc(cls === 'h' ? capBare(w.w) : w.w.trim()); return `<span class="w ${w.said ? 'said' : ''}" data-w="${t}">${t}</span>`; }).join(' ')}</div>` : '';
    inner = [line('s', ws.slice(0, a)), line('h', ws.slice(a, z)), line('s', ws.slice(z))].filter(Boolean).join(' '); fit = `font-size:calc(${id.startsWith('arc_') ? d[0] : capPx(style)} * var(--k));` + `--f:${f};--g:${Math.min(1, 1.8 * f, wide / (Math.max(1, ...[...ws.slice(0, a), ...ws.slice(z)].map(w => w.w.trim().length)) * LINE[style] * capPx(style) * size))};`; }
  else if (svg) { const [path, tall, fs] = capArc(ws.map(w => w.w.trim()).join(' '), d[0] * size, wide, look.bend ?? 45);
    inner = `<svg viewBox="0 0 ${wide} ${tall}" style="width:calc(${wide} * var(--k1));height:calc(${tall} * var(--k1))"><path id="${id}" d="${path}" fill="none"/><text style="font-size:${fs}px;stroke-width:${Math.max(2, fs * .07)}px"><textPath href="#${id}" startOffset="50%">${words}</textPath></text></svg>`; }
  else { const f = wide / (long * d[1] * d[0] * size); if (Object.keys(look).length && f < 1) fit = `font-size:calc(${d[0] * f} * var(--k));`; }
  if (style === 'boxed' || style === 'colorbox') inner = `<span class="ln">${inner}</span>`;
  const glow = look.glow ? ` style="filter:drop-shadow(0 0 calc(7 * var(--k)) ${look.glow}) drop-shadow(0 0 calc(26 * var(--k)) ${look.glow})"` : '';
  return `<div class="${capCls(style, look)} b${i % 4}" style="${box};${capVars(style, look)}${fit}"><div class="in"${glow}>${inner}</div></div>`;
}
let capG = [], capKey = '';
const capParts = () => S.segs.filter(g => g.type === 'text');
const capOwner = (t) => capParts().findLast(g => g.t0 <= t && t < g.t1) || null;
function capGroups() {                                   // the words, a caption at a time: each part of the video has its own style (compose.py)
  const parts = capParts(), key = JSON.stringify([S.timed.length, S.fixRev, S.timed[0], S.baseCap, parts.map(g => [S.segs.indexOf(g), g.style, g.t0, g.t1])]); if (key === capKey) return capG;
  const by = []; for (const w of S.timed) {
    const o = capOwner(w.t0), n = o ? S.segs.indexOf(o) : -1;
    if(by.at(-1)?.[0]===n)by.at(-1)[1].push(w);else by.push([n,[w]]);
  }
  capG = [];
  for (const [n, ws] of by) { const style = n < 0 ? S.baseCap : S.segs[n].style, [, , mw, mc] = CAP[style] || CAP.bold; let g = [];
    for (const w of ws) { const p = g[g.length - 1];
      if (p && (g.length >= mw || w.t0 - p.t1 > .45 || /[.,?!;:]$/.test(p.w.trim()) || g.reduce((s, x) => s + x.w.trim().length + 1, 0) + w.w.trim().length > mc)) { capG.push({ n, ws:g }); g = []; } g.push(w); }
    if (g.length) capG.push({ n, ws:g }); }
  capG.sort((a, b) => a.ws[0].t0 - b.ws[0].t0); capKey = key; return capG;
}
let capHtmlNow = '', capAt = -1, capOn = null;
function drawLive() {
  const live = $('live'); if (!live || !S.project) return;
  const showCaps = $('capSw').classList.contains('on') && S.timed.length && (!S.tpl || S.tpl.id === 'custom');
  const hk = !!theHook(), say = hk ? 'Press Preview to see the hook' : 'Live preview · captions appear after Analyze speech';
  $('liveHint').style.display = S.timed.length && !hk ? 'none' : ''; if ($('liveHint').textContent !== say) $('liveHint').textContent = say;
  let html = '';
  if (showCaps) {
    const t = $('srcVid').currentTime, G = capGroups(), end = (g) => g.ws[g.ws.length - 1].t1;
    let i = G.findIndex((g, i) => t >= g.ws[0].t0 - .05 && t < (G[i + 1] ? Math.min(G[i + 1].ws[0].t0 - .04, end(g) + .5) : end(g) + .5));
    // in the Captions tab there is always one to look at and drag, also in a pause
    if (i < 0 && capOpen() && $('srcVid').paused && G.length) i = G.reduce((m, g, j) => Math.abs(g.ws[0].t0 - t) < Math.abs(G[m].ws[0].t0 - t) ? j : m, 0);
    const g = G[i], seg = g && g.n >= 0 ? S.segs[g.n] : null, st = g && (seg ? seg.style : S.baseCap);
    if (g && st !== 'none' && CAP[st]) { const at = Math.max(t, g.ws[0].t0 + .01), keys = new Set(S.words);
      live.dataset.n = g.n; if (capOn !== g) { capOn = g; capAt = i; capBig(); }
      html = capHtml(st, (seg ? seg.cap : S.capLook) || {}, g.ws.map(w => ({ w:w.w, said:w.t0 <= at, on:w.t0 <= at && at < w.t1 + .05, k:keys.has(norm(w.w)) })), i, 'livearc'); }
  }
  if (html !== capHtmlNow) { live.innerHTML = html; capHtmlNow = html; }
  if(live.firstChild && capOn && typeof ReelText!=="undefined"){
    const shift=ReelText.match({target:'caption',a:capOn.ws[0].t0},myRows('positions'));
    live.firstChild.style.translate=shift?(100*shift.x)+'cqw '+(100*shift.y)+'cqh':'';
  }
}

// ---- what you are changing: the part you picked, or the whole video
function capTarget() {                                   // -> {g: a part that is there} or {r: [from, to] of a new one} or {} for the whole video
  const g = S.act != null && S.segs[S.act]; if (g && g.type === 'text') return { g };
  if (S.sel && S.sel[1] - S.sel[0] > .1) return { r:S.sel };
  const c = S.cp != null && capLines().find(x => S.cp >= x.i && S.cp < x.i + x.n);
  if (c) { const o = capOwner(c.a); return o ? { g:o } : { r:[Math.max(c.a - .02, 0), Math.min(c.b + .02, dur())] }; }
  return {};
}
const capNow = () => { const { g } = capTarget(); return g ? { style:g.style, look:g.cap || {} } : { style:S.baseCap, look:S.capLook }; };
function capSet(style, look, target) {                   // look: the whole new one
  if (!S.project) { setStage('Drop a video first.'); return; }
  if (S.guess && S.tpl && S.tpl.id !== 'custom') selectTpl('custom');      // a template reelfx picked by itself is not one to ask about
  withFx('text', capName(style) + ' captions', () => {
    if (inPreview()) { const t = headTime(); showVid('src'); $('srcVid').currentTime = t; }      // you see the change at once there
    const { g, r } = target || capTarget();
    if (r) { addSeg({ type:'text', style, label:capName(style), cap:look }, r); return; }
    snap(); $('capSw').classList.add('on'); S.hookOnly = false; if (g) Object.assign(g, { style, label:capName(style), cap:look }); else { S.baseCap = style; S.capLook = look; }
    renderSegs(); drawTl(); });
}
function addText(style) {                                // a style: its own colours, and the place and size you had
  const { x, y, size, big } = capNow().look, look = {}; if (big) look.big = big; if (x != null) Object.assign(look, { x, y }); if (size) look.size = size;
  if (style !== capNow().style || capTarget().r) capSet(style, look); else capSet(style, { ...capNow().look });
}
function capKept(old, g) {                               // the AI sent this part again: its look stays; in another style, only the place, the size and the big words
  const over = (c) => Math.min(c.t1, g.t1) - Math.max(c.t0, g.t0), near = old.filter(c => over(c) > 0).sort((a, b) => over(b) - over(a)), same = near.find(c => c.style === g.style); if (same) return { cap:same.cap };
  if (!near[0]) return {}; const { x, y, size, big } = near[0].cap || {}; return { cap:JSON.parse(JSON.stringify({ x, y, size, big })) };
}
function capAsked(was, now) {                            // what the AI changed in the look of the whole video goes to the parts too: "make the captions green" is all of them
  const o = ['color', 'accent', 'glow', 'size', 'x', 'y'].filter(k => was[k] !== now[k]); if (!o.length) return;
  for (const g of capParts()) { g.cap = { ...g.cap }; for (const k of o) if (now[k] == null) delete g.cap[k]; else g.cap[k] = now[k]; }
}
function capChange(o) { const now = capNow(), look = { ...now.look, ...o }; Object.keys(look).forEach(k => look[k] == null && delete look[k]); capSet(now.style, look); }
function capCarve(a, b) {                                // a new part takes the words of the ones under it
  S.segs = S.segs.flatMap(g => g.type !== 'text' || g.t1 <= a || g.t0 >= b ? [g] : lessSpan([[g.t0, g.t1]], a, b).map(([x, y]) => ({ ...g, t0:+x.toFixed(2), t1:+y.toFixed(2) })));
}

// ---- the tab
const dotRow = (key, own, now) => `<div class="dots capdots" role="group">${own != null ? `<button class="auto ${now ? '' : 'on'}" title="The style's own" aria-pressed="${!now}" onclick="capChange({ ${key}:null })">${own}</button>` : ''}`
  + INKS.map(c => `<button class="${now === c ? 'on' : ''}" title="${c}" aria-label="${c}" aria-pressed="${now === c}" style="background:${c}" onclick="capChange({ ${key}:'${c}' })"></button>`).join('')
  + `<label class="${now && !INKS.includes(now) ? 'on' : ''}" title="Any colour" ${now && !INKS.includes(now) ? `style="background:${now}"` : ''}><input type="color" aria-label="Any colour" value="${now || '#ffffff'}" onchange="capChange({ ${key}:this.value })"></label></div>`;
function capBig() {                                      // two sizes: the words of the caption you see, click the one to make huge
  const box = $('capBigBox'); if (!box || !capOpen()) return; const g = capG[capAt], seg = g && g.n >= 0 ? S.segs[g.n] : null, st = g && (seg ? seg.style : S.baseCap), on = !!g && DUO.includes(st) && g.ws.length > 1; box.style.display = on ? '' : 'none'; if (!on) return;
  const look = (seg ? seg.cap : S.capLook) || {}, ws = g.ws.map(w => w.w), [a, z] = capSplit(ws, look.big);
  $('capBig').innerHTML = ws.map((w, i) => `<button class="${i >= a && i < z ? 'on' : ''}" aria-pressed="${i >= a && i < z}" onclick="capPick(${i})">${esc(capBare(w))}</button>`).join('');
}
function capPick(i) {
  const g = capG[capAt], seg = g.n >= 0 ? S.segs[g.n] : null, look = { ...((seg ? seg.cap : S.capLook) || {}) }, mine = capHere(g.ws.map(w => capPlain(w.w)));
  look.big = [...(look.big || []).filter(w => !mine.includes(w)), mine[i]].slice(-200); snap(); if (seg) seg.cap = look; else S.capLook = look; drawTl(); capBig();
}
const FIRST = 9;
function renderCap() {
  if (!$('capList')) return; const { g, r } = capTarget(), { style, look } = capNow(), own = S.tpl && S.tpl.id !== 'custom', part = g ? [g.t0, g.t1] : r, all = Object.keys(CAP), more = S.capMore || all.indexOf(style) >= FIRST;
  $('capTarget').innerHTML = !S.project ? 'Drop a video first, then pick how its captions look.' : own ? `<b>${esc(S.tpl.name)}</b> has its own captions. Pick a style here to use these ones instead.`
    : `${part ? `Changing <b>${part[0].toFixed(1)}s – ${part[1].toFixed(1)}s</b>. <button class="lnk" onclick="S.act=S.sel=S.cp=null;drawTl()">Whole video</button>` : 'Changing the <b>whole video</b>. For another style on one part, drag across the timeline, or drag a style onto it.'}`;
  $('capWrite').style.display = S.project && !S.timed.length ? '' : 'none';
  $('capList').innerHTML = all.slice(0, more ? 99 : FIRST).map(id => { const d = CAP[id], on = id === style && !own; FXS['text_' + id] = { type:'text', style:id, label:capName(id) };
    return `<button class="fxc csc ${on ? 'sel' : ''}" aria-pressed="${on}" data-fx="text_${id}" onclick="addText('${id}')" title="Click to use it. Or drag it onto the video or the timeline."><div class="th" data-s="${id}" style="--k1:${(id === 'zoom' ? 24 : id === 'serif' ? 21 : DUO.includes(id) ? 31 : 17) / d[0]}px"></div><b>${esc(capName(id))}</b></button>`; }).join('');
  $('capMoreBtn').style.display = more ? 'none' : ''; capSample();
  const d = CAP[style] || CAP.bold; $('capOpts').style.display = !S.project || own ? 'none' : '';
  const rows = [['Text', style === 'gradient' ? dotRow('color', 'Auto', look.color) : dotRow('color', 'Auto', look.color)]];
  if (d[7]) rows.push([d[7], dotRow('accent', 'Auto', look.accent)]);
  if (!['glow', 'neon'].includes(style)) rows.push(['Glow', dotRow('glow', 'Off', look.glow)]);
  if (!$('capOpts').contains(document.activeElement) || document.activeElement.type !== 'color') $('capCols').innerHTML = rows.map(([n, h]) => `<div class="label">${n}</div>${h}`).join('');
  capBig(); $('capSize').value = look.size || 1; $('capSizeO').textContent = Math.round((look.size || 1) * 100) + '%';
  $('capBendBox').style.display = style === 'curve' ? '' : 'none'; $('capBend').value = look.bend ?? 45;
  $('capPlace').innerHTML = [['Auto', null], ...Object.entries(PLACE_Y)].map(([n, y]) => { const on = y == null ? look.y == null : look.y === y && look.x === .5; return `<button class="${on ? 'on' : ''}" aria-pressed="${on}" onclick="capChange({ x:${y == null ? null : .5}, y:${y} })">${n}</button>`; }).join('');
  $('capParts').innerHTML = capParts().sort((a, b) => a.t0 - b.t0).map(p => { const i = S.segs.indexOf(p); return `<div class="it"><i style="background:${COL.text}"></i><button class="lnk" style="flex:1;text-align:left" onclick="S.act=${i};S.sel=S.cp=null;$('srcVid').currentTime=${p.t0 + .1};drawTl()"><b>${esc(capName(p.style))}</b> · ${p.t0.toFixed(1)}–${p.t1.toFixed(1)}s</button><button aria-label="Remove" onclick="delSeg(${i})">✕</button></div>`; }).join('');
}
const CAPSAY = { big:['Rs', '30,000', 'full', 'course'], shine:['more', 'than', '100+'], solid:['get', 'clients'], chrome:['the', 'future'], serif:["it's", 'beautiful'], sticker:['this', 'is', 'lucky'] };
let beat = 0;
function capSample() { if (!capOpen()) return;           // the cards say their words over and over, drawn like the captions themselves
  document.querySelectorAll('#capList .th').forEach(el => { const id = el.dataset.s, duo = DUO.includes(id), ws = (duo ? CAPSAY[id] : id === 'zoom' ? ['Hey'] : id === 'curve' ? ['your', 'words', 'here'] : ['your', 'words']), at = beat % (ws.length + 1), html = ws.map((w, n) => ({ w, said:duo || n <= at, on:n === at, k:n === 1 }));
    let h = capHtml(id, id === 'curve' ? { bend:60 } : {}, html, 0, 'arc_' + id); if (id === 'curve') h = h.replace(/viewBox="0 0 [\d.]+ ([\d.]+)" style="[^"]*"/, 'viewBox="60 0 720 $1" style="width:92%;height:auto"');
    if (duo) h = h.replace(/--f:[\d.]+/, `--f:${Math.min(1, 74 / (31 * CAP[id][1] * capBare(CAPSAY[id].slice(...capSplit(CAPSAY[id])).join(' ')).length))}`);      // the whole word on the card
    if (el._h !== h) el.innerHTML = el._h = h; }); }
setInterval(() => { beat++; capSample(); }, 520);

// ---- drag the caption on the video; a click opens it in the tab
(() => {
  let d = null, eat = false; const fr = $('frame'), live = $('live'), sz = $('sz');
  live.addEventListener('pointerdown', e => {
    if (e.button !== 0 || !e.target.closest('.lc .in')) return; const f = fr.getBoundingClientRect(), b = live.querySelector('.in').getBoundingClientRect(), n = +live.dataset.n;
    d = { g:n < 0 ? null : S.segs[n], f, x:e.clientX, y:e.clientY, cx:(b.left + b.width / 2 - f.left) / f.width, cy:(b.top + b.height / 2 - f.top) / f.height, on:false }; $('srcVid').pause(); e.preventDefault(); });
  window.addEventListener('pointermove', e => {
    if (!d) return; if (!d.on) { if (Math.hypot(e.clientX - d.x, e.clientY - d.y) < 5) return; d.on = true; d.zones = sz.classList.contains('on'); snap(); if (S.format === '9:16') sz.classList.add('on'); fr.classList.add('capdrag'); }
    let x = d.cx + (e.clientX - d.x) / d.f.width; const y = d.cy + (e.clientY - d.y) / d.f.height; if (Math.abs(x - .5) < .025 && !e.altKey) x = .5; fr.classList.toggle('mid', x === .5);
    const look = { ...((d.g ? d.g.cap : S.capLook) || {}), x:+Math.min(Math.max(x, .2), .8).toFixed(3), y:+Math.min(Math.max(y, .05), .95).toFixed(3) }; if (d.g) d.g.cap = look; else S.capLook = look; });
  const end = () => { if (!d) return; const was = d; d = null; eat = true; setTimeout(() => eat = false, 0); fr.classList.remove('capdrag', 'mid'); if (was.on && !was.zones) sz.classList.remove('on');
    if (!was.on) { S.sel = S.cp = S.rw = null; S.act = was.g ? S.segs.indexOf(was.g) : null; libTab('cap'); } else if (!S.tpl) selectTpl('custom'); drawTl(); renderCap(); };
  window.addEventListener('pointerup', end); window.addEventListener('pointercancel', end);
  fr.addEventListener('click', e => { if (eat) { e.stopPropagation(); e.preventDefault(); } }, true);
})();
const overFrame = (e) => { const r = $('frame').getBoundingClientRect(); return r.width > 0 && e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom; };
function capDrop(spec, e) {                              // a style dropped on the video: there, for the part you picked or the whole video
  const r = $('frame').getBoundingClientRect(), c = (v, a, b) => +Math.min(Math.max(v, a), b).toFixed(3), x = (e.clientX - r.left) / r.width;
  capSet(spec.style, { x:Math.abs(x - .5) < .06 ? .5 : c(x, .2, .8), y:c((e.clientY - r.top) / r.height, .05, .95) });
}
$('capSize').oninput = (e) => { $('capSizeO').textContent = Math.round(e.target.value * 100) + '%'; };
$('capSize').onchange = (e) => capChange({ size:+e.target.value === 1 ? null : +e.target.value }); $('capBend').onchange = (e) => capChange({ bend:+e.target.value });
renderCap();
(function tick() { drawLive(); drawFx(); window.motionTools?.live(); window.packLibrary?.live(); window.demoMatch?.live(); requestAnimationFrame(tick); })();
