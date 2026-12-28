// Shared by the editor and the rendered composition. A position is a fraction of
// the canvas, separate from the transform that animates the text itself.
const ReelText = (() => {
  function layers(root) {
    const out = [];
    for (const el of root.querySelectorAll('div.clip[data-start]')) {
      if (!el.textContent.trim()) continue;
      let target;
      if (el.hasAttribute('data-title-index') || el.classList.contains('ttl')) target = 'title';
      else if (el.id === 'hook') target = 'hook';
      else if (el.matches('.cap,.blk,.strip,.pill,.sub') || /\btx\d+\b/.test(el.className)) target = 'caption';
      else if (el.matches('.giant,.bigword,.gword,.gw,.ransom,.hand,.red,.hero,.chip,.tx,.tape')) target = 'word';
      else continue;
      const a = +el.dataset.start;
      out.push({el, target, a, b:a + +el.dataset.duration, index:+el.dataset.titleIndex});
    }
    return out;
  }
  function match(layer, shifts) {
    return shifts.find(p => p.target === layer.target && (p.target === 'hook' || Math.abs(p.at - layer.a) < 0.055))
      || (layer.target === 'caption' && shifts.find(p => p.target === 'captions'));
  }
  const pending = new WeakMap();
  // Snapshot text before GSAP moves it. Measure with the actual fonts, away
  // from animated transforms, so a wider fallback font cannot shift a title.
  async function prepare(root) {
    const doc = root.ownerDocument, W = +root.dataset.width, H = +root.dataset.height;
    const items = layers(root).filter(l => !l.el.matches('.giant,.bigword,.gword,.gw'));
    if (!W || !H || !items.length) return;
    const stage = doc.createElement('div');
    stage.style.cssText = 'position:absolute;left:0;top:0;visibility:hidden;pointer-events:none;width:'+W+'px;height:'+H+'px';
    for (const layer of items) {
      // GSAP folds individual transforms into its animation on first use.
      // Keep the requested edit separate until the resting bounds are known.
      const [x,y] = (layer.el.style.translate || '').split(' ').map(parseFloat);
      pending.set(layer.el, {x:(x||0)/W, y:(y||0)/H});
      layer.el.style.translate = '';
      const copy = layer.el.cloneNode(true);
      layer.copy = stage.appendChild(copy);
    }
    // Flush the initial layout to start font loading. Keep the copies detached
    // while the animation and player find their original targets.
    root.getBoundingClientRect();
    await doc.fonts.ready;
    if (!root.isConnected) return;
    doc.body.appendChild(stage);
    const vertical = H/W > 1.5;
    try {
      const box = stage.getBoundingClientRect(), range = doc.createRange();
      for (const {el,copy} of items) {
        range.selectNodeContents(copy);
        let r = range.getBoundingClientRect();
        if (!r.width || !r.height) continue;
        const title = copy.classList.contains('ttl');
        if (title && r.width > .88 * box.width && copy.style.fontSize) {
          copy.style.fontSize = Math.floor(parseFloat(copy.style.fontSize) * .88 * box.width / r.width) + 'px';
          el.style.fontSize = copy.style.fontSize;
          r = range.getBoundingClientRect();
        }
        const x = (r.left-box.left)/box.width, w = r.width/box.width;
        const top = title ? copy.offsetTop/H : (r.top-box.top)/box.height;
        const height = title ? copy.offsetHeight/H : r.height/box.height;
        el.dataset.limit = JSON.stringify([.05-x,.95-x-w,(vertical ? .123 : .067)-top,
          (vertical ? .78 : .89)-top-height,top+height]);
      }
    } finally { stage.remove(); }
    for (const layer of items) {
      const shift = pending.get(layer.el);
      pending.delete(layer.el);
      move(root,layer,shift);
    }
  }
  function limit(layer, pos) {
    const {x,y} = pos || {x:0,y:0};
    const bounds = layer.el.dataset?.limit;
    if (!bounds) return {x,y};
    const [l,r,t,b,base] = JSON.parse(bounds);
    const inside = (v,min,max) => min>max ? (min+max)/2 : Math.min(max,Math.max(min,v));
    const dy = inside(y,t,b);
    const avoidButtons = layer.el.ownerDocument.documentElement.dataset.resolution === 'portrait' && base+dy > .45;
    return {x:inside(x,l,avoidButtons ? r-.07 : r),y:dy};
  }
  function move(root, layer, pos) {
    if (pending.has(layer.el)) { pending.set(layer.el,pos); return; }
    const {x,y} = limit(layer,pos);
    layer.el.style.translate = x || y ? (x * root.dataset.width) + 'px ' + (y * root.dataset.height) + 'px' : '';
  }
  function apply(root, shifts) {
    for (const layer of layers(root)) {
      const pos = match(layer, shifts);
      if (pos) move(root, layer, pos);
    }
  }
  return {layers, match, move, apply, prepare, limit};
})();
