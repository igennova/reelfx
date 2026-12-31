// The modal, Live and the exported composition all seek this same painter.
// Progress is absolute, so a backward scrub draws exactly the same picture.
const ReelMotion = (() => {
  const clamp = n => Math.max(0, Math.min(1, n));
  const ease = n => 1 - Math.pow(1 - clamp(n), 3);

  function mount(root, g, w, h) {
    const el = document.createElement('div');
    root.append(el);
    const unit = Math.min(w,h) / 100, size = g.size * unit;
    const letters = ['text','badge','counter'].includes(g.kind);
    const s = el.style;
    s.cssText = 'position:absolute;box-sizing:border-box;line-height:1.1;text-align:center;transform-origin:center;user-select:none;';
    s.color = g.color;
    if (letters) {
      s.width = 'max-content';
      s.maxWidth = '90%';
      s.overflowWrap = 'anywhere';
      s.whiteSpace = 'pre-wrap';
      s.fontFamily = 'Montserrat,Arial,sans-serif';
      s.fontWeight = g.kind === 'badge' ? '750' : '850';
      s.letterSpacing = '-0.035em';
      s.fontVariantNumeric = 'tabular-nums';
      s.fontSize = size + 'px';
      if (g.kind === 'badge') {
        s.backgroundColor = g.bg;
        s.padding = '.32em .72em';
        s.borderRadius = '1.1em';
      } else s.textShadow = '0 .04em .18em #0008';
      el.textContent = (g.kind === 'counter' ? String(g.value) : '') + g.text;
      if (el.offsetHeight > h * .75) s.fontSize = size * h * .75 / el.offsetHeight + 'px';
    } else {
      const circle = g.kind === 'circle' || g.kind === 'ring';
      s.width = Math.min(w, size) + 'px';
      s.height = Math.min(h, circle ? size : g.kind === 'arrow' ? .46 * size : g.height * unit) + 'px';
      if (g.kind === 'ring') s.border = Math.max(1, size*.06) + 'px solid currentColor';
      else s.backgroundColor = g.color;
      if (g.kind === 'arrow') s.clipPath = 'polygon(0 40%,70% 40%,70% 0,100% 50%,70% 100%,70% 60%,0 60%)';
      else s.borderRadius = circle ? '50%' : (g.kind === 'bar' ? 999 : unit * 2.4) + 'px';
    }
    if (g.glow) s.filter = 'drop-shadow(0 0 ' + (unit*1.2) + 'px currentColor)';
    // Limit the centre by the settled dimensions, including rotation.
    const a = g.angle * Math.PI / 180, cos = Math.abs(Math.cos(a)), sin = Math.abs(Math.sin(a));
    const dx = Math.min(50, (el.offsetWidth*cos + el.offsetHeight*sin) * 50/w);
    const dy = Math.min(50, (el.offsetHeight*cos + el.offsetWidth*sin) * 50/h);
    const digits = String(g.value).split('.')[1]?.length || 0;
    function paint(p) {
      el.hidden = p < 0 || p >= 1;
      if (el.hidden) return;
      const travel = p*p*(3-2*p);
      const x = g.x + ((g.endX ?? g.x)-g.x)*travel, y = g.y + ((g.endY ?? g.y)-g.y)*travel;
      s.left = Math.min(100-dx, Math.max(dx,x)) + '%';
      s.top = Math.min(100-dy, Math.max(dy,y)) + '%';
      const t = clamp(p/.24), start = g.enter === 'none' ? 1 : ease(t);
      const end = g.exit === 'none' ? 1 : ease((1-p)/.18);
      const pop = g.enter === 'pop' ? 1 + .65 * ((2.7*t-1)*Math.pow(1-t,2)) : 1;
      const scale = pop * (g.exit === 'shrink' ? .5+.5*end : 1);
      const moveX = g.enter === 'slide' ? -12*(1-start) : 0;
      const moveY = (g.enter === 'rise' ? 6*(1-start) : 0) - (g.exit === 'lift' ? 6*(1-end) : 0);
      s.opacity = start * end * g.opacity/100;
      s.transform = 'translate(-50%,-50%) translate('+moveX*unit+'px,'+moveY*unit+'px) rotate('+g.angle+'deg) scale('+scale+')';
      if (g.enter === 'wipe') s.clipPath = 'inset(0 '+(100-start*100)+'% 0 0)';
      if (g.kind === 'counter') el.textContent = (g.value * ease(p/.7)).toFixed(digits) + g.text;
    }
    return {el, paint};
  }

  function bind(tl, root, g, w, h, start, duration) {
    const {paint} = mount(root, g, w, h);
    // GSAP writes this property even when a renderer seeks with callbacks suppressed.
    // fromTo reads back the starting value after assigning it. A constant
    // getter would animate -1 to 1 and hide the first half of the clip.
    let progress = -1;
    const clock = {get at() {return progress;}, set at(value) {progress = value; paint(value);}};
    paint(-1);
    tl.fromTo(clock, {at:0}, {at:1, duration, ease:'none', immediateRender:false}, start);
  }
  return {mount, bind};
})();
