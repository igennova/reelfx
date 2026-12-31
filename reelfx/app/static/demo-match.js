// Match a style without replacing the underlying footage. Keep edits isolated until Apply.
window.demoMatch = (() => {
  const dialog=$('matchDialog'), list=$('matchList'), input=$('matchFiles'), drop=$('matchDrop');
  const review=$('matchReview'), apply=$('matchApply'), plan=$('matchPlan'), ai=$('matchAI');
  const roles={timing:$('matchTiming'),look:$('matchLook'),motion:$('matchMotion')};
  const checks=['cuts','punch','captions','grade','graphics'];
  const tick=n=>Math.round(n*10000)/10000;
  const msg=(value,bad=false)=>{
    $('matchMessage').textContent=value;
    $('matchMessage').classList.toggle('bad',bad);
  };
  let demos=[],pid,project,start,end,proposal,busy=false,version=0;
  const active=()=>pid===S.project?.id && S.project===project && dialog.open;
  function lock(value){
    busy=value;
    $('matchOptions').inert=value;
    $('matchRoles').inert=value;
    list.inert=value;
    drop.disabled=value;
    plan.disabled=value||!demos.length;
    apply.disabled=value;
    dialog.setAttribute('aria-busy',value);
  }
  function invalidate(){
    proposal=null;review.hidden=apply.hidden=true;plan.hidden=false;
    $('matchPunch').disabled=!$('matchCuts').checked;
    $('matchPrompt').hidden=!ai.checked;
    $('matchPrivacy').textContent=ai.checked?
      'Your connected AI receives sampled demo frames, the selected transcript, timing and instructions. No audio is sent.':
      'Local mode estimates timing, colours and caption position. Callouts use your words. Enable AI for custom graphics and VFX.';
    msg('');
  }
  function render(){
    list.replaceChildren();
    demos.forEach((d,i)=>{
      const card=document.createElement('article');
      card.innerHTML='<video muted playsinline preload="metadata" controls></video><div><b></b><small></small><span class="matchCuts"></span></div><button aria-label="Remove demo">×</button>';
      const v=card.querySelector('video');
      v.src=d.url;
      v.onplay=()=>list.querySelectorAll('video').forEach(other=>{if(other!==v)other.pause();});
      card.querySelector('b').textContent=(i+1)+'. '+d.file.name;
      card.querySelector('small').textContent=(d.truncated?'First ':'')+d.duration.toFixed(1)+'s · '+d.cuts.length+' cuts · '+d.grade;
      const line=card.querySelector('.matchCuts');
      line.style.setProperty('--tint',d.accent);
      for(const c of d.cuts){
        const dot=document.createElement('i');
        dot.style.left=(c.at/d.duration*100)+'%';dot.title=c.at.toFixed(2)+'s';
        line.appendChild(dot);
      }
      card.lastChild.onclick=async()=>{
        if(busy)return;
        lock(true);
        try {
          await api('/api/style/remove',{id:pid,key:d.key});
          URL.revokeObjectURL(d.url);demos=demos.filter(x=>x!==d);
          invalidate();render();
        }catch(e){msg(e.message,true);}
        finally{lock(false);}
      };
      list.appendChild(card);
    });
    $('matchCount').textContent=demos.length+' / 3';
    drop.hidden=demos.length===3;
    drop.classList.toggle('compact',demos.length>0);
    $('matchRoles').hidden=demos.length<2;
    for(const [i,select] of Object.values(roles).entries()){
      const old=select.value;
      select.replaceChildren(...demos.map((d,j)=>new Option((j+1)+' · '+d.file.name,d.key)));
      if(demos.some(d=>d.key===old))select.value=old;
      else select.selectedIndex=Math.min(i,demos.length-1);
    }
    lock(busy);
  }
  async function add(files){
    if(busy||!active())return;
    const room=3-demos.length;
    const batch=Array.from(files).slice(0,room);
    if(!batch.length)return;
    const session=version, id=pid, errors=[];
    invalidate();lock(true);
    if(files.length>room)errors.push('Up to three demos fit. Extra files were skipped.');
    try{
      for(const file of batch){
        if(session!==version||!active())break;
        if(demos.some(d=>d.file.name===file.name && d.file.size===file.size && d.file.lastModified===file.lastModified)){
          errors.push(file.name+' is already here.');continue;
        }
        msg('Measuring cuts and colours in '+file.name+'…');
        try{
          const r=await reach('/api/style/file?id='+id,{method:'POST',body:file});
          const data=await r.json();
          if(!r.ok)throw new Error(data.error||'Could not read demo.');
          if(session!==version||!active()){
            api('/api/style/remove',{id,key:data.key}).catch(()=>{});return;
          }
          demos.push({...data,file,url:URL.createObjectURL(file)});
          render();
          // One sample can supply everything. Additional samples receive their own role.
          if(demos.length===2){roles.look.value=data.key;roles.motion.value=data.key;}
          if(demos.length===3)roles.motion.value=data.key;
        }catch(e){errors.push(file.name+' · '+e.message);}
      }
    }finally{
      if(session===version){
        lock(false);
        msg(errors.join(' ')||'Choose your settings, then review the edit.',!!errors.length);
      }
    }
  }
  function open(){
    if(!S.project||working()||S.rebuilding)return setStage('Open a video and finish the current task first.',0);
    if(S.own&&S.mode==='ai')return setStage('Open the finished AI video as a clip first.',0);
    const [lo,hi]=vidEnds();
    start=Math.max(lo,S.sel?.[0]??lo);end=Math.min(hi,S.sel?.[1]??hi);
    if(end-start<.3)return setStage('Choose at least 0.3 seconds of video.',0);
    if(pid!==S.project.id){
      demos.forEach(d=>URL.revokeObjectURL(d.url));
      demos=[];pid=S.project.id;ai.checked=false;$('matchPrompt').value='';
    }
    project=S.project;
    $('matchRange').textContent=S.format+' · '+start.toFixed(2)+'–'+end.toFixed(2)+'s · '+(S.sel?'Selection':'Full edit');
    for(const id of ['srcVid','pvVid','outVid'])$(id).pause();
    if(inPreview())$('hfp').pause();
    invalidate();render();dialog.showModal();
  }
  function present(){
    const {segments,cuts,grade,summary,warnings,accent,ai}=proposal;
    const captions=segments.find(g=>g.type==='text');
    const layers=segments.filter(g=>g.type==='motion');
    const fx=segments.filter(g=>['transitions','vfx'].includes(g.type));
    const message=[cuts.length+' cuts',layers.length+' animated layers',fx.length+' effects'];
    if(captions)message.push(captions.label+' · '+Math.round(captions.captionY)+'% down');
    if(grade)message.push(grade+' grade');
    review.replaceChildren();review.hidden=false;
    const title=document.createElement('b');
    title.textContent=ai?'AI edit plan':'Local edit plan';
    title.style.borderLeft='4px solid '+accent;title.style.paddingLeft='8px';review.append(title);
    const lines=[message.join(' · '),summary];
    if(cuts.length)lines.push('Split at '+cuts.slice(0,8).map(t=>(t+start).toFixed(2)+'s').join(', ')+(cuts.length>8?' …':''));
    if(fx.length)lines.push(fx.slice(0,6).map(g=>g.label).join(' · '));
    if(layers.length)lines.push(layers.slice(0,6).map(g=>g.label).join(' · '));
    if(captions && S.tpl && S.tpl.id!=='custom')lines.push('Applying captions switches the current look to Captions & Effects.');
    if(cuts.length&&S.project.crossfade)lines.push('Baked crossfades keep their existing clip boundaries.');
    for(const line of [...lines,...warnings]){
      if(!line)continue;
      const p=document.createElement('p');p.textContent=line;review.append(p);
    }
    const changed=segments.length||grade||cuts.length;
    apply.hidden=!changed;plan.hidden=!!changed;
    msg(changed?'Review the proposed changes. Undo restores your edit.':'No edits detected. Try another demo or change settings.',!changed);
  }
  async function build(){
    if(!active()||!demos.length||busy)return;
    if(ai.checked&&!S.ai?.provider)return msg('Connect an AI in Settings or turn off AI analysis for local matching.',true);
    const session=version;
    lock(true);msg(ai.checked?'Designing editable layers with your AI…':'Mapping edits to your timeline…');
    try{
      const options=Object.fromEntries(checks.map(k=>[k,$('match'+k[0].toUpperCase()+k.slice(1)).checked]));
      const words=S.timed.filter(w=>w.t0>=start&&w.t0<end).slice(0,900).map(w=>({w:w.w,t0:tick(w.t0-start)}));
      const result=await api('/api/style/plan',{id:pid,roles:Object.fromEntries(Object.entries(roles).map(([k,v])=>[k,v.value])),
        ...formats.settings(),...options,words,duration:tick(end-start),clock:$('matchClock').value,
        ai:ai.checked,prompt:ai.checked?$('matchPrompt').value:''});
      if(session!==version||!active())return;
      proposal=result;present();
    }catch(e){if(session===version)msg(e.message,true);}
    finally{if(session===version)lock(false);}
  }

  // Split the source metadata just like the regular Split tool. Reapplying a
  // match can join only boundaries created by the earlier match in this range.
  function splitAt(cuts){
    if(S.project.crossfade)return;
    const pieces=parts(true), keep=[];
    for(const t of S.project.matchSplits||[]){
      if(t<start||t>=end){keep.push(t);continue;}
      const i=pieces.findIndex(c=>c.was[0]===t);
      const a=pieces[i-1],b=pieces[i];
      if(a&&b&&a.id===b.id&&Math.abs(a.b-b.a)<.0002){
        pieces.splice(i-1,2,{...a,b:b.b,was:[a.was[0],b.was[1]]});
      }
    }
    for(const pos of cuts){
      const t=tick(start+pos);
      const i=pieces.findIndex(c=>t>=c.was[0]+.0999&&t<=c.was[1]-.0999);
      if(i<0||cutsNow().some(([a,b])=>a<t&&t<b))continue;
      const c=pieces[i], at=tick(c.a+t-c.was[0]);
      pieces.splice(i,1,{...c,b:at,was:[c.was[0],t]},{...c,a:at,was:[t,c.was[1]]});
      keep.push(t);
    }
    S.project={...S.project,parts:pieces.map(({was,...p})=>p),
      clips:pieces.map(({was})=>({start:was[0],end:was[1]})),matchSplits:keep};
  }
  function commit(){
    if(busy||!proposal)return;
    if(!active())return msg('The video changed. Reopen Match style.',true);
    const {segments,cuts,grade}=proposal;
    const captions=segments.some(g=>g.type==='text');
    snap(false,true);
    if(!S.tpl||captions&&S.tpl.id!=='custom')selectTpl('custom');
    if(captions){$('capSw').classList.add('on');S.hookOnly=false;}
    if(grade)$('grade').value=grade;
    if($('matchCuts').checked)splitAt(cuts);
    const scope=tick(start)+'-'+tick(end);
    const selected={text:'matchCaptions',motion:'matchGraphics',vfx:'matchGraphics',transitions:'matchCuts',zoom:'matchCuts'};
    const old=S.segs.filter(g=>g.matchScope!==scope||!selected[g.type]||!$(selected[g.type]).checked);
    S.segs=old.concat(segments.map(g=>({...g,t0:tick(start+g.t0),t1:tick(start+g.t1),matchScope:scope})));
    S.rw=S.cp=S.act=S.sel=S.vclip=null;
    dialog.close();
    renderSegs();drawTl();textTools.invalidate();
    goTo(Math.min(end-.04,start+Math.min(.6,(end-start)/3)));
    setStage('Style applied. Select a block to adjust it or use Undo to restore the previous edit.',0);
  }
  function caption(el,seg){
    if(!seg?.captionY)return;
    const y=S.format==='9:16'?Math.min(72,Math.max(18,seg.captionY)):seg.captionY;
    el.style.setProperty('top',y+'%','important');
    el.style.bottom='auto';el.style.transform='translateY(-50%)';
    if(seg.accent){
      el.style.setProperty('--ink',seg.accent);
      if(seg.style==='bold')el.querySelectorAll('.on').forEach(w=>w.style.color=seg.accent);
    }
  }
  let scale='';
  function live(){
    const v=$('srcVid'), t=v.currentTime;
    const s=S.project&&S.segs.find(g=>g.type==='zoom'&&g.matchScale&&g.t0<=t&&t<g.t1);
    const next=s?String(s.matchScale):'';
    if(next!==scale){scale=next;v.style.scale=next;}
  }
  $('matchBtn').onclick=open;
  $('matchClose').onclick=()=>dialog.close();
  dialog.onkeydown=e=>e.stopPropagation();
  dialog.onclose=()=>{
    version++;lock(false);
    list.querySelectorAll('video').forEach(v=>v.pause());
  };
  for(const event of ['dragenter','dragover','dragleave','drop'])dialog.addEventListener(event,e=>{
    e.preventDefault();e.stopPropagation();
    drop.classList.toggle('over',event==='dragenter'||event==='dragover');
    if(event==='drop')add(e.dataTransfer.files);
  });
  drop.onclick=()=>input.click();
  input.onchange=()=>{const files=[...input.files];input.value='';add(files);};
  $('matchOptions').oninput=$('matchRoles').onchange=invalidate;
  plan.onclick=build;apply.onclick=commit;
  return {open,caption,live};
})();
