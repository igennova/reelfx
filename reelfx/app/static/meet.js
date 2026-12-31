/* Trending: "Meet me". A photo and a few blanks -> a finished reel. No video and no AI needed. Uses $, api, reach, esc and say from the page. */
(() => {
  const M = { id: localStorage.getItem('reelfx-meet') || '', b: null, st: { faces: [], posts: [], shot: null }, roles: {}, t: null, D: 0, queue: [], tracing: false, on: false, busy: 0, job: null };
  const TOPS = [['hoodie', 'Hoodie'], ['tee', 'T-shirt'], ['stripes', 'Striped top'], ['flannel', 'Open check shirt']], LEGS = [['trousers', 'Trousers'], ['skirt', 'Skirt']];
  const LINES = [['title', 'You are', 1], ['line', 'Then it says', 1], ['tags', 'Around you', 4], ['about', 'Under what you made', 1], ['madeTags', 'Its tags', 3], ['ideas', 'In your head', 8], ['habit', 'Your habit', 2], ['chat', 'The chat', 5],
    ['work', 'What you make', 1], ['question', 'The question', 1], ['answer', 'The answer', 1], ['ends', 'Your three sides', 3], ['bye', 'Last line', 1]];
  const css = document.createElement('style'); css.textContent = `
  #meet { position:fixed; inset:0; z-index:9; display:none; background:var(--bg); } #meet.open { display:grid; grid-template-columns:minmax(340px,460px) 1fr; }
  .mt-f { overflow:auto; padding:20px 22px 40px; border-right:1px solid var(--line); } .mt-top { display:flex; align-items:center; gap:10px; margin-bottom:4px; } .mt-top h2 { font-size:21px; letter-spacing:-.03em; font-weight:650; flex:1; }
  .mt-f h3 { font-size:14px; font-weight:650; margin:26px 0 9px; } .mt-f h3 small, .mt-f p { color:var(--muted); font-weight:400; font-size:12.5px; } .mt-f h3 small { margin-left:7px; } .mt-f input[type=text], .mt-f select { width:100%; } .mt-r { display:flex; gap:8px; margin-top:8px; } .mt-r > * { flex:1; min-width:0; }
  .mt-pics { display:flex; gap:9px; flex-wrap:wrap; } .mt-pic { position:relative; width:92px; height:104px; border-radius:14px; background:var(--field); border:1px solid var(--line2); overflow:hidden; } .mt-pic img { width:100%; height:100%; object-fit:contain; } .mt-pic.raw img { object-fit:cover; }
  .mt-pic .x { position:absolute; top:3px; right:3px; width:28px; height:28px; border-radius:50%; border:0; font-size:16px; background:#000c; color:#fff; cursor:pointer; line-height:1; } .mt-pic .o { position:absolute; left:5px; right:5px; bottom:5px; height:22px; border-radius:99px; border:0; background:#000a; color:#fff; font-size:11px; cursor:pointer; } .mt-pic.need { border-color:#ffb03a; } .mt-pic.need .o { background:#ffb03a; color:#000; font-weight:650; }
  .mt-add { width:92px; height:104px; border-radius:14px; border:1px dashed var(--line2); background:var(--raised); color:var(--text); font:inherit; font-size:12px; cursor:pointer; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:5px; } .mt-add b { font-size:22px; font-weight:400; } .mt-add:hover, .mt-add.over { background:var(--hover); border-color:#fff; } .mt-add.big { width:100%; height:118px; font-size:13.5px; }
  .mt-f input[type=color] { width:42px; height:38px; flex:none; padding:3px; border-radius:12px; border:1px solid var(--line2); background:var(--field); cursor:pointer; } .mt-f details { margin-top:24px; border:1px solid var(--line); border-radius:16px; padding:12px 14px; } .mt-f summary { cursor:pointer; font-weight:600; font-size:13.5px; } .mt-f details label { display:block; margin-top:13px; font-size:12px; color:var(--muted); } .mt-f details input { margin-top:6px; }
  .mt-two { display:grid; grid-template-columns:1fr 1fr; gap:0 7px; } .mt-chk { display:flex; align-items:center; gap:9px; margin-top:22px; font-size:13.5px; cursor:pointer; }
  .mt-v { display:flex; flex-direction:column; align-items:center; justify-content:center; gap:14px; padding:20px; min-width:0; min-height:0; } .mt-ph { position:relative; height:min(100%, 78vh); aspect-ratio:9/16; border-radius:26px; overflow:hidden; box-shadow:0 26px 70px #000b,0 0 0 1px #ffffff1f; background:#f3ecdf; max-width:100%; min-height:0; flex:0 1 auto; } .mt-ph iframe, .mt-ph video { position:absolute; inset:0; width:100%; height:100%; border:0; } .mt-ph iframe { opacity:0; } .mt-ph iframe.on { opacity:1; }
  .mt-bar { display:flex; align-items:center; gap:10px; width:min(560px,100%); } .mt-bar input { flex:1; } .mt-act { display:flex; gap:9px; flex-wrap:wrap; justify-content:center; align-items:center; } .mt-say { min-height:18px; font-size:13px; color:var(--muted); text-align:center; } .mt-say.bad { color:var(--err); }
  .mt-draw { position:absolute; inset:0; z-index:3; background:#0b0b0cf2; display:none; flex-direction:column; align-items:center; justify-content:center; gap:14px; padding:20px; } .mt-draw.open { display:flex; } .mt-draw canvas { border-radius:18px; cursor:crosshair; touch-action:none; } .mt-draw p { color:var(--muted); font-size:14px; text-align:center; }
  @media (max-width:820px) { #meet.open { grid-template-columns:1fr; grid-template-rows:auto auto; overflow:auto; } .mt-f { border:0; overflow:visible; } .mt-ph { height:auto; width:min(300px,80vw); } }
  .trend { padding:14px 14px 2px; } .trend button { width:100%; display:flex; align-items:center; gap:13px; text-align:left; padding:11px; border-radius:var(--r); border:1px solid var(--line2); background:var(--glass); color:var(--text); font:inherit; cursor:pointer; transition:background .15s; } .trend button:hover { background:var(--hover); } .trend b { display:block; font-size:14px; } .trend small { color:var(--muted); font-size:12.5px; line-height:1.4; display:block; margin-top:2px; }
  .mt-open .mt-ic { width:54px;height:72px;flex:none;border-radius:11px;overflow:hidden; } .mt-open .mt-ic svg { width:50px; }
  .mt-ic { width:100%; height:100%; background:repeating-conic-gradient(from 0deg at 50% 60%,#ffdf8a 0 9deg,#ffd06a 9deg 18deg); display:flex; align-items:center; justify-content:center; overflow:hidden; } .mt-ic svg { width:165px; filter:drop-shadow(0 6px 5px #0004); }`;
  document.head.append(css);
  const IC = '<span class="mt-ic"><svg viewBox="0 0 100 120"><g stroke="#fff" stroke-width="11" stroke-linejoin="round" paint-order="stroke"><path d="M30 74h40l6 46H24Z" fill="#e2574c"/><path d="M20 42q0 38 30 38t30-38Z" fill="#e8b48c"/><path d="M14 46Q8 8 40 12q14-12 28 0 24 0 18 34-34-2-40-10-14 12-32 10Z" fill="#33262a"/></g><path d="M20 42q0 38 30 38t30-38Z" fill="#e8b48c"/><circle cx="39" cy="53" r="4"/><circle cx="61" cy="53" r="4"/><path d="M39 63q11 10 22 0" stroke="#a33d3d" stroke-width="4" fill="none" stroke-linecap="round"/></svg></span>';
  const door = `<button class="mt-open" onclick="openMeet()">${IC}<span><b>Meet me</b><small>The "this is me" paper reel. Add a photo, fill in the blanks. No video, no AI.</small></span></button><div class="mt-say bad" role="alert" hidden></div>`;
  $('paneTpl').querySelector('.lttl').insertAdjacentHTML('afterend', `<div class="sechead"><b>Trending</b><small>Made from a photo. You don't need a video.</small></div><div class="trend">${door}</div>`);
  $('linkBox').insertAdjacentHTML('afterend', `<div class="link"><div class="or">no video? start with a photo</div><div class="trend" style="padding:0">${door}</div></div>`);
  addTrend({ name: 'Meet me', text: 'The "this is me" paper reel: your face on a paper body, moving through your day.', needs: 'You need: one photo of you', open: () => openMeet(), art: IC });
  const el = document.createElement('div'); el.id = 'meet'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true'); el.setAttribute('aria-label', 'Meet me');
  el.innerHTML = `<div class="mt-f" id="mtF"></div><div class="mt-v"><div class="mt-ph" id="mtPh"></div>
    <div class="mt-bar"><button class="btn sm" id="mtPlay">▶ Play</button><input type="range" id="mtSeek" min="0" max="1000" value="0" aria-label="Where in the video"><span class="meta" id="mtT">0:00</span></div>
    <div class="mt-act"><button class="btn" id="mtMix" title="Other colours, backgrounds, poses and order">⟳ Shuffle look</button><button class="btn primary" id="mtOut">Export MP4</button><a class="btn" id="mtDl" download style="display:none">Download</a><button class="btn ghost" id="mtStop" style="display:none">Cancel</button></div><div class="mt-say" id="mtSay" role="status"></div></div>
    <div class="mt-draw" id="mtDraw"><p>Draw one line all the way round your head and hair.</p><canvas id="mtCv"></canvas><div class="mt-act"><button class="btn" id="mtNo">Cancel</button></div></div><input type="file" id="mtFile" accept="image/*,.heic,.heif" multiple hidden>`;
  document.body.append(el);
  const note = (t, bad, preview) => { M.oops = !!preview; $('mtSay').textContent = t || ''; $('mtSay').classList.toggle('bad', !!bad); };
  const cutting = 'Cutting it out…', cutDone = () => { if ($('mtSay').textContent === cutting) note(''); };      // (not a newer message)
  const file = f => `/files/${M.id}/${f}`, got = r => { M.id = r.id; localStorage.setItem('reelfx-meet', M.id); if (r.state) M.st = r.state; };
  const start = () => ({ name: '', who: 'they', role: 'creator', made: '', seed: Math.floor(Math.random() * 9000), music: 'tune', sounds: true, from: 0, wear: { top: 'hoodie', color: '#e2574c', bottom: 'trousers', legs: '#46648f' } });
  const opts = (l, v) => l.map(([k, n]) => `<option value="${k}"${k === v ? ' selected' : ''}>${n}</option>`).join('');
  const pics = (kind, l) => l.map((p, i) => { const f = kind === 'faces' ? (p.head ? 'meet/' + p.head.src : p.photo) : 'meet/' + p, need = kind === 'faces' && !p.head;
    return `<div class="mt-pic ${kind === 'faces' ? (need ? 'raw need' : '') : 'raw'}"><img src="${esc(file(f))}" alt=""><button class="x" data-x="${kind}" data-i="${i}" aria-label="Remove">×</button>${kind === 'faces' ? `<button class="o" data-o="${i}">${need ? 'Draw round it' : 'Fix the edge'}</button>` : ''}</div>`; }).join('');
  function drawPics() {
    const f = M.st.faces, p = M.st.posts;
    $('mtFaces').innerHTML = pics('faces', f) + (f.length < 4 ? `<button class="mt-add ${f.length ? '' : 'big'}" data-add="faces"><b>+</b>${f.length ? 'Another face' : 'Add your photo'}</button>` : '');
    $('mtPosts').innerHTML = pics('posts', p) + (p.length < 3 ? '<button class="mt-add" data-add="posts"><b>+</b>Picture</button>' : '');
    $('mtShot').innerHTML = M.st.shot ? pics('shot', [M.st.shot]) : '<button class="mt-add" data-add="shot"><b>+</b>Screenshot</button>';
  }
  function drawSong() {
    const n = M.st.song, own = M.b.music === 'own';
    $('mtSong').innerHTML = !own ? (M.b.music === 'none' ? '<p>Good when you add a trending sound in Instagram.</p>' : '') : !n ? '<button class="btn sm" data-add="song">+ Add an MP3, M4A or video</button><p style="margin-top:8px">Use a sound you made or are allowed to use.</p>'
      : `<div class="mt-r" style="align-items:center"><span style="flex:2;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">♪ ${esc(n)}</span><button class="btn sm" data-add="song" style="flex:none">Change</button><button class="btn sm" data-x="song" data-i="0" style="flex:none">Remove</button></div><label class="mt-chk" style="margin-top:9px">Start at second <input type="number" data-k="from" min="0" max="3600" step="0.5" value="${+M.b.from || 0}" style="width:90px"></label>`;
  }
  function form() {
    const b = M.b, r = M.roles[b.role], t = (k, i) => i === undefined ? b[k] || '' : (b[k] || [])[i] || '';
    const own = { question: { he: 'does he have', she: 'does she have', they: 'do they have' }[b.who] + ' a plan?', answer: 'absolutely not.', bye: 'follow for more chaos' };
    const line = (k, i, hint) => `<input type="text" data-k="${k}"${i === undefined ? '' : ` data-i="${i}"`} maxlength="${M.long[k]}" value="${esc(t(k, i))}" placeholder="${esc(hint)}">`;
    $('mtF').innerHTML = `<div class="mt-top"><h2>Meet me</h2><button class="btn sm" id="mtX">Close</button></div><p>The "this is me" paper reel, about 25 seconds. Everything stays on this computer.</p>
      <h3>Your photo</h3><div class="mt-pics" id="mtFaces"></div><p style="margin-top:8px">Face the camera, full head in the photo, no cap or hood. Two or three with different expressions look best.</p>
      <h3>You</h3>${line('name', undefined, 'Your name')}<div class="mt-r"><select data-k="who" aria-label="How it talks about you">${opts([['he', 'He'], ['she', 'She'], ['they', 'They']], b.who)}</select><select data-k="role" aria-label="What you do" style="flex:2">${opts(Object.entries(M.roles).map(([k, x]) => [k, x.label]), b.role)}</select></div>
      <h3>Something you made <small>optional</small></h3>${line('made', undefined, 'Its name: an app, a page, a shop')}<div class="mt-pics" id="mtShot" style="margin-top:9px"></div>
      <h3>Your work <small>optional, up to 3 pictures</small></h3><div class="mt-pics" id="mtPosts"></div>
      <h3>Clothes</h3><div class="mt-r"><select data-w="top" aria-label="Top">${opts(TOPS, b.wear.top)}</select><input type="color" data-w="color" value="${esc(b.wear.color)}" aria-label="Colour of the top"></div><div class="mt-r"><select data-w="bottom" aria-label="Bottom">${opts(LEGS, b.wear.bottom)}</select><input type="color" data-w="legs" value="${esc(b.wear.legs)}" aria-label="Colour of the bottom"></div>
      <h3>Sound</h3><select data-k="music" aria-label="Music">${opts([['tune', 'Our tune'], ['own', 'My own song or voice'], ['none', 'No music']], b.music)}</select><div id="mtSong" style="margin-top:9px"></div>
      <label class="mt-chk" style="margin-top:12px"><input type="checkbox" data-k="sounds"${b.sounds ? ' checked' : ''}> Small sounds <span style="color:var(--muted)">(pops, swooshes, typing)</span></label>
      <details${M.more ? ' open' : ''} id="mtMore"><summary>Change the words</summary><p style="margin-top:8px">An empty box keeps our line. Type - to take it out.</p>${LINES.map(([k, nm, n]) => `<label>${nm}${n > 1 ? `<span class="mt-two">${Array.from({ length: n }, (_, i) => line(k, i, r[k][i])).join('')}</span>` : line(k, undefined, r[k] || own[k])}</label>`).join('')}</details>`;
    drawPics(); drawSong();
  }
  /* the preview: made again a moment after you stop typing, at the place where you were */
  let wait = 0;
  const soon = (ms = 650) => { clearTimeout(wait); localStorage.setItem('reelfx-meet-blanks', JSON.stringify(M.b)); wait = setTimeout(show, ms); };
  async function show() {
    const mine = ++M.busy;
    try {
      const r = await api('/api/meet/page', { id: M.id || undefined, blanks: M.b }); if (mine !== M.busy) return; got(r); M.D = r.seconds; if (M.oops) note('');
      const f = document.createElement('iframe'); f.title = 'Preview'; f.src = `${r.page}?play=${Math.min(M.t ?? 2.4, r.seconds - .1).toFixed(2)}&v=${Date.now()}`; f.allow = 'autoplay';
      M.next = f; $('mtPh').append(f);
    } catch (e) { if (mine === M.busy) note(e.message, true, true); }
  }
  addEventListener('message', e => {
    if (e.origin !== location.origin || !e.data || !e.data.meet) return;
    if (M.next && e.source === M.next.contentWindow) { $('mtPh').querySelectorAll('iframe,video').forEach(x => x !== M.next && x.remove()); M.now = M.next; M.next = null; M.now.classList.add('on'); }
    if (!M.now || e.source !== M.now.contentWindow) return;
    M.t = e.data.t; M.on = e.data.on; $('mtPlay').textContent = M.on ? '❚❚ Pause' : '▶ Play'; $('mtSeek').value = 1000 * M.t / e.data.D; $('mtT').textContent = `${fmtT(M.t)} / ${fmtT(e.data.D)}`;
  });
  const film = () => M.now && M.now.isConnected && M.now.contentWindow.meet;
  $('mtPlay').onclick = () => film() && film().toggle(); $('mtSeek').oninput = e => film() && film().seek(e.target.value / 1000 * M.D);
  $('mtMix').onclick = () => { M.b.seed = Math.floor(Math.random() * 9000); soon(0); };
  async function send(kind, files) {
    for (const f of files) {
      note(kind === 'song' ? 'Adding your sound…' : kind === 'faces' ? 'Cutting your head out… The first photo can take a few minutes.' : 'Adding your picture…');
      try {
        const r = await reach(`/api/meet/photo?kind=${kind}&name=${encodeURIComponent(f.name)}${M.id ? '&id=' + M.id : ''}`, { method: 'POST', body: f }), j = await r.json(); if (!r.ok) throw new Error(j.error);
        got(j); drawPics(); drawSong(); note('');
        const n = M.st.faces.length - 1; if (kind === 'faces' && !M.st.faces[n].head) trace(n);
      } catch (e) { note(e.message, true); break; }
    }
    soon(0);
  }
  $('mtFile').onchange = e => { const l = [...e.target.files]; e.target.value = ''; send(M.kind, ['shot', 'song'].includes(M.kind) ? l.slice(0, 1) : l); };
  el.addEventListener('click', async e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.add) { M.kind = b.dataset.add; const f = $('mtFile'), one = M.kind === 'song'; f.accept = one ? 'audio/*,video/mp4,video/quicktime,.mp3,.m4a,.wav' : 'image/*,.heic,.heif'; f.click(); }
    if (b.dataset.x) { try { got(await api('/api/meet/remove', { id: M.id, kind: b.dataset.x, i: +b.dataset.i })); drawPics(); drawSong(); soon(0); } catch (x) { note(x.message, true); } }
    if (b.dataset.o) trace(+b.dataset.o);
    if (b.id === 'mtX') close();
  });
  el.addEventListener('dragover', e => { e.preventDefault(); e.stopPropagation(); }); el.addEventListener('drop', e => { e.preventDefault(); e.stopPropagation(); const z = e.target.closest('#mtPosts,#mtShot'), k = z ? { mtPosts: 'posts', mtShot: 'shot' }[z.id] : 'faces'; const l = [...e.dataTransfer.files], a = l.filter(f => /^(audio|video)\//.test(f.type)).slice(0, 1), p = l.filter(f => !a.includes(f));
    if (a.length) { M.b.music = 'own'; $('mtF').querySelector('[data-k=music]').value = 'own'; send('song', a); } if (p.length) send(k, p); });
  $('mtF').addEventListener('input', e => {
    const x = e.target, k = x.dataset.k, v = x.type === 'checkbox' ? x.checked : x.value; if (x.dataset.w) M.b.wear[x.dataset.w] = v; else if (!k) return;
    else if (x.dataset.i !== undefined) (M.b[k] = M.b[k] || [])[+x.dataset.i] = v; else M.b[k] = v;
    if (k === 'music') { M.b.from = M.b.from || 0; drawSong(); }
    if (k === 'role' || k === 'who') { M.more = $('mtMore').open; form(); $('mtF').querySelector(`[data-k=${k}]`).focus(); } soon();
  });
  /* round the head by hand: where the computer cannot find it, long hair, a cap */
  let line = null;
  const shut = () => { $('mtDraw').classList.remove('open'); M.tracing = false; if (M.queue.length) trace(M.queue.shift()); };      // then the next photo that needs one
  function trace(i) {
    if (M.tracing) { M.queue.push(i); return; } M.tracing = true;
    const im = new Image(), c = $('mtCv'), g = c.getContext('2d'); line = null;
    im.onload = () => {
      const k = Math.min(innerWidth * .8 / im.width, innerHeight * .7 / im.height), d = devicePixelRatio || 1; c.style.width = im.width * k + 'px'; c.style.height = im.height * k + 'px'; c.width = im.width * k * d; c.height = im.height * k * d;
      const paint = () => { g.drawImage(im, 0, 0, c.width, c.height); if (!line) return; g.beginPath(); line.forEach(([x, y], n) => g[n ? 'lineTo' : 'moveTo'](x * c.width, y * c.height)); g.lineWidth = 5 * d; g.strokeStyle = '#fff'; g.lineJoin = 'round'; g.stroke(); };
      const at = e => { const r = c.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]; };
      c.onpointerdown = e => { c.setPointerCapture(e.pointerId); line = [at(e)]; paint(); }; c.onpointermove = e => { if (line) { line.push(at(e)); paint(); } };
      c.onpointerup = async () => { const pts = line; line = null; if (!pts || pts.length < 8) return; try { note(cutting); got(await api('/api/meet/trace', { id: M.id, i, points: pts })); drawPics(); cutDone(); soon(0); shut(); } catch (x) { $('mtDraw').querySelector('p').textContent = x.message; paint(); cutDone(); } };
      paint(); $('mtDraw').querySelector('p').textContent = 'Draw one line all the way round your head and hair.'; $('mtDraw').classList.add('open');
    };
    im.onerror = shut; im.src = file(M.st.faces[i].photo);
  }
  $('mtNo').onclick = shut;
  $('mtOut').onclick = async () => {
    if (!M.b.name.trim()) { note('Type your name first.', true); $('mtF').querySelector('[data-k=name]').focus(); return; }
    if (M.st.faces.some(f => !f.head)) { note('One photo still needs a line round the head.', true); return; }
    if (M.b.music === 'own' && !M.st.song) { note('Add your sound first, or pick another one under Sound.', true); return; }
    clearTimeout(wait); $('mtOut').disabled = true; $('mtDl').style.display = 'none'; note('Starting…');
    try {
      const r = await api('/api/meet/render', { id: M.id || undefined, blanks: M.b }); got(r); M.job = r.job; $('mtStop').style.display = '';
      for (let lost = 0, j; ;) {
        await new Promise(k => setTimeout(k, 900));
        try { j = await api('/api/job/' + r.job); lost = 0; } catch (e) { if (++lost < 10) continue; throw new Error('Lost contact with reelfx. Is it still running?'); }
        if (j.status === 'error') throw new Error(j.error || 'It did not work. Try again.');
        if (j.status === 'done') { $('mtDl').href = j.result.video; $('mtDl').download = (M.b.name.trim().replace(/[^\p{L}\p{N}]+/gu, '-') || 'meet-me') + '.mp4'; $('mtDl').style.display = ''; note('Your video is ready.'); break; }
        note(`${j.stage || 'Working'}… about a minute. You can keep editing.`);
      }
    } catch (e) { note(e.message, true); }
    M.job = null; $('mtOut').disabled = false; $('mtStop').style.display = 'none';
  };
  $('mtStop').onclick = () => M.job && api(`/api/job/${M.job}/cancel`, {}).catch(() => {});
  const close = () => { if (film() && M.on) film().toggle(); el.classList.remove('open'); };
  /* the editor under it must not hear Delete, undo and the rest */
  addEventListener('keydown', e => { if (!el.classList.contains('open')) return; e.stopImmediatePropagation(); if (e.key !== 'Escape') return; if ($('mtDraw').classList.contains('open')) shut(); else close(); }, true);
  window.openMeet = async () => {
    const buttons = document.querySelectorAll('.mt-open');
    if (buttons[0]?.disabled) return;
    for (const button of buttons) {
      button.disabled = true;
      button.nextElementSibling.hidden = true;
    }
    try {
      const r = await api('/api/meet?id=' + M.id); M.roles = r.roles; M.long = r.long; if (r.state) M.st = r.state; else { M.id = [...crypto.getRandomValues(new Uint8Array(6))].map(x => x.toString(16).padStart(2, '0')).join(''); M.st = { faces: [], posts: [], shot: null }; }
      let was = null; try { was = JSON.parse(localStorage.getItem('reelfx-meet-blanks')); } catch (e) {}
      M.b = Object.assign(start(), was || {}); if (typeof M.b.music !== 'string') M.b.music = M.b.music === false ? 'none' : 'tune'; M.b.wear = Object.assign(start().wear, M.b.wear); if (!M.roles[M.b.role]) M.b.role = 'creator';
      el.classList.add('open'); form(); note(''); show();
    } catch (e) {
      // Static files can update while an older server is still finishing a render.
      const message = e.status === 404
        ? 'This session is running an older version of ReelFX. Once exports finish, restart ReelFX and try again.'
        : e.message;
      for (const button of buttons) {
        button.nextElementSibling.textContent = message;
        button.nextElementSibling.hidden = false;
      }
      setStage(message, 0);
    } finally {
      for (const button of buttons) button.disabled = false;
    }
  };
  if (new URLSearchParams(location.search).get('meet') === '1') window.openMeet();
})();
