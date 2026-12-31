/* Trending: "Memory wall" (reelfx/wall.py). One still clip of you + 10 to 30 clips and photos -> they float round you while the camera moves in.
   Uses $, api, reach, esc, fmtT and setStage from the page, and the form styles of meet.js. */
(() => {
  const M = { id: localStorage.getItem('reelfx-wall') || '', b: null, st: null, t: null, D: 0, busy: 0, job: null, adding: 0 };
  const none = () => ({ main: null, clips: [], song: null, blanks: {} }), RATIO = { '4:5': '4/5', '16:9': '16/9', '9:16': '9/16' };
  const css = document.createElement('style'); css.textContent = `
  #wall { position:fixed; inset:0; z-index:9; display:none; background:var(--bg); } #wall.open { display:grid; grid-template-columns:minmax(340px,460px) 1fr; }
  #wall .mt-ph { background:#0c0c0f; border-radius:20px; } #wall .mt-ph.w { height:auto; width:min(100%, 78vh * 16 / 9); flex:none; } .wl-hint { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; text-align:center; padding:26px; color:var(--muted); font-size:14px; line-height:1.5; }
  .wl-clips { display:grid; grid-template-columns:repeat(auto-fill,minmax(76px,1fr)); gap:7px; } .wl-clips .mt-pic, .wl-clips .mt-add { width:auto; height:62px; border-radius:11px; } .wl-clips .mt-add.big { height:104px; grid-column:1/-1; } .wl-clips .mt-pic img { object-fit:cover; } .wl-clips .mt-pic .x { width:24px; height:24px; font-size:14px; }
  .wl-set { position:relative; border-radius:14px; overflow:hidden; touch-action:none; user-select:none; border:1px solid var(--line2); line-height:0; } .wl-set > img { width:100%; pointer-events:none; }
  .wl-box { position:absolute; border:2px solid #fff; border-radius:8px; box-shadow:0 0 0 2000px #0009; cursor:move; } .wl-box i { position:absolute; width:26px; height:26px; margin:-13px; } .wl-box i::after { content:""; position:absolute; inset:7px; border-radius:50%; background:#fff; box-shadow:0 1px 4px #000a; }
  .wl-box i[data-h="00"] { left:0; top:0; cursor:nwse-resize; } .wl-box i[data-h="10"] { left:100%; top:0; cursor:nesw-resize; } .wl-box i[data-h="01"] { left:0; top:100%; cursor:nesw-resize; } .wl-box i[data-h="11"] { left:100%; top:100%; cursor:nwse-resize; }
  .wl-word { position:absolute; transform:translate(-50%,-50%); font:800 15px/1 Montserrat,sans-serif; color:#111; background:#ffd84d; padding:6px 9px; border-radius:8px; cursor:grab; white-space:nowrap; max-width:70%; overflow:hidden; text-overflow:ellipsis; }
  @media (max-width:820px) { #wall.open { grid-template-columns:1fr; grid-template-rows:auto auto; overflow:auto; } }`;
  document.head.append(css);
  const card = (x, y, w, h, c) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="9" fill="${c}" stroke="#0003"/>`;
  addTrend({ name: 'Memory wall', text: 'Your clips float round you while the camera moves in, until only you and your words are left. For a year, a trip or a launch.', needs: 'You need: one still clip of you, and 10 or more clips or photos', open: () => openWall(),
    art: `<svg viewBox="0 0 300 230" width="100%" height="100%" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="wlG" x2="1" y2="1"><stop stop-color="#5a2bd0"/><stop offset="1" stop-color="#1d1147"/></linearGradient></defs><rect width="300" height="230" fill="url(#wlG)"/>${card(172, 96, 88, 54, '#cfd8ff')}${card(-20, 10, 96, 56, '#ffb35c')}${card(66, -14, 84, 50, '#e8e3d6')}${card(140, 12, 92, 54, '#59c2b5')}${card(222, -10, 100, 60, '#e2574c')}${card(-34, 78, 92, 54, '#7fb8ff')}${card(246, 74, 90, 54, '#ffd84d')}${card(-14, 150, 84, 50, '#f59ac0')}${card(232, 160, 90, 54, '#9fdcb4')}<path d="M92 230q0-70 36-80-8-12-8-26 0-30 30-30t30 30q0 14-8 26 36 10 36 80Z" fill="#0d0b14"/><text x="150" y="192" text-anchor="middle" font-family="Montserrat,sans-serif" font-weight="800" font-size="30" fill="#fff">2026</text></svg>` });
  const el = document.createElement('div'); el.id = 'wall'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true'); el.setAttribute('aria-label', 'Memory wall');
  el.innerHTML = `<div class="mt-f" id="wlF"></div><div class="mt-v"><div class="mt-ph" id="wlPh"><div class="wl-hint" id="wlHint"></div></div>
    <div class="mt-bar"><button class="btn sm" id="wlPlay">▶ Play</button><input type="range" id="wlSeek" min="0" max="1000" value="0" aria-label="Where in the video"><span class="meta" id="wlT">0:00</span></div>
    <div class="mt-act"><button class="btn" id="wlMix" title="Other places for the cards, other moments of your clips">⟳ Shuffle cards</button><button class="btn primary" id="wlOut">Export MP4</button><a class="btn" id="wlDl" download style="display:none">Download</a><button class="btn ghost" id="wlStop" style="display:none">Cancel</button></div><div class="mt-say" id="wlSay" role="status"></div></div><input type="file" id="wlFile" hidden>`;
  document.body.append(el);
  const note = (t, bad) => { $('wlSay').textContent = t || ''; $('wlSay').classList.toggle('bad', !!bad); }, making = 'Making the preview…';
  const file = f => `/files/${M.id}/${f}`, got = r => { M.id = r.id; localStorage.setItem('reelfx-wall', M.id); if (r.state) M.st = r.state; };
  const start = () => ({ word: String(new Date().getFullYear()), line: 'THANK YOU', shape: '4:5', seconds: 15, size: 'm', seed: Math.floor(Math.random() * 9000), music: 'none', from: 0, box: null, spot: null });
  const opts = (l, v) => l.map(([k, n]) => `<option value="${k}"${String(k) === String(v) ? ' selected' : ''}>${n}</option>`).join('');
  const save = () => localStorage.setItem('reelfx-wall-blanks', JSON.stringify(M.b));
  function drawMain() {
    const m = M.st.main;
    $('wlMain').innerHTML = !m ? '<button class="mt-add big" data-add="main"><b>+</b>Add the clip of you</button>'
      : `<div class="wl-set" id="wlSet"><img src="${esc(file('main.jpg?v=' + m.v))}" alt="Your main clip"><div class="wl-box" id="wlBox"><i data-h="00"></i><i data-h="10"></i><i data-h="01"></i><i data-h="11"></i></div><div class="wl-word" id="wlWord"></div></div>
      <p style="margin-top:8px">${m.box || M.b.box ? 'The cards stay out of the white box.' : '<b style="color:var(--text)">No person found, so set the box yourself.</b>'} Drag it over you, and your screen if you want to see it. Drag the yellow word to where it should sit.</p>
      <div class="mt-act" style="justify-content:flex-start;margin-top:8px"><button class="btn sm" data-add="main">Change clip</button>${M.b.box || M.b.spot ? '<button class="btn sm" id="wlAuto">Reset box and word</button>' : ''}</div>`;
    place();
  }
  const box = () => M.b.box || M.st.main.box || [.3, .25, .7, 1], spot = () => M.b.spot || [(box()[0] + box()[2]) / 2, box()[1] + (box()[3] - box()[1]) * .64];
  function place() {
    if (!$('wlBox')) return; const [a, b, c, d] = box(), s = $('wlBox').style, w = $('wlWord'), [x, y] = spot(); s.left = a * 100 + '%'; s.top = b * 100 + '%'; s.width = (c - a) * 100 + '%'; s.height = (d - b) * 100 + '%';
    w.textContent = M.b.word.trim() || M.b.line.trim(); w.style.display = w.textContent ? '' : 'none'; w.style.left = x * 100 + '%'; w.style.top = y * 100 + '%';
  }
  function drawClips() {
    const l = M.st.clips, n = l.length;
    $('wlClips').innerHTML = l.map(c => `<div class="mt-pic"><img src="${esc(file(`clips/${c.n}.jpg`))}" alt="${esc(c.name)}" title="${esc(c.name)}" loading="lazy"><button class="x" data-x="${c.n}" aria-label="Remove ${esc(c.name)}">×</button></div>`).join('') + (n < 40 ? `<button class="mt-add ${n ? '' : 'big'}" data-add="clip"><b>+</b>${n ? 'More' : 'Add clips and photos'}</button>` : '');
    $('wlCount').textContent = !n ? '10 to 30 look best' : n < 10 ? `${n} so far, 10 or more look best` : `${n} added`;
  }
  function drawSong() {
    const n = M.st.song;
    $('wlSong').innerHTML = M.b.music !== 'own' ? '<p>Good when you add a trending sound in Instagram.</p>' : !n ? '<button class="btn sm" data-add="song">+ Add an MP3, M4A or video</button><p style="margin-top:8px">Use a sound you made or are allowed to use.</p>'
      : `<div class="mt-r" style="align-items:center"><span style="flex:2;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">♪ ${esc(n)}</span><button class="btn sm" data-add="song" style="flex:none">Change</button></div><label class="mt-chk" style="margin-top:9px">Start at second <input type="number" data-k="from" min="0" max="3600" step="0.5" value="${+M.b.from || 0}" style="width:90px"></label>`;
  }
  function form() {
    const b = M.b, line = (k, n, hint) => `<input type="text" data-k="${k}" maxlength="${n}" value="${esc(b[k])}" placeholder="${esc(hint)}" aria-label="${esc(hint)}">`;
    $('wlF').innerHTML = `<div class="mt-top"><h2>Memory wall</h2><button class="btn sm" id="wlX">Close</button></div><p>Your clips float round you, then only you and your words are left. Everything stays on this computer.</p>
      <h3>You</h3><div id="wlMain"></div>${M.st.main ? '' : '<p style="margin-top:8px">You at your desk, from behind or from the front. Put the phone on something so it does not move. 10 seconds is enough, and wide (sideways) works best.</p>'}
      <h3>Your clips <small id="wlCount"></small></h3><div class="wl-clips" id="wlClips"></div><p style="margin-top:8px">Videos and photos, yours or ones you are allowed to use.</p>
      <h3>Words</h3>${line('word', 18, 'Big word, like 2026')}<div class="mt-r">${line('line', 30, 'Under it, at the end')}<select data-k="size" aria-label="Size of the words" style="flex:none;width:110px">${opts([['s', 'Small'], ['m', 'Medium'], ['l', 'Large']], b.size)}</select></div>
      <h3>Shape and length</h3><div class="mt-r"><select data-k="shape" aria-label="Shape">${opts([['4:5', '4:5 post'], ['16:9', '16:9 wide'], ['9:16', '9:16 reel']], b.shape)}</select><select data-k="seconds" aria-label="Length">${opts([[10, '10 seconds'], [15, '15 seconds'], [20, '20 seconds']], b.seconds)}</select></div>
      <h3>Sound</h3><select data-k="music" aria-label="Sound">${opts([['none', 'No music'], ['own', 'My own song']], b.music)}</select><div id="wlSong" style="margin-top:9px"></div>`;
    drawMain(); drawClips(); drawSong(); frame();
  }
  const frame = () => { $('wlPh').style.aspectRatio = RATIO[M.b.shape]; $('wlPh').classList.toggle('w', M.b.shape === '16:9'); };
  const ready = () => M.st.main && M.st.clips.length;
  /* the preview: made again a moment after you stop changing things, at the place where you were */
  let wait = 0;
  const soon = (ms = 700) => { clearTimeout(wait); save(); wait = setTimeout(show, ms); };
  function empty() { M.busy++; $('wlPh').querySelectorAll('iframe').forEach(x => x.remove()); M.now = M.next = null; $('wlHint').textContent = M.st.main ? 'Now add some clips and photos for the cards.' : 'Add the clip of you, then your clips and photos. The preview shows up here.'; }
  async function show() {
    if (!ready()) return empty();
    if (M.adding) return;                                            // (it is made once, after the last file)
    const mine = ++M.busy; if (!$('wlSay').classList.contains('bad') && !M.job) note(making); $('wlHint').textContent = making;
    try {
      const r = await api('/api/wall/page', { id: M.id, blanks: M.b }); if (mine !== M.busy) return; got(r); M.D = r.seconds; if (M.oops || $('wlSay').textContent === making) note(''); M.oops = false;
      const f = document.createElement('iframe'); f.title = 'Preview'; f.src = `${r.page}?play=${Math.min(M.t ?? 0, r.seconds - .1).toFixed(2)}&v=${Date.now()}`; f.allow = 'autoplay'; if (M.next) M.next.remove(); M.next = f; $('wlPh').append(f);
    } catch (e) { if (mine === M.busy) { M.oops = true; note(e.message, true); } }
  }
  addEventListener('message', e => {
    if (e.origin !== location.origin || !e.data || !e.data.wall) return;
    if (M.next && e.source === M.next.contentWindow) { $('wlPh').querySelectorAll('iframe').forEach(x => x !== M.next && x.remove()); M.now = M.next; M.next = null; M.now.classList.add('on'); }
    if (!M.now || e.source !== M.now.contentWindow) return;
    M.t = e.data.t; M.on = e.data.on; $('wlPlay').textContent = M.on ? '❚❚ Pause' : '▶ Play'; $('wlSeek').value = 1000 * M.t / e.data.D; $('wlT').textContent = `${fmtT(M.t)} / ${fmtT(e.data.D)}`;
  });
  const film = () => M.now && M.now.isConnected && M.now.contentWindow.wall;
  $('wlPlay').onclick = () => film() && film().toggle(); $('wlSeek').oninput = e => film() && film().seek(e.target.value / 1000 * M.D);
  $('wlMix').onclick = () => { M.b.seed = Math.floor(Math.random() * 9000); soon(0); };
  async function send(kind, files) {
    if (kind === 'clip') files = files.slice(0, Math.max(40 - M.st.clips.length, 0));
    const bad = []; M.adding++;
    for (const [i, f] of files.entries()) {
      note(kind === 'main' ? 'Adding your clip and finding you in it… The first time can take a few minutes.' : kind === 'song' ? 'Adding your sound…' : `Adding ${i + 1} of ${files.length}…`);
      try {
        const r = await reach(`/api/wall/add?kind=${kind}&name=${encodeURIComponent(f.name)}${M.id ? '&id=' + M.id : ''}`, { method: 'POST', body: f }), j = await r.json(); if (!r.ok) throw new Error(j.error);
        got(j); if (kind === 'main') { M.b.box = M.b.spot = null; form(); } else if (kind === 'clip') drawClips(); else drawSong();
      } catch (e) { bad.push(e.message); }
    }
    M.adding--; note(bad.length > 1 ? `${bad[0]} (${bad.length - 1} more did not work either.)` : bad[0] || '', !!bad.length); soon(0);
  }
  $('wlFile').onchange = e => { const l = [...e.target.files]; e.target.value = ''; send(M.kind, M.kind === 'clip' ? l : l.slice(0, 1)); };
  el.addEventListener('click', async e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.add) { M.kind = b.dataset.add; const f = $('wlFile'); f.multiple = M.kind === 'clip'; f.accept = { main: 'video/*,.mov,.mkv', clip: 'video/*,image/*,.mov,.mkv,.heic,.heif', song: 'audio/*,video/mp4,video/quicktime,.mp3,.m4a,.wav' }[M.kind]; f.click(); }
    if (b.dataset.x) { try { got(await api('/api/wall/remove', { id: M.id, kind: 'clip', n: +b.dataset.x })); drawClips(); soon(); } catch (x) { note(x.message, true); } }
    if (b.id === 'wlAuto') { M.b.box = M.b.spot = null; drawMain(); soon(0); }
    if (b.id === 'wlX') close();
  });
  el.addEventListener('dragover', e => { e.preventDefault(); e.stopPropagation(); });
  el.addEventListener('drop', e => { e.preventDefault(); e.stopPropagation(); const l = [...e.dataTransfer.files], a = l.filter(f => /^audio\//.test(f.type)).slice(0, 1), p = l.filter(f => !/^audio\//.test(f.type));
    if (a.length) { M.b.music = 'own'; $('wlF').querySelector('[data-k=music]').value = 'own'; send('song', a); } if (p.length) e.target.closest('#wlMain') ? send('main', p.slice(0, 1)) : send('clip', p); });
  $('wlF').addEventListener('input', e => { const x = e.target, k = x.dataset.k; if (!k) return; M.b[k] = k === 'seconds' ? +x.value : x.value; if (k === 'music') drawSong(); if (k === 'shape') { frame(); if (M.now) M.now.classList.remove('on'); } if (k === 'word' || k === 'line') place(); soon(); });
  /* the box no card may cover, and the word: drag them */
  $('wlF').addEventListener('pointerdown', e => {
    const set = $('wlSet'); if (!set || !set.contains(e.target)) return; const word = e.target.id === 'wlWord', h = e.target.dataset.h, inBox = e.target.id === 'wlBox'; if (!word && !h && !inBox) return;
    e.preventDefault(); const r = set.getBoundingClientRect(), x0 = e.clientX, y0 = e.clientY, b0 = [...box()], s0 = [...spot()], cl = (v, a, b) => Math.max(a, Math.min(b, v)); set.setPointerCapture(e.pointerId); let moved = false;
    const go = m => {
      const x = (m.clientX - x0) / r.width, y = (m.clientY - y0) / r.height; if (!moved && Math.hypot(m.clientX - x0, m.clientY - y0) < 3) return; moved = true;
      if (word) M.b.spot = [cl(s0[0] + x, 0, 1), cl(s0[1] + y, 0, 1)];
      else if (h) { const b = [...b0]; if (h[0] === '0') b[0] = cl(b0[0] + x, 0, b0[2] - .08); else b[2] = cl(b0[2] + x, b0[0] + .08, 1); if (h[1] === '0') b[1] = cl(b0[1] + y, 0, b0[3] - .08); else b[3] = cl(b0[3] + y, b0[1] + .08, 1); M.b.box = b; if (!M.b.spot) M.b.spot = s0; }
      else { const dx = cl(x, -b0[0], 1 - b0[2]), dy = cl(y, -b0[1], 1 - b0[3]); M.b.box = [b0[0] + dx, b0[1] + dy, b0[2] + dx, b0[3] + dy]; if (!M.b.spot) M.b.spot = s0; }
      place();
    };
    const end = () => { set.removeEventListener('pointermove', go); set.removeEventListener('pointerup', end); set.removeEventListener('pointercancel', end); if (moved) { drawMain(); soon(300); } };
    set.addEventListener('pointermove', go); set.addEventListener('pointerup', end); set.addEventListener('pointercancel', end);
  });
  $('wlOut').onclick = async () => {
    if (!ready()) { note(M.st.main ? 'Add some clips and photos first.' : 'Add the clip of you first.', true); return; }
    if (M.adding) { note('Wait until all your clips are in.', true); return; }
    if (M.b.music === 'own' && !M.st.song) { note('Add your song first, or pick No music.', true); return; }
    clearTimeout(wait); $('wlOut').disabled = true; $('wlDl').style.display = 'none'; note('Starting…'); M.job = 'soon';
    try {
      const r = await api('/api/wall/render', { id: M.id, blanks: M.b }); got(r); M.job = r.job; $('wlStop').style.display = '';
      for (let lost = 0, j; ;) {
        await new Promise(k => setTimeout(k, 900));
        try { j = await api('/api/job/' + r.job); lost = 0; } catch (e) { if (++lost < 10) continue; throw new Error('Lost contact with reelfx. Is it still running?'); }
        if (j.status === 'error') throw new Error(j.error || 'It did not work. Try again.');
        if (j.status === 'done') { $('wlDl').href = j.result.video; $('wlDl').download = 'memory-wall' + (M.b.word.trim() ? '-' + M.b.word.trim().replace(/[^\p{L}\p{N}]+/gu, '-') : '') + '.mp4'; $('wlDl').style.display = ''; note('Your video is ready.'); break; }
        note(`${j.stage || 'Working'}… about a minute. You can keep editing.`);
      }
    } catch (e) { note(e.message, true); }
    M.job = null; $('wlOut').disabled = false; $('wlStop').style.display = 'none';
  };
  $('wlStop').onclick = () => M.job && api(`/api/job/${M.job}/cancel`, {}).catch(() => {});
  const close = () => { if (film() && M.on) film().toggle(); el.classList.remove('open'); };
  /* the editor under it must not hear Delete, undo and the rest */
  addEventListener('keydown', e => { if (!el.classList.contains('open')) return; e.stopImmediatePropagation(); if (e.key === 'Escape') close(); }, true);
  window.openWall = async () => {
    try {
      const r = await api('/api/wall?id=' + M.id); if (r.state) M.st = r.state; else { M.id = [...crypto.getRandomValues(new Uint8Array(6))].map(x => x.toString(16).padStart(2, '0')).join(''); M.st = none(); }
      let was = null; try { was = JSON.parse(localStorage.getItem('reelfx-wall-blanks')); } catch (e) {}
      M.b = Object.assign(start(), was || {}); if (!r.state) M.b.box = M.b.spot = null;
      el.classList.add('open'); form(); if (!M.job) note(''); if (ready()) show(); else empty();
    } catch (e) { setStage('⚠ ' + e.message, 0); }
  };
})();
