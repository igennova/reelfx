/* The Trending section: reels with a form of their own (meet.js, wall.js), next to AI and Manual so the templates stay tidy.
   A new one calls addTrend({ name, text, needs, art, open }): art is HTML for the top of its card. */
(() => {
  const css = document.createElement('style'); css.textContent = `
  .modeSeg { width:auto; } .modeSeg button { padding:0 13px; } #trends { flex:1; min-width:0; overflow:auto; display:none; padding:34px clamp(18px,5vw,64px) 60px; } body.trending #trends { display:block; } body.trending .app > :not(#trends), body.trending .tlwrap, body.trending #pvTopBtn, body.trending #exportBtn, body.trending .settingsBtn { display:none !important; }
  #trends h1 { font-size:30px; font-weight:650; letter-spacing:-.035em; } #trends > p { color:var(--muted); font-size:14px; margin:6px 0 26px; } .tr-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(250px,1fr)); gap:18px; max-width:1180px; }
  .tr-card { display:flex; flex-direction:column; justify-content:flex-start; text-align:left; padding:0; border-radius:24px; overflow:hidden; border:1px solid var(--line2); background:var(--glass); color:var(--text); font:inherit; cursor:pointer; transition:transform .18s, background .18s; } .tr-card:hover { background:var(--hover); transform:translateY(-3px); }
  .tr-art { width:100%; flex:none; display:flex; align-items:center; justify-content:center; height:230px; overflow:hidden; } .tr-art svg { display:block; } .tr-txt { display:block; padding:15px 17px 18px; } .tr-txt b { display:block; font-size:16.5px; letter-spacing:-.02em; } .tr-txt span { display:block; color:var(--muted); font-size:13px; line-height:1.45; margin-top:5px; } .tr-txt small { display:block; color:var(--faint); font-size:12px; margin-top:10px; }
  @media (min-width:761px) { .views [data-v="trending"] { display:none; } } @media (max-width:760px) { #modeSeg [data-m="trending"] { display:none; } #trends { padding:18px 6px 40px; } }`;
  document.head.append(css);
  const el = document.createElement('section'); el.id = 'trends'; el.setAttribute('aria-label', 'Trending');
  el.innerHTML = '<h1>Trending</h1><p>Reels you make from your own photos and clips. No talking and no AI needed.</p><div class="tr-grid"></div>'; document.querySelector('.app').append(el);
  $('modeSeg').insertAdjacentHTML('beforeend', '<button data-m="trending">Trending</button>'); $('views').insertAdjacentHTML('beforeend', '<button data-v="trending">Trending</button>');
  const tab = $('modeSeg').querySelector('[data-m=trending]'), small = $('views').querySelector('[data-v=trending]');
  const go = on => { document.body.classList.toggle('trending', on); if (on) document.querySelectorAll('video').forEach(v => v.pause());
    document.querySelectorAll('#modeSeg button').forEach(b => b.classList.toggle('on', on ? b === tab : b.dataset.m === S.mode)); small.classList.toggle('on', on); if (on) $('views').querySelectorAll('button').forEach(b => b !== small && b.classList.remove('on')); };
  tab.onclick = () => go(true);
  $('views').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; if (b === small) { e.stopImmediatePropagation(); go(true); } else { go(false); b.classList.add('on'); } }, true);
  $('modeSeg').addEventListener('click', e => { const b = e.target.closest('button'); if (b && b !== tab) { go(false); const v = document.body.dataset.view; $('views').querySelectorAll('button').forEach(x => x.classList.toggle('on', x.dataset.v === v)); } });
  addEventListener('drop', e => { if (!document.body.classList.contains('trending')) return; const l = [...e.dataTransfer.files]; go(false); if (l.length) takeFiles(l); });      // a video dropped here opens in the editor
  addEventListener('keydown', e => { if (document.body.classList.contains('trending') && !document.querySelector('[aria-modal].open')) e.stopImmediatePropagation(); }, true);      // the editor under it must not hear Delete or undo
  window.addTrend = t => { const b = document.createElement('button'); b.className = 'tr-card'; b.innerHTML = `<span class="tr-art">${t.art}</span><span class="tr-txt"><b>${t.name}</b><span>${t.text}</span><small>${t.needs}</small></span>`; b.onclick = t.open; el.querySelector('.tr-grid').append(b); };
})();
