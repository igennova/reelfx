// One canvas choice for the source viewer, the template, AI prompts and encoded output.
window.formats = (() => {
  const sizes = {'16:9':[1920,1080], '9:16':[1080,1920], '4:5':[1080,1350]};
  const resolution = shape => sizes[shape].join(' × ');
  const dialog = $('formatDialog'), video = $('srcVid'), background = $('blurBack');
  const verticalZones = $('sz').innerHTML;
  const horizontalZones = '<i style="inset:0 0 auto;height:6%"><span>Title area</span></i>' +
    '<i style="inset:auto 0 0;height:10%"><span>Playback controls</span></i>' +
    '<i style="inset:6% auto 10% 0;width:5%"></i><i style="inset:6% 0 10% auto;width:5%"></i>';
  let draft, next, lastPaint = -1, lastShape;
  function cards(id) {
    const logos = '<svg class="netIcons" aria-hidden="true" viewBox="0 0 53 22"><rect x="0" y="2" width="26" height="18" rx="5.4" fill="#ff1531"/><path d="M10 6.6 18 11l-8 4.4Z" fill="white"/>' +
      '<defs><linearGradient id="ig'+id+'" x1="0" x2=".8" y1="1" y2="0"><stop stop-color="#ffd351"/><stop offset=".34" stop-color="#ff5b37"/><stop offset=".62" stop-color="#e83088"/><stop offset="1" stop-color="#8759fb"/></linearGradient></defs>' +
      '<rect x="32" y="1" rx="5.6" width="20" height="20" fill="url(#ig'+id+')"/><g fill="none" stroke="#fff" stroke-width="1.5"><rect x="35.3" y="4.3" width="13.4" height="13.4" rx="4"/><circle cx="42" cy="11" r="3.3"/></g><circle cx="46.2" cy="6.8" r="1" fill="white"/></svg>';
    return ['16:9','9:16'].map((shape,i) => {
      const name = i ? 'YouTube Shorts / Instagram Reels' : 'YouTube / Instagram Video';
      const orientation = i ? 'Vertical' : 'Landscape';
      return '<button type="button" class="shapeCard" data-shape="'+shape+'" aria-label="'+name+', '+shape+', '+resolution(shape)+', '+orientation+'">' +
        '<span class="miniScene">'+logos.replaceAll('ig'+id,'ig'+id+i)+'<i class="chosen"></i><i class="miniScreen"></i></span>' +
        '<b>'+name.replace(' / ',' /<br>')+'</b><span class="shapeSpecs">'+shape+' · '+orientation+'</span><small>'+resolution(shape)+'</small></button>';
    }).join('');
  }
  $('startFormats').innerHTML = cards('start');
  $('editFormats').innerHTML = cards('edit');
  const settings = () => ({format:S.format, framing:S.framing, fps:S.fps});
  const matches = o => o.format === S.format && o.framing === S.framing && o.fps === S.fps;
  function pressed(container, attr, current) {
    for (const b of container.querySelectorAll('['+attr+']')) b.setAttribute('aria-pressed',b.getAttribute(attr)===String(current));
  }
  function updateDialog() {
    pressed(dialog,'data-shape',draft.format);
    pressed(dialog,'data-fps',draft.fps);
    pressed(dialog,'data-mode',draft.framing==='smart' ? 'fill' : draft.framing);
    $('trackOption').hidden = !['smart','fill'].includes(draft.framing);
    $('trackSubject').checked = draft.tracking;
    $('modeHint').textContent = {
      fit:'Keep the full picture with black bars where needed.',
      blur:'Keep the full picture over a blurred copy of the video.',
      fill:'Crop the edges to fill the canvas, centered on the frame.',
      smart:'Track people across the shot. Center the crop when no person is found.'
    }[draft.framing];
    $('outputSummary').textContent = resolution(draft.format)+' · MP4 · H.264';
  }
  function open(after) {
    next = after;
    draft = {...settings(),tracking:S.framing === 'smart'};
    $('otherShape').open = S.format === '4:5';
    $('applyFormat').textContent = after ? 'Continue' : 'Apply';
    updateDialog(); dialog.showModal();
  }
  dialog.addEventListener('keydown',e => e.stopPropagation());
  dialog.addEventListener('click',e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.shape) draft.format = b.dataset.shape;
    if (b.dataset.fps) draft.fps = +b.dataset.fps;
    if (b.dataset.mode) draft.framing = b.dataset.mode === 'fill' && draft.tracking ? 'smart' : b.dataset.mode;
    updateDialog();
  });
  $('trackSubject').onchange = e => { draft.tracking = e.target.checked; draft.framing = draft.tracking ? 'smart' : 'fill'; updateDialog(); };
  $('applyFormat').onclick = () => {
    dialog.close();
    if (next) next({...draft});
    else apply(draft.format,draft.framing,draft.fps);
    next = null;
  };
  $('startFormats').onclick = e => {
    const b = e.target.closest('[data-shape]');
    if (b) pickFormat(b.dataset.shape);
  };
  function sync() {
    pressed($('startFormats'),'data-shape',S.format);
    pressed($('fmtSeg'),'data-v',S.format);
    $('canvasSettings').dataset.shape = S.format;
    $('canvasSettings').querySelector('b').textContent = S.format;
    $('canvasSettings').querySelector('span').textContent = S.fps+' fps';
    $('canvasSettings').setAttribute('aria-label','Video format '+S.format+', '+S.fps+' fps. Open settings');
    $('canvasSettings').title = resolution(S.format)+' · '+S.fps+' fps · Edit video format';
    $('moreFormats').textContent = S.format==='4:5' ? '4:5' : 'Options';
    $('meta').textContent = S.project ? sizes[S.format].join('×')+' · '+S.fps+' fps' : '';
    video.style.objectFit = ['fit','blur'].includes(S.framing) ? 'contain' : 'cover';
    video.style.background = 'transparent'; video.style.objectPosition = '50% 50%';
    background.hidden = S.framing !== 'blur';
    lastPaint = -1;
    zones();
  }
  function apply(shape,mode,fps) {
    if (matches({format:shape,framing:mode,fps})) { S.fmtPick=shape; return; }
    const saved = S.project && S.mode === 'ai' && S.own;
    if (saved && (working() || $('sendBtn').disabled)) return;
    const preview = inPreview(), time = S.project ? headTime() : 0;
    S.framing=mode; S.fps=fps;
    if (S.project) {
      video.pause(); $('outVid').pause();
      if (preview) $('hfp').pause();
      dropLive(); S.rows = S.rowsOf = null;
      S.formatTime = time;
      showVid('src'); video.currentTime = time;
      $('vtOut').style.display = $('vtPv').style.display = 'none';
      if (!S.tpl && !saved) selectTpl('custom');
    }
    setFormat(shape);
    if (!S.project) return;
    drawTl(); textTools.invalidate();
    if (saved) return makeOwn('', [], null, true);
    if (preview) { S.liveShow = true; liveTick(); }
    setStage('Canvas updated to '+resolution(shape)+' at '+fps+' fps.',0);
  }
  async function seekPreview(t) {
    const player = $('hfp'), url = player.getAttribute('src');
    for (let retry=0; retry<80; retry++) {
      await new Promise(r=>setTimeout(r,80));
      if (player.getAttribute('src') !== url || !inPreview()) return;
      if (player.ready && player.iframeElement?.contentDocument?.getElementById('root')) {
        player.pause(); player.seek(toEdit(t)); textTools.invalidate(); return;
      }
    }
  }
  function zones() {
    if (lastShape !== S.format) {
      lastShape = S.format;
      $('previewZones').innerHTML = $('sz').innerHTML = S.format === '9:16' ? verticalZones : horizontalZones;
      $('szBtn').title = S.format === '9:16' ? 'Show space for Shorts and Reels controls and captions' : 'Show title and playback margins';
    }
    $('szBtn').style.display = $('outVid').style.display==='none' ? '' : 'none';
    $('szBtn').classList.toggle('on',!!S.safe);
    $('szBtn').setAttribute('aria-pressed',!!S.safe);
    $('sz').classList.toggle('on',!!S.safe);
    const overlay = $('previewZones');
    overlay.classList.toggle('on',!!S.safe && inPreview());
    if (inPreview()) {
      overlay.style.width = $('hfp').style.width;
      overlay.style.height = $('hfp').style.height;
    }
  }
  // The renderer emits the same shot boundaries and head positions for Live.
  function center(keys,t) {
    let lo=0, hi=keys.length-1;
    while (lo < hi) {
      const m = Math.ceil((lo+hi)/2);
      if (keys[m][0] <= t) lo=m; else hi=m-1;
    }
    const a=keys[lo], b=keys[lo+1];
    if (!b || a[2] !== b[2]) return a[1];
    return a[1]+(b[1]-a[1])*Math.max(0,Math.min(1,(t-a[0])/Math.max(.001,b[0]-a[0])));
  }
  function live(v) {
    if (!S.project || v.readyState < 2 || $('frame').style.display==='none') return;
    const track = S.rows?.framing;
    if (S.framing==='smart' && track?.keys?.length) {
      const vertical = track.axis==='y', r=v.videoWidth/v.videoHeight, [w,h]=sizes[S.format];
      const visible = vertical ? r*h/w : w/h/r;
      const focus = center(track.keys,v.currentTime-track.offset);
      const pct = Math.max(0,Math.min(1,(focus-visible/2)/Math.max(.0001,1-visible)))*100;
      v.style.objectPosition = vertical ? '50% '+pct+'%' : pct+'% 50%';
    } else if (v.style.objectPosition !== '50% 50%') v.style.objectPosition = '50% 50%';
    if (S.framing==='blur' && lastPaint !== v.currentTime) {
      lastPaint=v.currentTime;
      const [w,h]=sizes[S.format];
      if (background.width !== w/4 || background.height !== h/4) { background.width=w/4; background.height=h/4; }
      const k=Math.max(background.width/v.videoWidth,background.height/v.videoHeight);
      const bw=k*v.videoWidth,bh=k*v.videoHeight;
      background.getContext('2d').drawImage(v,(background.width-bw)/2,(background.height-bh)/2,bw,bh);
    }
  }
  sync();
  return {settings,matches,apply,sync,open,live,zones,seekPreview};
})();
