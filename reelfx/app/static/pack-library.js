// Data-only templates become ordinary editable timeline segments.
window.packLibrary = (() => {
  const kinds=['captions','vfx','transitions'];
  const hints={
    captions:'Apply to all captions, or select a time range first. Drag a style onto the timeline for a shorter section.',
    vfx:'Click to add at the playhead, or drag to a track. Select the block to edit its colour and strength.',
    transitions:'Click to cover the nearest cut or the playhead. Drag to place anywhere. The clips keep their timing.'
  };
  const storeKey='reelfx.favouriteTemplates';
  let sizes={};
  let stars=new Set(),kind='captions',starred=false,ready=false;
  try{stars=new Set(JSON.parse(localStorage.getItem(storeKey)||'[]'));}catch{}
  const items={captions:new Map(),vfx:new Map(),transitions:new Map()};
  const keyOf=(k,id)=>'pack_'+k+'_'+id;
  const grid=$('packGrid'), groups=$('packGroup'), query=$('packQuery');
  async function load(){
    try{
      const data=await api('/api/template-library');
      const builtins=Object.entries(data.native).map(([id,label])=>({
        id, name:TEXT.find(row=>row[0]===id)?.[1] || label.split(' (')[0], group:'Classic'
      }));
      data.captions.push(...builtins);
      sizes=data.groupSizes; LGkey='';
      let total=0;
      for(const k of kinds)for(const item of data[k]){
        items[k].set(item.id,item);
        total++;
        if(k==='captions'&&!TEXT.some(row=>row[0]===item.id))TEXT.push([item.id,item.name,item.group]);
        FXS[keyOf(k,item.id)]=k==='captions' ? {type:'text',style:item.id,label:item.name} :
          {type:k,preset:item.id,color:item.color,intensity:1,len:item.seconds,label:item.name};
      }
      $('packTotal').textContent=total;
      $('packError').textContent=data.errors.join(' · ');
      ready=true;
      if($('panePacks').style.display!=='none')open(kind);
    }catch(e){$('packError').textContent='Templates could not load. '+e.message;}
  }

  function caption(el,id){
    const item=items.captions.get(id);
    if(!item?.effect)return;
    el.classList.add('packCap',item.effect);
    el.style.setProperty('--ink',item.color);
    el.style.fontFamily=item.font;
    el.style.fontSize='calc('+item.size+' * var(--k))';
  }
  function sample(thumb,item){
    const text=document.createElement('span');
    text.className='lc b0 '+(item.effect?'':item.id);
    caption(text,item.id);
    const words=item.id==='hindigold'?['सपने','देखो']:item.id==='zoom'?['GO']:['Let’s','go'];
    const html=words.map((word,i)=>'<span class="w c'+i+(i===words.length-1?' k':'')+'">'+word+'</span>').join(' ');
    text.innerHTML=['colorbox','boxed'].includes(item.id)?'<span class="ln">'+html+'</span>':html;
    thumb.append(text);
    const nodes=text.querySelectorAll('.w');
    return p=>{
      const active=Math.floor(p*words.length);
      nodes.forEach((w,i)=>{
        w.classList.toggle('said',i<=active);w.classList.toggle('on',i===active);
        if(item.id==='zoom')w.style.transform='scale('+(1+.09*Math.sin(p*2*Math.PI))+')';
      });
    };
  }
  function graphic(thumb,item){
    const canvas=document.createElement('canvas'), spec={...item,kind};
    canvas.width=304;canvas.height=182;thumb.append(canvas);
    return p=>{
      thumb.classList.toggle('second',spec.kind==='transitions'&&p>=.5);
      ReelPack.draw(canvas,spec,p);
    };
  }
  // Only the hovered or keyboard-focused card animates.
  let frame=0, current=null;
  function stop(card){
    if(!current||(card&&current.card!==card))return;
    cancelAnimationFrame(frame);current.reset();current=null;
  }
  function cardFor(item){
    const key=keyOf(kind,item.id), cell=document.createElement('div');
    cell.className='packCell';
    cell.innerHTML='<button class="fxc"><span class="packThumb"></span><b></b></button><button class="packStar"></button>';
    const [card,star]=cell.querySelectorAll('button'), thumb=card.firstChild;
    card.dataset.fx=key;card.lastChild.textContent=item.name;
    card.title=item.name+(item.seconds?' · '+item.seconds+'s':'')+' · '+item.group;
    const isCap=kind==='captions', still=isCap?.8:kind==='transitions'?.29:.42;
    const paint=isCap?sample(thumb,item):graphic(thumb,item);
    const reset=()=>paint(still);
    reset();
    function animate(){
      if(current?.card===card||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
      stop();current={card,reset};
      const start=performance.now(),duration=Math.max(1.1,item.seconds||1.45)*1000;
      function next(now){
        paint(Math.max(0,now-start)%duration/duration);
        frame=requestAnimationFrame(next);
      }
      frame=requestAnimationFrame(next);
    }
    card.onpointerenter=animate;card.onpointerleave=card.onblur=()=>stop(card);
    card.onfocus=()=>{if(card.matches(':focus-visible'))animate();};
    card.onpointerdown=e=>{if(!canEdit())e.stopPropagation();};
    card.onclick=()=>apply(key);
    function mark(){
      const saved=stars.has(key);
      star.textContent=saved?'★':'☆';star.setAttribute('aria-pressed',saved);
      star.title=(saved?'Remove from favourites':'Add to favourites')+' · '+item.name;
      star.setAttribute('aria-label',star.title);
    }
    mark();
    star.onclick=()=>{
      if(stars.has(key))stars.delete(key);else stars.add(key);
      try{localStorage.setItem(storeKey,JSON.stringify([...stars]));}catch{}
      if(starred)render();else mark();
    };
    return cell;
  }
  function render(){
    stop();grid.replaceChildren();
    const q=query.value.trim().toLowerCase();
    const hits=[...items[kind].values()].filter(item=>
      (!groups.value||groups.value===item.group)&&(!starred||stars.has(keyOf(kind,item.id)))&&
      (item.name+' '+item.group+' '+item.id).toLowerCase().includes(q));
    $('packCount').textContent=hits.length+' / '+items[kind].size;
    if(!hits.length){
      const note=document.createElement('p');
      note.textContent=!ready?'Loading templates…':starred?'No favourites here. Tap the star filter to see all.':'No matches. Try another search or category.';
      grid.append(note);
    }
    for(const item of hits)grid.append(cardFor(item));
  }
  function open(k){
    kind=k;libTab('packs');
    for(const btn of $('packTabs').children){
      const on=btn.dataset.pack===kind;
      btn.classList.toggle('on',on);btn.setAttribute('aria-pressed',on);
    }
    $('packFiles').hidden=k!=='vfx';query.value='';
    groups.replaceChildren(new Option('All categories',''));
    for(const g of new Set([...items[k].values()].map(item=>item.group)))groups.add(new Option(g,g));
    $('packTip').textContent=hints[k];render();
    $('panePacks').scrollTop=0;
  }
  function canEdit(){
    if(!S.project||!dur()){$('packTip').textContent='Open a video before applying a template.';return false;}
    if(S.own&&S.mode==='ai'){$('packTip').textContent='Select an editable video template first.';return false;}
    return true;
  }
  function center(at,len,d){
    const half=Math.min(len/2,at,d-at);
    if(half>=.075)return [at-half,at+half];
    return at<d/2?[0,Math.min(len,d)]:[Math.max(0,d-len),d];
  }
  function apply(key){
    if(!canEdit())return;
    const {len,...g}=FXS[key];
    $('packTip').textContent=hints[kind];
    if(g.type==='text'){
      addText(g.style);
      if(!S.timed.length)$('packTip').textContent='Analyze speech or import subtitles to see your captions.';
      return;
    }
    let span=S.sel;
    if(!span&&g.type==='transitions'){
      const t=headTime(), [lo,hi]=vidEnds();
      const cuts=clipEnds().slice(1).map(c=>c.l).filter(at=>at>lo&&at<hi);
      const at=cuts.sort((a,b)=>Math.abs(a-t)-Math.abs(b-t))[0]??t;
      span=center(Math.max(0,Math.min(at-lo,hi-lo)),len,hi-lo).map(n=>n+lo);
    }
    span=span||atHead(len);
    addSeg(g,span);
    goTo(span[0]+(span[1]-span[0])*(g.type==='transitions'?.3:.4));
  }

  function pick({g,i,key},box){
    if(box.dataset.k===key&&box._pack===g)return;
    S.adjusting=null;box.dataset.k=key;box._pack=g;
    box.innerHTML='<b></b><input type="color" aria-label="Effect colour" title="Effect colour">'+
      '<input type="range" min="0" max="100" aria-label="Effect strength"><output></output><button class="btn sm ghost">Delete</button>';
    box.firstChild.textContent=g.label;
    const [color,level]=box.querySelectorAll('input'), out=box.querySelector('output');
    color.value=g.color||items[g.type].get(g.preset)?.color||'#ffffff';
    level.value=Math.round((g.intensity??1)*100);out.value=level.value+'%';
    const update=()=>{
      if(g.color===color.value&&g.intensity===level.value/100)return;
      snap();delete g.aiPack;g.color=color.value;g.intensity=level.value/100;drawTl();textTools.invalidate();
    };
    level.oninput=()=>{out.value=level.value+'%';};
    color.onchange=level.onchange=update;
    box.lastChild.onclick=()=>delSeg(i);
  }
  const layers=new Map();
  function live(){
    const root=$('packScene'),t=$('srcVid').currentTime;
    const active=S.project&&root.clientWidth ? S.segs.filter(g=>g.preset&&items[g.type]?.has(g.preset)&&g.t0<=t&&t<g.t1) : [];
    for(const [g,c] of layers)if(!active.includes(g)){c.remove();layers.delete(g);}
    if(!active.length)return;
    const w=Math.round(root.clientWidth*2),h=Math.round(root.clientHeight*2);
    if(!w||!h)return;
    active.forEach((g,i)=>{
      let c=layers.get(g);
      if(!c){
        c=document.createElement('canvas');layers.set(g,c);root.append(c);
        c.className=g.type;
      }
      if(c.width!==w||c.height!==h){c.width=w;c.height=h;c._key=null;}
      const p=(t-g.t0)/(g.t1-g.t0),key=[p,g.preset,g.color,g.intensity,i].join('/');
      if(key===c._key)return;
      c._key=key;
      if(root.children[i]!==c)root.insertBefore(c,root.children[i]||null);
      const spec=items[g.type].get(g.preset);
      ReelPack.draw(c,{...spec,kind:g.type,color:g.color??spec.color,intensity:g.intensity??1},p);
    });
  }

  $('libPacks').onclick=()=>$('panePacks').style.display==='none'?open(kind):libTab('edit');
  for(const btn of $('packTabs').children)btn.onclick=()=>open(btn.dataset.pack);
  $('packStars').onclick=()=>{
    starred=!starred;$('packStars').setAttribute('aria-pressed',starred);
    $('packStars').textContent=starred?'★':'☆';render();
  };
  $('packFiles').onclick=()=>libTab('vfx');
  query.oninput=groups.onchange=render;
  load();
  return {open,stop,caption,center,pick,live,
    groupSize:st=>sizes[st], isCustom:st=>!!items.captions.get(st)?.effect,
    label:g=>items[g.type]?.get(g.preset)?.name||g.preset
  };
})();
