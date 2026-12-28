// The handles live outside HyperFrames. Their bounds come from the actual glyphs
// in its same-origin composition, including letterboxing and animated transforms.
const textTools = (() => {
  const player = $('hfp'), host = $('textBoxes'), tools = $('textTools');
  const clamp = (x, lo, hi) => Math.min(Math.max(x, lo), hi);
  let root, layers = [], active, drag, pending, frame, last, dirty = true;
  const invalidate = () => { dirty = true; };
  new ResizeObserver(invalidate).observe(host);
  new ResizeObserver(invalidate).observe(player);

  function clear() {
    active = drag = null;
    tools.hidden = $('alignX').hidden = $('alignY').hidden = true;
    for (const layer of layers) layer.box.remove();
    layers = []; root = null;
  }
  function load(node) {
    clear(); root = node;
    layers = ReelText.layers(root);
    for (const layer of layers) {
      const b = layer.box = document.createElement('button');
      b.type = 'button'; b.className = 'textBox'; b.hidden = true;
      b.title = 'Drag to position text. Use arrow keys to nudge.';
      b.setAttribute('aria-label', 'Position ' + layer.el.textContent.trim().slice(0, 70));
      b.onpointerdown = e => start(layer, e);
      b.onpointermove = e => pointer(layer, e);
      b.onpointerup = e => end(layer, e);
      b.onpointercancel = () => cancel();
      b.onkeydown = e => key(layer, e);
      b.onfocus = () => { if (!drag) select(layer); };
      host.insertBefore(b, tools);
    }
    node.ownerDocument.fonts.ready.then(invalidate);
    dirty = true;
  }
  function positions() {
    return myRows('positions').map(p => ({...p, at:toEdit(p.at)}));
  }
  function pos(layer, list) {
    return layer.target === 'title' ? S.segs[layer.index]?.shift : ReelText.match(layer, list);
  }
  function select(layer) {
    if (active) active.box.classList.remove('selected');
    active = layer; tools.hidden = true;
    if (active) {
      player.pause();
      active.box.classList.add('selected');
    }
    invalidate();
  }
  function commit(layer, shift, all = false) {
    if (layer.target === 'title' && S.segs[layer.index]?.type !== 'title') return;
    snap();
    if (layer.target === 'title') {
      const g = S.segs[layer.index];
      if (shift) g.shift = shift; else delete g.shift;
    } else {
      const target = all ? 'captions' : layer.target, at = toSource(layer.a);
      const entries = myRows('positions').filter(p => {
        if (all && p.target === 'caption') return false;
        return p.target !== target || (!['hook','captions'].includes(target) && Math.abs(p.at - at) >= 0.055);
      });
      if (shift) entries.push({target, at, ...shift});
      S.mine[S.tpl.id] = {...S.mine[S.tpl.id], positions:entries};
    }
    setStage(shift ? (all ? 'Position applied to all captions.' : 'Text moved. Export will use this position.') : 'Text position reset.', 0);
    invalidate();
  }
  function measure(layer) {
    const range = root.ownerDocument.createRange();
    range.selectNodeContents(layer.el);
    const rect = range.getBoundingClientRect();
    if (!rect.width || !rect.height) return null;
    const r = root.getBoundingClientRect();
    return {x:(rect.left - r.left) / r.width, y:(rect.top - r.top) / r.height,
            w:rect.width / r.width, h:rect.height / r.height};
  }
  function paint(layer, r) {
    const b = layer.box;
    b.hidden = false;
    const x = frame.x + r.x * frame.w, y = frame.y + r.y * frame.h;
    const w = r.w * frame.w, h = r.h * frame.h;
    Object.assign(b.style, {left:(x-3)+'px', top:(y-3)+'px', width:(w+6)+'px', height:(h+6)+'px'});
    if (active !== layer || drag) return;
    $('positionAll').hidden = layer.target !== 'caption';
    tools.hidden = false;
    tools.style.left = clamp(x + (w - tools.offsetWidth)/2, 0, host.clientWidth - tools.offsetWidth) + 'px';
    const above = y - tools.offsetHeight - 9;
    tools.style.top = clamp(above >= 0 ? above : y + h + 9, 0, host.clientHeight - tools.offsetHeight) + 'px';
  }
  function start(layer, e) {
    if (e.button !== 0 || drag) return;
    e.preventDefault(); select(layer);
    const rect = measure(layer); if (!rect) return;
    const p = ReelText.limit(layer,pos(layer, positions()));
    drag = {layer, rect, x:e.clientX, y:e.clientY, id:e.pointerId, dx:p?.x || 0, dy:p?.y || 0};
    layer.box.setPointerCapture(e.pointerId);
    layer.box.focus({preventScroll:true});
  }
  function translate(d, mx, my, snapCenter) {
    const {x,y,w,h} = d.rect;
    const center = (delta, a, size, pixels, guide) => {
      const mid = (1-size)/2 - a;
      const hit = snapCenter && Math.abs(mid - delta) * pixels < 4;
      guide.hidden = !hit;
      return size >= 1 ? mid : clamp(hit ? mid : delta, -a, 1-size-a);
    };
    mx = center(mx, x, w, frame.w, $('alignX'));
    my = center(my, y, h, frame.h, $('alignY'));
    d.next = ReelText.limit(d.layer,{x:+(d.dx+mx).toFixed(5), y:+(d.dy+my).toFixed(5)});
    ReelText.move(root, d.layer, d.next);
    paint(d.layer, {...d.rect, x:x+d.next.x-d.dx, y:y+d.next.y-d.dy});
  }
  function pointer(layer, e) {
    if (!drag || drag.layer !== layer || e.pointerId !== drag.id) return;
    const x = e.clientX - drag.x, y = e.clientY - drag.y;
    if (!drag.next && Math.hypot(x,y) < 2) return;
    translate(drag, x / frame.w, y / frame.h, !e.altKey);
  }
  function cancel() {
    drag = null; $('alignX').hidden = $('alignY').hidden = true; invalidate();
  }
  function end(layer, e) {
    if (!drag || drag.layer !== layer || e.pointerId !== drag.id) return;
    if (drag.next) commit(layer, drag.next);
    cancel();
  }
  function key(layer, e) {
    if (e.key === 'Escape') { cancel(); select(null); layer.box.blur(); return; }
    const dir = {ArrowLeft:[-1,0], ArrowRight:[1,0], ArrowUp:[0,-1], ArrowDown:[0,1]}[e.key];
    if (!dir || drag) return;
    e.preventDefault(); select(layer);
    const p = ReelText.limit(layer,pos(layer, positions())), step = e.shiftKey ? 10 : 1;
    const d = {layer, rect:measure(layer), dx:p?.x || 0, dy:p?.y || 0};
    translate(d, dir[0]*step/root.dataset.width, dir[1]*step/root.dataset.height, false);
    commit(layer, d.next);
  }
  $('positionDone').onclick = () => select(null);
  $('positionReset').onclick = () => {
    if (active) commit(active, null, pos(active, positions())?.target === 'captions');
  };
  $('positionAll').onclick = () => {
    if (!active) return;
    const p = pos(active, positions());
    commit(active, {x:p?.x || 0, y:p?.y || 0}, true);
  };
  document.addEventListener('pointerdown', e => {
    if (active && !host.contains(e.target) && !drag) select(null);
  }, true);

  function focus(p) {
    if (!p) return;
    if (!S.tpl) selectTpl('custom');
    const [a,b] = p.r ? [p.r.a,p.r.b] : [p.g.t0,p.g.t1];
    pending = {pid:S.project.id, key:p.key, t:Math.min(a + 0.45, (a+b)/2), index:p.g?.type === 'title' ? p.i : null,
               kind:p.r?.can === 'hook' ? 'hook' : p.k === 'words' ? 'word' : 'caption', until:Date.now()+90000};
    setStage('Drag the text on the preview, or use the arrow keys to nudge it.', 0);
    previewVideo();
  }
  function update() {
    requestAnimationFrame(update);
    if (pending && (S.project?.id !== pending.pid || pending.key !== picked()?.key || Date.now() > pending.until)) pending = null;
    const page = player.iframeElement;
    const node = S.project && S.tpl && inPreview() && S.liveReady && S.tpl.id === S.liveTpl && !S.cover && page?.contentDocument?.getElementById('root');
    if (!node) { if (root) clear(); return; }
    if (node !== root) load(node);
    if (drag) return;
    if (pending && player.ready && !S.liveJob && S.liveSig === liveSig()) {
      if (!pending.seek) {
        const hook = layers.find(l => l.target === 'hook' && l.a <= toEdit(pending.t) && l.b > toEdit(pending.t));
        if (hook && pending.index === null) pending.t = toSource((hook.a + hook.b) / 2);
        pending.seek = performance.now();
        player.pause(); player.seek(toEdit(pending.t));
      }
      if (performance.now() - pending.seek < 400) return;
      player.pause(); player.seek(toEdit(pending.t));
      const t = toEdit(pending.t), visible = layers.filter(l => t >= l.a && t < l.b);
      const layer = pending.index !== null ? visible.find(l => l.index === pending.index)
        : visible.find(l => l.target === pending.kind) || visible.find(l => l.target !== 'title');
      pending = null;
      if (layer) { select(layer); layer.box.hidden = false; layer.box.focus({preventScroll:true}); }
      else setStage('No editable text at this moment. Pause Preview on a visible text line and drag it.', 0);
      invalidate();
    }
    const t = player.currentTime || 0;
    if (active && !player.paused) select(null);
    if (!dirty && last === t) return;
    last = t; dirty = false;
    const f = page.getBoundingClientRect(), h = host.getBoundingClientRect();
    frame = {x:f.left-h.left, y:f.top-h.top, w:f.width, h:f.height};
    if (!frame.w || !frame.h) { invalidate(); return; }
    Object.assign($('alignX').style, {left:(frame.x+frame.w/2)+'px', top:frame.y+'px', width:'1px', height:frame.h+'px'});
    Object.assign($('alignY').style, {top:(frame.y+frame.h/2)+'px', left:frame.x+'px', height:'1px', width:frame.w+'px'});
    const list = positions();
    for (const l of layers) {
      if (t < l.a || t >= l.b) { if (!l.box.hidden) l.box.hidden = true; if (active === l) select(null); continue; }
      ReelText.move(root, l, pos(l, list));
      const rect = measure(l);
      if (rect) paint(l, rect); else l.box.hidden = true;
    }
  }
  requestAnimationFrame(update);
  return {focus, invalidate, placing:() => !!(pending || active || drag)};
})();
