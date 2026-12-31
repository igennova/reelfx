// Map the source clock to the edited file. This matches video_tools.elapsed.
function videoTime(clock, time, end = false) {
  const {start:a, end:b, length, speed, endSpeed, reverse} = clock;
  if (time < a || (end && time === a)) return time;
  if (time > b || (!end && time === b)) return time + length - (b - a);
  const t = reverse ? b - time : time - a;
  if (speed === endSpeed) return a + t / speed;
  const slope = (endSpeed - speed) / (b - a);
  return a + Math.log1p(t * slope / speed) / slope;
}

function retimeEdit(clock, duration) {
  const {start:a, end:b} = clock;
  const point = (t, end) => +Math.max(0, Math.min(duration, videoTime(clock, t, end))).toFixed(3);
  const ranges = (l, r) => {
    // An inserted hold extends a crossing cue. Keep starts and ends on
    // opposite sides when either coincides with the insertion point.
    if (a === b) return [[point(l), point(r, true)]];
    const edges = [l, ...new Set([a,b].filter(t => t > l && t < r)), r];
    return edges.slice(1).map((t,i) => [point(edges[i]),point(t,true)].sort((x,y) => x-y));
  };
  const moveCuts = spans => joinSpans(spans.flatMap(([l,r]) => ranges(l,r)));
  const segs = S.segs.flatMap(g => {
    // Added recordings and PiP clips keep their own playback rate.
    if (['audio','pip'].includes(g.type)) {
      const whole = g.t0 < .05 && g.t1 >= dur()-.05;
      const t0 = whole ? 0 : Math.min(...ranges(g.t0,g.t1).flat());
      const t1 = Math.min(duration, whole ? duration : t0 + g.t1 - g.t0, g.loop ? duration : t0 + g.length - g.offset);
      return t1 - t0 >= .05 ? [{...g,t0,t1,until:null}] : [];
    }
    if (g.type === 'hook') return [{...g,t1:Math.min(duration,g.t1)}];
    return joinSpans(ranges(g.t0,g.t1)).map(([t0,t1]) => ({...g,t0,t1}));
  });
  const mine = structuredClone(S.mine);
  for (const changes of Object.values(mine)) {
    for (const rows of Object.values(changes)) for (const row of rows) {
      if (row.at != null) row.at = point(row.at);
      if (row.t0 != null && row.t1 != null) [row.t0,row.t1] = [point(row.t0),point(row.t1,true)].sort((x,y) => x-y);
      else if (row.t0 != null) row.t0 = point(row.t0);
    }
  }
  const boundaries = [0, ...parts(true).slice(1).map(p => point(p.was[0])), a, a + clock.length, duration].sort((x,y) => x-y);
  const edges = [0];
  for (const t of boundaries) if (t - edges.at(-1) >= 0.1 && duration-t >= 0.1) edges.push(+t.toFixed(3));
  edges.push(duration);
  const clips = edges.slice(1).map((end,i) => ({start:edges[i],end}));
  // Trim bounds enclose the edited span. They do not swap when reversing a whole clip.
  const [lo,hi] = vidEnds();
  const ends = [lo <= a ? lo : point(lo), hi >= b ? Math.min(duration,hi+clock.length-(b-a)) : point(hi,true)];
  return {clips, segs, mine, drop:moveCuts(S.drop), keep:moveCuts(S.keep), ends};
}

window.videoTools = (() => {
  const dlg = $('videoDialog'), form = $('videoSettings'), f = form.elements;
  const source = $('editSource'), canvas = $('editCanvas');
  let scope, rotation, flipX, flipY;
  const clamp = t => Math.min(1,Math.max(0,t));
  S.snapping = true;
  function snapToggle() {
    S.snapping = !S.snapping;
    $('snapBtn').setAttribute('aria-pressed', S.snapping);
    setStage(S.snapping ? 'Snapping on. Hold Alt for free placement.' : 'Snapping off.',0);
  }
  function frameRate() { return inPreview() ? S.fps || 30 : S.project?.fps || 30; }
  function showFrame(t) {
    const fps = frameRate(), frame = inPreview() ? $('hfp').currentTime : t;
    const n = Math.floor((frame || 0) * fps + .00001);
    if ($('frameCount').textContent !== n+'f') $('frameCount').textContent = n+'f';
    $('frameCount').title = 'Frame ' + n + ' at ' + (+fps.toFixed(3)) + ' fps';
  }
  function step(dir) {
    if (!S.project || S.rebuilding) return;
    const fps = frameRate(), preview = inPreview(), v = preview ? $('hfp') : $('srcVid');
    const t = preview ? v.currentTime : headTime();
    const frame = Math.floor(t*fps + .00001) + dir;
    const last = Math.max(0, Math.ceil((preview ? toEdit(dur()) : dur())*fps - .001)-1);
    const next = Math.min(last, Math.max(0,frame)) / fps;
    v.pause();
    if (preview) { v.seek(next); $('srcVid').currentTime = toSource(next); }
    else { showVid('src'); v.currentTime = next; }
    showFrame(next);
  }
  function ripple() {
    if (!S.sel || working() || S.rebuilding) return;
    const [a,b] = S.sel;
    const keep = parts().flatMap(p => {
      const [x,y] = p.was;
      return [[x, Math.min(a,y)],[Math.max(b,x),y]].filter(([l,r]) => r-l >= .1).map(([l,r]) =>
        ({...p,a:p.a + l-x, b:p.b - (y-r), was:[l,r]}));
    });
    if (!keep.length || keep.reduce((n,p)=>n+p.b-p.a,0) < .5) return setStage('Keep at least half a second of video.',0);
    remake(keep,0);
  }
  function mergeClips() {
    if (S.rebuilding || S.vclip == null) return;
    const all = parts(true), visible = parts();
    if (visible.length < 2) return;
    const first = visible[Math.min(S.vclip,visible.length-2)];
    const index = all.findIndex(p=>p.id===first.id && p.was[0] <= first.was[0] && first.was[0] < p.was[1]);
    if (index < 0 || index+1 >= all.length) return;
    // The current file already contains both pictures and any crossfade. Remove only their boundary.
    const edges = [0,...all.slice(1).map((p,i)=>(all[i].was[1]+p.was[0])/2),dur()];
    edges.splice(index+1,1);
    const clips = edges.slice(1).map((end,i)=>({start:edges[i],end}));
    const pieces = clips.map(({start,end},i)=>({id:S.project.id,a:start,b:end,
      name:i === index ? 'Merged clip' : all[i+(i>index ? 1 : 0)].name}));
    snap();
    S.project = {...S.project, crossfade:0, clips, parts:pieces};
    S.vclip = null; drawTl(); setStage('Clips merged. Undo restores their boundary.',0);
  }

  // Frame preview of crop, rotation, mirroring and uniform scale, on the original canvas.
  function paint() {
    f.endSpeed.disabled = !f.ramp.checked;
    $('editRotate').textContent = 'Rotate ' + rotation + '°';
    $('editFlipX').setAttribute('aria-pressed',flipX);
    $('editFlipY').setAttribute('aria-pressed',flipY);
    $('editScale').textContent = f.scale.value+'%';
    $('editBlur').textContent = f.blur.value === '0' ? 'Off' : f.blur.value+'px';
    const s = +f.speed.value, e = f.ramp.checked ? +f.endSpeed.value : s;
    const d = scope.end - scope.start;
    const seconds = s === e ? d/s : d*Math.log(e/s)/(e-s);
    $('rateTime').textContent = isFinite(seconds) && seconds > 0 ? seconds.toFixed(2)+'s' : '';
    const [l,t,r,b] = ['left','top','right','bottom'].map(k => +f[k].value/100);
    const invalid = l+r > .900001 || t+b > .900001;
    $('videoError').textContent = invalid ? 'Keep at least 10% of each dimension.' : '';
    $('applyVideo').disabled = invalid;
    if (source.readyState < 2 || invalid) return;
    const w = source.videoWidth, h = source.videoHeight, cw = w*(1-l-r), ch = h*(1-t-b);
    canvas.width = Math.round(w * 600/Math.max(w,h)); canvas.height = Math.round(h * 600/Math.max(w,h));
    const ratio = Math.min(canvas.width/(rotation%180 ? ch : cw),canvas.height/(rotation%180 ? cw : ch))*f.scale.value/100;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#000'; ctx.fillRect(0,0,canvas.width,canvas.height);
    if (+f.blur.value) ctx.filter = 'blur('+(f.blur.value*600/Math.min(1920,Math.max(w,h)))+'px)';
    ctx.translate(canvas.width/2, canvas.height/2);
    ctx.scale(flipX ? -ratio : ratio, flipY ? -ratio : ratio);
    ctx.rotate(rotation*Math.PI/180);
    ctx.drawImage(source,l*w,t*h,cw,ch,-cw/2,-ch/2,cw,ch);
  }
  function reset() { rotation = 0; flipX = flipY = false; form.reset(); paint(); }
  function open() {
    if (!S.project || working() || S.rebuilding) return;
    const time = headTime(), list = parts();
    const index = S.vclip ?? list.findIndex(p => time >= p.was[0] && time < p.was[1]);
    const clip = list[index] || (time >= vidEnds()[1] ? list.at(-1) : list[0]);
    if (!clip) return setStage('Choose a longer clip first.',0);
    const selected = S.sel && S.sel[1]-S.sel[0] >= .1;
    const layer = S.segs[S.act]?.type === 'pip' ? S.segs[S.act] : null;
    const [lo,hi] = vidEnds();
    const [start,end] = layer ? [layer.offset,Math.min(layer.length, layer.offset + layer.t1 - layer.t0)] :
      selected ? [Math.max(lo,S.sel[0]),Math.min(hi,S.sel[1])] : clip.was;
    if (end-start < .099) return setStage('Select at least 0.1 seconds inside the trim handles.',0);
    const pos = layer ? time - layer.t0 + layer.offset : time;
    const fps = (layer || S.project).fps || 30;
    scope = {id:S.project.id,layer,start,end,time:Math.max(start, Math.min(pos,end-1/fps))};
    $('srcVid').pause(); $('outVid').pause(); if (inPreview()) $('hfp').pause();
    $('videoSpan').textContent = (layer ? 'Video layer' : selected ? 'Selection' : 'Clip '+(list.indexOf(clip)+1))+' · '+start.toFixed(2)+'s – '+end.toFixed(2)+'s';
    $('applyVideo').textContent = layer ? 'Apply to layer' : selected ? 'Apply to range' : 'Apply to clip';
    $('frameInfo').textContent = 'Frame at '+scope.time.toFixed(3)+'s · '+(layer || S.project).w+' × '+(layer || S.project).h;
    source.src = (layer || S.project).url;
    source.onloadedmetadata = () => { source.currentTime = scope.time; };
    source.onseeked = source.onloadeddata = paint;
    reset(); dlg.showModal();
  }
  dlg.onclose = () => { source.removeAttribute('src'); source.load(); };
  dlg.addEventListener('keydown', e => e.stopPropagation());
  form.oninput = paint;
  $('editRotate').onclick = () => { rotation = (rotation+90)%360; paint(); };
  $('editFlipX').onclick = () => { flipX = !flipX; paint(); };
  $('editFlipY').onclick = () => { flipY = !flipY; paint(); };
  $('resetVideo').onclick = reset;
  $('freezeBtn').onclick = () => {
    if (f.freeze.value && f.freeze.reportValidity()) apply({id:scope.id, start:scope.time, freeze:+f.freeze.value});
  };
  form.onsubmit = event => {
    event.preventDefault();
    const o = {id:scope.id,start:scope.start,end:scope.end,rotate:rotation,flipX,flipY,reverse:f.reverse.checked,stabilize:f.stabilize.checked};
    for (const k of ['left','top','right','bottom','speed','scale','blur']) o[k] = +f[k].value;
    if (f.ramp.checked) o.endSpeed = +f.endSpeed.value;
    apply(o);
  };
  async function apply(o) {
    if (S.rebuilding || working() || S.project.id !== o.id) return;
    dlg.close();
    S.rebuilding = true;
    try {
      setStage(o.freeze ? 'Inserting freeze frame…' : 'Processing video…',12);
      const layer = scope.layer;
      const {job} = await api('/api/video-edit',{...o,id:layer ? layer.video : o.id});
      await watch(job, meta => {
        if (S.project?.id !== o.id) return;
        const {clock, timed} = meta;
        delete meta.timed;
        if (layer) {
          if (!S.segs.includes(layer)) return;
          snap();
          const end = layer.t0 + clock.length + (o.freeze ? layer.t1-layer.t0 : 0);
          Object.assign(layer,{video:meta.id,url:meta.url,w:meta.w,h:meta.h,fps:meta.fps,length:meta.duration,
            t1:Math.min(end,dur(),layer.t0+meta.duration-layer.offset)});
          separate(layer); renderSegs(); drawTl(); place(layer);
          setStage(end > dur()+.03 ? 'Layer updated and trimmed to the end of the video.' : 'Video layer updated.',0);
          return;
        }
        const {clips, segs, mine, drop, keep, ends} = retimeEdit(clock,meta.duration);
        const {words,cards,fmtPick,history,analyzed,srt} = S;
        const name = $('projName').textContent;
        snap(true); const stack = S.undo;
        // Each piece now references the edited source. Further splits and moves retain the effect.
        meta.clips = clips;
        meta.parts = clips.map(({start,end}) => ({id:meta.id,name,a:start,b:end}));
        loadProject(meta,name,true);
        if (!S.tpl) selectTpl('custom');
        Object.assign(S,{segs,mine,drop,keep,words,cards,fmtPick,history,srt,analyzed:analyzed && timed.length>0,undo:stack,pics:meta.images||[]});
        setWords(timed,ends[0] === 0 && ends[1] >= meta.duration-.05);
        $('trBox').style.display = timed.length ? '' : 'none';
        srtHint();
        setEnds(...ends); historyButtons(); renderSegs(); renderChips(); renderPics(); drawTl();
        $('srcVid').currentTime = clock.start;
        S.focusT = clock.start;
        const note = o.freeze ? 'Freeze frame inserted.' : 'Clip updated. Use Undo to restore the previous version.';
        setStage(note,0);
      });
    } catch (error) { setStage('Could not edit the video. '+error.message,0); }
    finally { S.rebuilding = false; }
  }

  // Each uploaded video is a separate project asset. Only the interval, placement and stack order live in the timeline.
  const layers = new Map();
  const layerList = () => S.segs.filter(g => g.type === 'pip');
  function separate(g) {
    if (g.type !== 'pip') return;
    const all = layerList();
    if (all.some(p=>p !== g && p.track===g.track && g.t0 < p.t1-.001 && g.t1 > p.t0+.001))
      g.track = Math.max(...all.map(p=>p.track))+1;
  }
  $('layerPick').onchange = e => { addLayers([...e.target.files]); e.target.value = ''; };
  async function addLayers(files, span) {
    if (!files.length || !S.project || S.rebuilding) return;
    const pid = S.project.id, [lo, hi] = vidEnds();
    const [start,end] = span || S.sel || [Math.max(lo,headTime()),hi];
    if (end-start < .1) return setStage('Move the playhead earlier to fit another layer.',0);
    try {
      const added = [];
      for (const file of files) {
        setStage('Adding '+file.name+'…',20);
        const m = await uploadFile(file);
        if (S.project?.id !== pid) return;
        const track = Math.max(0,...layerList().map(g => g.track)) + added.length + 1;
        added.push({type:'pip',video:m.id,url:m.url,w:m.w,h:m.h,fps:m.fps,track,offset:0,length:m.duration,
          t0:start,t1:Math.min(end,start+m.duration),x:track%2 ? .94 : .06,y:.07,size:.38,label:file.name});
      }
      withFx('pip','Video layer',()=>{
        snap(); S.segs.push(...added); S.act = S.segs.length-1; S.sel = S.cp = S.rw = S.vclip = null;
        renderSegs(); drawTl(); place(S.segs[S.act]);
        setStage('Video layer added. Drag it in Live and use Size to resize it. Layers play muted.',0);
      });
    } catch (e) { setStage('Could not add the layer. '+e.message,0); }
  }
  function place(g) {
    $('srcVid').pause(); showVid('src');
    const t = $('srcVid').currentTime;
    if (t < g.t0 || t >= g.t1) $('srcVid').currentTime = Math.min(g.t0+.05,(g.t0+g.t1)/2);
    S.placingLayer = true;
  }
  function layerRows(y, pc) {
    let html = '', labels = '';
    const all = layerList(), order = [...new Set(all.map(g => g.track))].sort((x,y) => y-x);
    if (!order.length) {
      html = '<div class="lane layerTarget empty" style="top:'+y+'px;height:24px" title="Drop a video here to overlay it">+ Drop video for picture-in-picture</div>';
      labels = '<span style="top:'+(y+4)+'px">Layer</span>';
      y += 28;
    }
    for (const [k,track] of order.entries()) {
      html += '<div class="lane layerTarget" style="top:'+y+'px;height:34px"></div>';
      labels += '<span style="top:'+(y+8)+'px">Video '+(order.length-k+1)+'</span>';
      for (const g of all.filter(g=>g.track===track)) {
        const i = S.segs.indexOf(g);
        html += '<div class="seg-b pipClip '+size(blockW(g.t0,g.t1))+(S.act === i ? ' on' : '')+'" data-i="'+i+'" title="'+esc(g.label)+' · Muted video layer" style="left:'+pc(g.t0)+';width:max(calc('+pc(g.t1-g.t0)+' - 2px),8px);top:'+(y+3)+'px"><i class="hl"></i><span class="lb">'+esc(g.label)+'</span><i class="hr"></i></div>';
      }
      y += 38;
    }
    return {html,labels,y};
  }
  function layerPick(p, box) {
    const g = p.g;
    if (box.dataset.k !== p.key) {
      box.dataset.k = p.key; S.adjusting = null;
      box.innerHTML = '<b>Size</b><input class="pipSize" type="range" min="5" max="100" step="1" aria-label="Video layer size"><output></output><button class="btn sm" id="placePip">Place</button><button class="btn sm" id="raisePip" title="Bring layer to front">Front</button><button class="btn ghost sm" id="delPip">Delete</button>';
      const input = box.querySelector('input');
      input.oninput = () => {
        if (!input._busy) { snap(); input._busy = true; place(picked().g); }
        picked().g.size = +input.value/100; input.nextSibling.textContent = input.value+'%';
      };
      input.onchange = () => { input._busy = false; input.blur(); };
      $('placePip').onclick = () => { place(picked().g); setStage('Drag the outlined video to place it.',0); };
      $('delPip').onclick = () => delSeg(S.act);
      $('raisePip').onclick = () => {
        const track = picked().g.track, order = [...new Set(layerList().map(g=>g.track))].sort((a,b)=>a-b).filter(t=>t !== track);
        order.push(track); snap();
        for (const g of layerList()) g.track = order.indexOf(g.track)+1;
        drawTl(); place(picked().g);
      };
    }
    const input = box.querySelector('input');
    input.value = Math.round(g.size*100); input.nextSibling.textContent = input.value+'%';
    $('raisePip').disabled = !layerList().some(a=>a.track>g.track);
  }
  function bindLayer(el, g) {
    el.onclick = e => e.stopPropagation();
    el.onpointerdown = e => {
      if (e.button !== 0 || S.rebuilding) return;
      e.stopPropagation(); e.preventDefault(); el.setPointerCapture(e.pointerId);
      $('srcVid').pause(); S.act = S.segs.indexOf(g); S.cp = S.rw = S.vclip = S.sel = null; drawTl();
      S.layerDrag = {g,x:g.x,y:g.y,left:e.clientX,top:e.clientY};
    };
    el.onpointermove = e => {
      const d = S.layerDrag;
      if (d?.g !== g) return;
      const dx = e.clientX-d.left, dy = e.clientY-d.top;
      if (!d.moved) { if (Math.hypot(dx,dy) < 2) return; snap(); d.moved = true; }
      const x = clamp(d.x+dx/Math.max(1,$('frame').clientWidth-el.offsetWidth));
      const y = clamp(d.y+dy/Math.max(1,$('frame').clientHeight-el.offsetHeight));
      g.x = S.snapping && !e.altKey && Math.abs(x-.5)<.025 ? .5 : x;
      g.y = S.snapping && !e.altKey && Math.abs(y-.5)<.025 ? .5 : y;
    };
    el.onlostpointercapture = el.onpointerup = el.onpointercancel = () => { S.layerDrag = null; };
  }
  function drawLayers(v) {
    const live = S.project && $('frame').style.display !== 'none', t = v.currentTime;
    for (const [g,el] of layers) {
      if (!live || !S.segs.includes(g) || t < g.t0 || t >= g.t1 || el.getAttribute('src') !== g.url) {
        el.pause(); el.remove(); layers.delete(g);
      }
    }
    if (!live) return;
    const frame = $('frame');
    for (const g of layerList()) {
      if (t < g.t0 || t >= g.t1) continue;
      if (!layers.has(g)) {
        const el = document.createElement('video');
        el.className = 'pipMedia'; el.playsInline = el.muted = true; el.src = g.url;
        bindLayer(el,g); frame.appendChild(el); layers.set(g,el);
      }
      const el = layers.get(g), scale = Math.min(frame.clientWidth/g.w,frame.clientHeight/g.h)*g.size;
      const w = scale*g.w, h = scale*g.h;
      Object.assign(el.style,{width:w+'px',height:h+'px',left:(frame.clientWidth-w)*g.x+'px',top:(frame.clientHeight-h)*g.y+'px',zIndex:5+g.track});
      el.classList.toggle('selected',S.segs[S.act]===g && v.paused);
      const pos = Math.max(0,t-g.t0+g.offset);
      if (el.readyState >= 1 && !el.seeking && Math.abs(el.currentTime-pos) > (v.paused ? .015 : .09)) el.currentTime = pos;
      if (v.paused) { if (!el.paused) el.pause(); }
      else if (el.paused && !el.error) el.play().catch(()=>{});
    }
  }
  function splitLayer() {
    const g = S.segs[S.act], at = headTime();
    if (at-g.t0 < .1 || g.t1-at < .1) return setStage('Move the playhead inside the selected layer.',0);
    snap();
    S.segs.splice(S.act+1,0,{...g,t0:at,offset:g.offset+at-g.t0});
    g.t1 = at; S.act++; renderSegs(); drawTl();
  }
  return {open,step,showFrame,snapToggle,ripple,mergeClips,drawLayers,layerRows,layerPick,addLayers,place,splitLayer,separate};
})();
