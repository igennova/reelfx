// Keep the draft isolated until Apply. The timeline owns each layer afterwards.
window.motionTools = (() => {
  const dialog = $('motionDialog'), footage = $('motionFootage'), canvas = $('motionCanvas');
  const monitor = $('motionMonitor'), frame = $('motionFrame'), seek = $('motionSeek');
  const prompt = $('motionPrompt'), panel = $('motionProps'), list = $('motionLayers');
  const kinds = ['text','badge','counter','bar','panel','circle','ring','arrow'];
  const round = n => +n.toFixed(3);
  const clamp = (n,a,b) => Math.min(b, Math.max(a,n));
  const title = s => s[0].toUpperCase()+s.slice(1);
  const name = g => (g.kind === 'counter' ? g.value + g.text : g.text) || title(g.kind);
  const dimensions = () => S.format === '16:9' ? [1920,1080] : S.format === '4:5' ? [1080,1350] : [1080,1920];
  const base = {text:'', color:'#ffffff', bg:'#18362f', x:50, y:25, size:7, height:1,
                opacity:100, angle:0, value:100, glow:false, enter:'rise', exit:'fade'};
  let draft, selected, start, duration, group, project, painters, drag, raf, pending, previous;
  let liveViews = [], liveKey, liveRoot, liveWidth, liveTime;
  const message = (text='', error=false) => {
    $('motionMessage').textContent = text;
    $('motionMessage').classList.toggle('error', error);
  };
  function sync() {
    const layers = S.segs.filter(g => g.type === 'motion');
    const key = layers.length ? JSON.stringify([S.format, layers]) : '';
    if (key === liveKey) return;
    liveKey = key;
    liveWidth = liveTime = null;
    liveViews = [];
    $('motionLive').replaceChildren();
    if (!layers.length) return;
    const [w,h] = dimensions();
    liveRoot = document.createElement('div');
    liveRoot.style.width = w+'px'; liveRoot.style.height = h+'px';
    $('motionLive').append(liveRoot);
    liveViews = layers.map(g => ({g,...ReelMotion.mount(liveRoot,g,w,h)}));
    live();
  }
  function live() {
    if (!liveViews.length || !S.project) return;
    const width = $('motionLive').offsetWidth;
    const t = $('srcVid').currentTime;
    if (!width || (liveTime === t && liveWidth === width)) return;
    if (width !== liveWidth) liveRoot.style.transform = 'scale('+(width/dimensions()[0])+')';
    liveTime = t; liveWidth = width;
    for (const v of liveViews) v.paint((t-v.g.t0)/(v.g.t1-v.g.t0));
  }

  function resize() {
    if (!dialog.open) return;
    const [w,h] = dimensions(), ratio = Math.min(monitor.clientWidth/w,monitor.clientHeight/h);
    frame.style.width = w*ratio+'px'; frame.style.height = h*ratio+'px';
    canvas.style.width = w+'px'; canvas.style.height = h+'px';
    canvas.style.setProperty('--ratio',ratio);
    canvas.style.transform = 'scale('+ratio+')';
  }
  new ResizeObserver(resize).observe(monitor);
  function paint(t) {
    seek.value = t;
    $('motionTime').textContent = t.toFixed(2)+' / '+duration.toFixed(2)+'s';
    painters.forEach(({paint},i) => paint((t-draft[i].t0)/(draft[i].t1-draft[i].t0)));
  }
  function jump(t) {
    t = clamp(t,0,duration);
    footage.currentTime = start+t;
    paint(t);
  }
  function pause() {
    cancelAnimationFrame(raf); footage.pause();
    $('motionPlay').textContent = '▶'; $('motionPlay').setAttribute('aria-label','Play animation');
  }
  function tick() {
    const t = footage.currentTime-start;
    if (t >= duration || footage.ended) { pause(); jump(duration); return; }
    paint(Math.max(0,t));
    if (!footage.paused) raf = requestAnimationFrame(tick);
  }
  $('motionPlay').onclick = async () => {
    if (!footage.paused) return pause();
    if (+seek.value >= duration-.03) jump(0);
    try {
      await footage.play();
      $('motionPlay').textContent = 'Ⅱ'; $('motionPlay').setAttribute('aria-label','Pause animation');
      tick();
    } catch (e) { if (dialog.open) message('Could not play this source. Use the slider to preview.',true); }
  };
  seek.oninput = () => { pause(); jump(+seek.value); };
  function mount() {
    canvas.replaceChildren();
    const [w,h] = dimensions();
    painters = draft.map((g,i) => {
      const view = ReelMotion.mount(canvas,g,w,h);
      view.el.dataset.index = i;
      view.el.classList.toggle('selected', i === selected);
      return view;
    });
    paint(+seek.value);
  }
  function select(i, focus=true) {
    pause(); selected = i;
    rows(); props(); mount();
    if (focus && draft[i]) jump((draft[i].t0+draft[i].t1)/2);
    list.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest'});
  }
  function rows() {
    $('motionCount').textContent = draft.length ? 'Layers · '+draft.length : 'Layers';
    $('motionEmpty').hidden = !!draft.length;
    $('motionApply').disabled = !draft.length || pending;
    $('motionAdd').disabled = draft.length >= 12 || pending;
    $('motionApply').textContent = group ? 'Save changes' : 'Add to timeline';
    $('motionGenerate').textContent = pending ? 'Generating…' : !S.ai?.provider ? 'Connect AI' : draft.length ? 'Revise layers' : 'Generate layers';
    $('motionGenerate').disabled = !!pending;
    list.innerHTML = draft.map((g,i) => '<button data-index="'+i+'" aria-pressed="'+(i===selected)+'"><i></i><span>'+
      esc(name(g))+'</span><small>'+g.t0.toFixed(2)+'–'+g.t1.toFixed(2)+'s</small></button>').reverse().join('');
    for (const row of list.children) row.firstChild.style.backgroundColor = draft[row.dataset.index].color;
  }
  list.onclick = e => {
    const item = e.target.closest('[data-index]');
    if (item) select(+item.dataset.index);
  };
  function props() {
    const g = draft[selected];
    if (!g) { panel.replaceChildren(); return; }
    const label = (text,html,cls='') => '<label class="'+cls+'">'+text+html+'</label>';
    const input = (key,attrs) => '<input data-key="'+key+'" value="'+esc(g[key])+'" '+attrs+'>';
    const number = (text,key,min,max,step=.1) => label(text,input(key,'type="number" min="'+min+'" max="'+max+'" step="'+step+'"'),key==='t0'?'newRow':'');
    const color = (text,key) => label(text,input(key,'type="color"'));
    const check = (text,key,on) => label(text,'<input data-key="'+key+'" type="checkbox" '+(on?'checked':'')+'>','check');
    const menu = (text,key,values) => label(text,'<select data-key="'+key+'">'+values.map(v=>'<option value="'+v+'" '+(v===g[key]?'selected':'')+'>'+title(v)+'</option>').join('')+'</select>');
    const letters = ['text','counter','badge'].includes(g.kind);
    panel.innerHTML = '<div class="motionRow"><b>'+title(g.kind)+'</b>'+
      '<button data-op="front" '+(selected===draft.length-1?'disabled':'')+'>To front</button>'+
      '<button data-op="copy" '+(draft.length>=12?'disabled':'')+'>Duplicate</button><button data-op="delete">Delete</button></div>'+
      '<div class="motionFields">'+
      (letters ? label(g.kind==='counter'?'Suffix':'Text', input('text','type="text" maxlength="100"'),'full') : '')+
      (g.kind==='counter' ? number('Count to','value',-1e9,1e9,1) : '')+
      color('Colour','color') + (g.kind==='badge' ? color('Background','bg') : '')+
      number(letters?'Font size (%)':'Size (%)','size',.5,letters?40:140)+
      (['bar','panel'].includes(g.kind) ? number('Height (%)','height',.1,120) : '')+
      number('Start (s)','t0',0,round(duration-.1),.01)+number('End (s)','t1',.1,duration,.01)+
      menu('Entrance','enter',['rise','slide','pop','wipe','fade','none'])+menu('Exit','exit',['fade','lift','shrink','none'])+
      number('X (%)','x',0,100)+number('Y (%)','y',0,100)+
      number('Rotation (°)','angle',-360,360,1)+number('Opacity (%)','opacity',0,100,1)+
      check('Glow','glow',g.glow)+check('Animate position','move',g.endX!=null)+
      (g.endX!=null ? number('End X (%)','endX',0,100)+number('End Y (%)','endY',0,100) : '')+'</div>';
  }
  panel.oninput = ({target:el}) => {
    const key = el.dataset.key, g = draft[selected];
    if (!key || !g) return;
    pause();
    if (key==='move') {
      if (el.checked) { g.endX = g.x; g.endY = clamp(g.y+(g.y>50?-12:12),0,100); }
      else { delete g.endX; delete g.endY; }
      props();
    } else if (el.type==='number') {
      if (el.value==='') return;
      g[key] = round(clamp(+el.value, +el.min, +el.max));
      if (key==='t0') g.t0 = Math.min(g.t0,round(g.t1-.1));
      if (key==='t1') g.t1 = Math.max(g.t1,round(g.t0+.1));
    } else g[key] = el.type==='checkbox' ? el.checked : el.value;
    rows(); mount();
    if (+seek.value <= g.t0 || +seek.value >= g.t1) jump((g.t0+g.t1)/2);
  };
  panel.onchange = e => {
    if (e.target.type==='number') e.target.value = draft[selected][e.target.dataset.key];
  };
  panel.onclick = e => {
    const op = e.target.dataset.op;
    if (!op) return;
    if (op==='delete') draft.splice(selected,1);
    if (op==='front') draft.push(draft.splice(selected,1)[0]);
    if (op==='copy') {
      const g = draft[selected], dy = g.y>80 ? -8 : 8;
      draft.push({...g,y:g.y+dy,...(g.endY==null?{}:{endY:clamp(g.endY+dy,0,100)})});
    }
    select(op==='delete' ? Math.min(selected,draft.length-1) : draft.length-1);
  };
  canvas.onpointerdown = e => {
    const layer = e.target.closest('[data-index]');
    if (!layer || pending) return;
    e.preventDefault(); pause(); canvas.setPointerCapture(e.pointerId);
    selected = +layer.dataset.index;
    drag = {x:e.clientX,y:e.clientY,rect:frame.getBoundingClientRect(),g:{...draft[selected]}};
    props(); rows();
    painters.forEach(({el},i)=>el.classList.toggle('selected',i===selected));
  };
  canvas.onpointermove = e => {
    if (!drag) return;
    const {g,rect} = drag;
    for (const k of ['x','y']) {
      const dest = k==='x' ? 'endX' : 'endY';
      const delta = k==='x' ? (e.clientX-drag.x)*100/rect.width : (e.clientY-drag.y)*100/rect.height;
      const shift = clamp(delta,-Math.min(g[k],g[dest]??g[k]),100-Math.max(g[k],g[dest]??g[k]));
      for (const field of [k,dest]) if (g[field]!=null) {
        draft[selected][field] = round(g[field]+shift);
        panel.querySelector('[data-key="'+field+'"]').value = draft[selected][field];
      }
    }
    paint(+seek.value);
  };
  canvas.onlostpointercapture = () => { drag = null; };

  function make(kind, options={}) {
    const shape = !['text','badge','counter'].includes(kind);
    return {...base,kind,t0:0,t1:duration,size:shape?32:7,height:kind==='panel'?15:1,
            text:kind==='text'?'Your title':kind==='badge'?'Your name':kind==='counter'?'%':'',
            color:shape?'#9cf1d4':'#ffffff',enter:shape?'pop':'rise',...options};
  }
  for (const kind of kinds) $('motionAdd').add(new Option(title(kind),kind));
  $('motionAdd').onchange = e => {
    if (e.target.value && draft.length<12) {
      draft.push(make(e.target.value,{y:Math.min(76,25+draft.length*8)}));
      e.target.value = ''; select(draft.length-1);
    }
  };
  $('motionEmpty').onclick = e => {
    const preset = e.target.closest('[data-preset]')?.dataset.preset;
    if (!preset) return;
    const delay = round(Math.min(duration-.1,duration*.09));
    draft = preset==='name' ?
      [make('badge',{text:'AMAR',size:5.2,x:30,y:63,bg:'#edceff',color:'#281b35',enter:'slide'}),
       make('text',{text:'Video creator',x:30,y:S.format==='9:16'?69:73,size:3.8,t0:delay})] :
      preset==='stat' ?
      [make('bar',{size:54,height:1.4,color:'#444441',y:33,enter:'wipe'}),
       make('bar',{size:45.9,height:1.4,color:'#ffdb81',x:50-4.05*Math.min(1,dimensions()[1]/dimensions()[0]),y:33,t0:delay,enter:'wipe'}),
       make('counter',{value:85,text:'%',color:'#ffdb81',size:10,y:24,enter:'pop'})] :
      [make('bar',{size:36,y:31,enter:'wipe',t0:delay}),make('text',{text:'Explore',size:8,y:24})];
    select(draft.length-1);
  };
  function validate() {
    for (const g of draft) {
      if (['text','badge'].includes(g.kind) && !g.text.trim()) {
        message('Enter text or delete the empty layer.',true); return false;
      }
    }
    return true;
  }
  function busy(value) {
    pending = value;
    prompt.disabled = value; $('motionSkill').disabled = value;
    dialog.querySelector('.motionPanel').inert = value;
    rows();
  }
  // Match only the selected range. The transcript stays on this computer.
  function align(layers) {
    const tokens = s => s.normalize('NFKC').toLowerCase().match(/[\p{L}\p{M}\p{N}]+/gu) || [];
    const words = (S.timed || []).filter(w=>w.t0>=start && w.t0<start+duration)
      .flatMap(w=>tokens(w.w).map(text=>({text,at:w.t0-start})));
    const missed = new Set();
    for (const g of layers) {
      if (!g.anchor) continue;
      const phrase = tokens(g.anchor);
      const match = phrase.length && words.find((w,i)=>phrase.every((s,j)=>words[i+j]?.text===s));
      if (match && duration-match.at-g.t0 >= .1) {
        g.t0 = round(match.at+g.t0);
        g.t1 = round(Math.min(duration,match.at+g.t1));
      } else missed.add(g.anchor);
      delete g.anchor;
    }
    return [...missed].join(', ');
  }
  async function connect() {
    pause();
    try { await openConnect(); }
    catch (e) { message(e.message,true); return; }
    if (!dialog.open) return;
    // The settings panel uses a normal overlay. Suspend this native dialog
    // until the connection flow finishes, preserving the current draft.
    const release = dialog.onclose;
    dialog.onclose = null;
    dialog.close();
    const observer = new MutationObserver(() => {
      if ($('settings').style.display !== 'none') return;
      observer.disconnect();
      dialog.onclose = release;
      if (S.project !== project) { release(); return; }
      dialog.showModal(); resize(); rows();
      message(S.ai?.provider ? 'AI connected. Your draft is ready.' : 'Try a preset without AI.');
    });
    observer.observe($('settings'), {attributes:true,attributeFilter:['style']});
  }
  const skill=$('motionSkill');
  function skillHelp(){
    const speech=skill.value==='speech';
    $('motionHelp').textContent=speech?'The selected transcript, prompt, layer details and format go to your AI.':'Only the prompt, layer details and format go to your AI.';
    prompt.placeholder={
      free:draft?.length?'Change the colour or animate the title…':'A mint bar grows under “Launch day” as a gold counter rises to 100%.',
      animate:'Slide the title in, draw a circle around it, then lift both away.',
      explain:'Show three steps with numbered badges and connecting arrows.',
      speech:'Optional instructions for callouts based on the selected speech…'
    }[skill.value];
  }
  skill.onchange=skillHelp;
  async function generate() {
    if (pending || !validate()) return;
    if (!S.ai?.provider) return connect();
    const speech=skill.value==='speech';
    const words=speech?S.timed.filter(w=>w.t0>=start&&w.t0<start+duration).slice(0,500).map(w=>({w:w.w,t0:round(w.t0-start)})):undefined;
    if(speech&&!words.length)return message('Analyze speech or import subtitles for this range first.',true);
    if (!speech&&!prompt.value.trim()&&!(draft.length&&skill.value==='animate')) { prompt.focus(); message('Describe what should appear and how it moves.',true); return; }
    const session = draft;
    pause(); busy(true); message('Designing editable layers…');
    try {
      const result = await api('/api/motion',{skill:skill.value,words,
        prompt:prompt.value.trim()||(speech?'Animate key spoken ideas.':'Animate these layers.'),duration,...formats.settings(),layers:draft});
      if (!dialog.open || session!==draft) return;
      previous = draft;
      draft = result.layers;
      const missed = align(draft);
      $('motionRevert').hidden = false;
      select(draft.length-1);
      prompt.value = '';
      prompt.placeholder = 'Make the title larger and slide it in from the left…';
      if (missed) message('Could not sync “'+missed+'” in this range. Check the layer times.',true);
      else message('Drag layers in the preview or select one to edit.');
    } catch (err) {
      if (dialog.open && session===draft) message(err.message,true);
    } finally {
      if (dialog.open && (draft===session || previous===session)) busy(false);
    }
  }
  $('motionGenerate').onclick = generate;
  $('motionRevert').onclick = () => {
    if (pending || !previous) return;
    draft = previous; previous = null; $('motionRevert').hidden = true;
    select(draft.length-1); message('Previous draft restored.');
  };
  function open(g=null) {
    if (!S.project || S.rebuilding || working()) return;
    if (S.own && S.mode==='ai') {
      setStage('Open the finished AI video as a new clip to add editable graphics over it.',0); return;
    }
    const [lo,hi] = vidEnds();
    if (hi-lo<.1) return setStage('Select at least 0.1 seconds for motion graphics.',0);
    project = S.project; group = g?.motionGroup;
    const existing = group ? S.segs.filter(s=>s.type==='motion' && s.motionGroup===group) : [];
    const range = S.sel && S.sel[1]-S.sel[0]>=.1 ? S.sel : null;
    start = round(existing.length ? Math.min(...existing.map(s=>s.t0)) : clamp(range?.[0]??headTime(),lo,hi-.1));
    const end = existing.length ? Math.max(...existing.map(s=>s.t1)) : Math.min(range?.[1]??start+4,hi);
    duration = round(Math.max(.1,end-start));
    draft = existing.map(({type,label,motionGroup,t0,t1,...rest})=>({...rest,t0:round(t0-start),t1:round(t1-start)}));
    selected = existing.indexOf(g);
    previous = drag = null; painters = [];
    $('motionRevert').hidden = true;
    $('motionRange').textContent = S.format+' · '+start.toFixed(2)+'–'+end.toFixed(2)+'s';
    prompt.value = '';
    prompt.placeholder = draft.length ? 'Change the colour or animate the title…' : 'A mint bar grows under “Launch day”, then a gold counter rises to 100%.';
    skill.value='free';skillHelp();
    $('srcVid').pause(); $('outVid').pause(); $('pvVid').pause();
    if ($('hfp').style.display==='block') $('hfp').pause();
    footage.src = $('srcVid').currentSrc || $('srcVid').src;
    footage.style.objectFit = ['fit','blur'].includes(S.framing)?'contain':'cover';
    footage.style.objectPosition = $('srcVid').style.objectPosition;
    seek.max = duration; seek.value = 0;
    message(S.ai?.provider ? '' : 'Connect an AI in Settings or try a preset.');
    dialog.showModal();
    resize(); busy(false); jump(0); select(selected);
    if (!g) prompt.focus({preventScroll:true});
  }
  function close() { pause(); dialog.close(); }
  $('motionClose').onclick = $('motionCancel').onclick = close;
  dialog.onclose = () => {
    pause(); footage.removeAttribute('src'); footage.load(); canvas.replaceChildren();
    painters = []; draft = null; previous = null; drag = null;
  };
  dialog.onkeydown = e => {
    e.stopPropagation();
    if ((e.metaKey||e.ctrlKey) && e.key==='Enter' && e.target===prompt) { e.preventDefault(); generate(); }
  };
  $('motionApply').onclick = () => {
    if (pending || !draft.length || !validate()) return;
    if (project!==S.project || S.own && S.mode==='ai') return message('The active video changed. Open the graphic again.',true);
    withFx('motion','Motion graphics',()=>{
      const motionGroup = group || crypto.randomUUID();
      const layers = draft.map(g=>({...g,type:'motion',label:name(g),motionGroup,t0:round(start+g.t0),t1:round(start+g.t1)}));
      const matches = s=>s.type==='motion' && s.motionGroup===motionGroup;
      const first = group ? S.segs.findIndex(matches) : S.segs.length;
      if (first<0) return message('The original layers have changed. Open the graphic again.',true);
      snap();
      S.segs = S.segs.filter(s=>!matches(s));
      S.segs.splice(first,0,...layers);
      S.act = first+selected; S.rw = S.cp = S.sel = null;
      const active = layers[selected];
      S.focusT = (active.t0+active.t1)/2;
      close(); goTo(S.focusT); renderSegs(); drawTl();
      setStage('Graphic saved. Drag a block to retime it or double-click to edit.',0);
    });
  };
  return {open,sync,live};
})();
