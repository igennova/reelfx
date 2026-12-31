// Scrubbable canvas graphics. No wall clock or retained particles: a time and
// a preset describe one frame in the picker, live view and exported video.
const ReelPack = (() => {
  const tau = Math.PI * 2, sin = Math.sin, cos = Math.cos;
  const unit = n => Math.min(1,Math.max(0,n)), frac = n => n - Math.floor(n);
  const ease = n => (n=unit(n), n*n*(3-2*n));
  function draw(canvas, spec, progress) {
    const ctx = canvas.getContext('2d'), scale = Math.min(canvas.width,canvas.height)/1000;
    ctx.clearRect(0,0,canvas.width,canvas.height);
    if (!spec || progress < 0 || progress >= 1) return;
    const w = canvas.width/scale, h = canvas.height/scale, x=w/2, y=h/2, radius=Math.hypot(x,y);
    const {effect:fx,color:a,alt:b,variant:v=0} = spec;
    const cut = spec.kind==='transitions', p=progress, time=p*spec.seconds;
    let seed = 9923;
    function rand() { seed = Math.imul(seed,1664525)+1013904223 >>> 0; return seed/4294967296; }
    const fade = (c,n) => c + Math.round(unit(n)*255).toString(16).padStart(2,'0');
    function rect(c,l,t,width,height) {
      ctx.fillStyle=c; ctx.fillRect(l,t,width,height);
    }
    function dot(c,u,z,r,stroke=0) {
      ctx.beginPath(); ctx.arc(u,z,r,0,tau);
      if(stroke) {ctx.lineWidth=stroke;ctx.strokeStyle=c;ctx.stroke();}
      else {ctx.fillStyle=c;ctx.fill();}
    }
    function path(c,points,line=0) {
      ctx.beginPath();
      for (const [u,z] of points) ctx.lineTo(u,z);
      if (line) {ctx.lineWidth=line;ctx.strokeStyle=c;ctx.stroke();}
      else {ctx.fillStyle=c;ctx.fill();}
    }
    function glow(c,u,z,r,opacity=1) {
      const g=ctx.createRadialGradient(u,z,0,u,z,r);
      g.addColorStop(0,fade(c,opacity));g.addColorStop(.32,fade(c,opacity*.38));g.addColorStop(1,fade(c,0));
      rect(g,u-r,z-r,r*2,r*2);
    }
    function arc(c,u,z,r,from,to,line) {
      ctx.beginPath(); ctx.arc(u,z,r,from,to); ctx.strokeStyle=c;ctx.lineWidth=line;ctx.stroke();
    }
    function star(u,z,r,c) {
      glow(c,u,z,r*1.35,.66);
      path(c,[[u,z-r],[u+r*.13,z-r*.14],[u+r*.8,z],[u+r*.13,z+r*.14],
              [u,z+r],[u-r*.13,z+r*.14],[u-r*.8,z],[u-r*.13,z-r*.14]]);
    }
    // Two phases cover the source cut. The centre holds for at least one frame.
    function transition() {
      const incoming=p<=.5, t=ease((incoming?p:1-p)/.45);
      const travel=incoming?t:2-t;
      if(t===0)return;
      if(fx==='fade') {rect(fade(a,t),0,0,w,h);return;}
      if(fx==='flare'||fx==='filmwipe') {
        rect(fade(b,t**3),0,0,w,h);
        ctx.globalCompositeOperation='lighter';
        for(let i=0;i<5;i++){
          const z=y+y*sin(i*8+travel*3)*.86;
          glow(i%2?a:b,w*travel/2,z,radius*t*(.5+rand())+1,t*.62);
        }
        if(fx==='filmwipe') for(let i=0;i<85;i++) glow(i%2?a:b,w*rand(),h*rand(),(60+rand()*180)*t+1,t*.72);
        if(v) for(let i=0;i<6;i++)rect(fade(a,t*.6),w*(travel/2-.6+rand()),0,rand()*38,h);
        return;
      }
      if (t>=.9999) rect(a,0,0,w,h);
      if(fx==='wipe'||fx==='slash') {
        ctx.translate(x,y);
        const angle=fx==='slash'?-.58:[Math.PI,0,-Math.PI/2,Math.PI/2][v];
        ctx.rotate(angle);
        const r=Math.abs(x*cos(angle))+Math.abs(y*sin(angle));
        const l=-3*r+2*r*travel;
        rect(a,l,-radius,r*2,radius*2);
        rect(b,l+(incoming?2*r:0)-32,-radius,64,radius*2);
        if(fx==='slash')rect(b,l+(incoming?2*r+48:-66),-radius,18,radius*2);
      } else if(['zigzag','tide','tear'].includes(fx)){
        const edge=[];
        for(let i=0;i<=110;i++){
          const s=i/110;
          const d=fx==='zigzag'?Math.abs(frac(s*10)-.5)*180:fx==='tear'?rand()*52:80*sin(s*8+p*5);
          edge.push([w*(incoming?t:1-t)+d*sin(t*Math.PI),s*h]);
        }
        const l=incoming?0:w;
        path(a,[[l,0],...edge,[l,h]]);path(b,edge,fx==='tear'?21:12);
      } else if(fx==='iris') {
        const r=(1-t)*(v===1?x+y:radius);
        const hole=half=>{
          ctx.beginPath(); ctx.rect(0,0,w,h);
          if(!v){ctx.moveTo(x+half,y);ctx.arc(x,y,half,0,tau);}
          else if(v===1){ctx.moveTo(x,y-half);ctx.lineTo(x+half,y);ctx.lineTo(x,y+half);ctx.lineTo(x-half,y);}
          else ctx.rect(x-half,y-half,2*half,2*half);
          ctx.fill('evenodd');
        };
        ctx.fillStyle=b;hole(r);ctx.fillStyle=a;hole(r+33);
      } else if(fx==='expand') {
        dot(b,x,y,(radius+38)*t);dot(a,x,y,radius*t);
      } else if(fx==='clock') {
        const blades=[1,4,9][v]||1;
        for(let i=0;i<blades;i++){
          const m=(i+(incoming?0:1-t))*tau/blades-Math.PI/2;
          ctx.beginPath();ctx.moveTo(x,y);ctx.arc(x,y,radius,m,m+tau*t/blades);
          ctx.fillStyle=a;ctx.fill();
          const q=m+(incoming?tau*t/blades:0);
          path(b,[[x,y],[x+cos(q)*radius,y+sin(q)*radius]],16);
        }
      } else if(fx==='curtain'||fx==='blinds'||fx==='stairs') {
        const horizontal=fx!=='stairs'&&v, count=fx==='curtain'?2:fx==='stairs'?9:12;
        for(let i=0;i<count;i++){
          const gap=fx==='stairs' ? .04*i : 0;
          const q=unit((t-gap)/(1-gap)), flip=(fx!=='stairs'||v)&&i%2;
          if(fx==='curtain') {
            if(horizontal)rect(a,0,flip?h-y*q:0,w,y*q+1);
            else rect(a,flip?w-x*q:0,0,x*q+1,h);
          } else if(fx==='stairs') {
            rect(i%2?a:b,i*w/count,flip?h*(1-q):0,w/count+1,h*q);
          } else if(horizontal)rect(i%2?a:b,0,(i+.5-q/2)*h/count,w,h*q/count+1);
          else rect(i%2?a:b,(i+.5-q/2)*w/count,0,w*q/count+1,h);
        }
      } else if(fx==='tiles'||fx==='bubblecut') {
        const d=fx==='bubblecut'?225:v===1?85:155;
        for(let i=0;i<w/d;i++) for(let j=0;j<h/d;j++){
          const k=fx==='bubblecut'||v===1?rand():v===2?(i+j)%2:(i+j)*d/(w+h);
          const q=unit(t*1.8-k*.8), c=(i+j)%2?a:b;
          if(fx==='bubblecut')dot(c,(i+.5)*d,(j+.5)*d,d*q*.74);
          else if(q)rect(c,(i+.5-q/2)*d,(j+.5-q/2)*d,(d+1)*q,(d+1)*q);
        }
      }
    }

    function atmosphere(){
      if(fx==='mist') {
        for(let i=0;i<32;i++) glow(i%2?a:b,(-.25+1.5*rand())*w+160*sin(time+i),h*(.84+.28*rand()),185+rand()*315,.19);
        return;
      }
      const rain=fx==='rain', up=['bubbles','fireflies','sparks','bokeh'].includes(fx);
      const count=rain?310:fx==='bokeh'?60:fx==='bubbles'?38:fx==='petals'?70:170;
      for(let i=0;i<count;i++){
        const depth=rand(), speed=.25+depth*.75, phase=rand()*tau;
        const fall=rain?.95:fx==='sparks'?.41:fx==='snow'&&v?.55:fx==='bokeh'?.064:.18;
        const f=frac(rand()+time*speed*fall);
        const z=(up?1-f:f)*(h+180)-90;
        const u=frac(rand()+(rain||v&&fx==='snow'?(v?-.38:-.09)*f:.04*sin(phase+time*1.6)))*(w+120)-60;
        const c=i%3?a:b;
        if(rain)path(fade(c,speed*.59),[[u,z],[u+(v?26:4)*speed,z-71*speed]],.8+1.7*depth);
        if(fx==='snow')dot(fade(c,.45+depth*.51),u,z,1.3+depth*5);
        if(fx==='sparks'||fx==='fireflies'){
          const intensity=.5+.46*sin(phase+time*3);
          glow(c,u,z,speed*33,intensity*.64);dot(fade(c,intensity),u,z,1+depth*3.2);
          if(fx==='sparks')path(fade(c,.7),[[u,z],[u-3,z+13*depth]],1.9);
        }
        if(fx==='bubbles'||fx==='bokeh'){
          const r=5+depth*(fx==='bubbles'?47:72);
          dot(fade(c,.15),u,z,r);dot(fade(c,fx==='bubbles'?.63:.28),u,z,r,2);
          if(fx==='bubbles') arc('#ffffffce',u,z,r*.8,3.57,4.46,3);
        }
        if(fx==='petals'){
          ctx.save();ctx.translate(u,z);ctx.rotate(time+phase);ctx.fillStyle=fade(c,.8);
          ctx.beginPath();ctx.ellipse(0,0,4+speed*12,1+Math.abs(sin(time*2+phase))*9,.4,0,tau);ctx.fill();ctx.restore();
        }
      }
    }
    function film(){
      if(fx==='grain'||fx==='film') {
        seed+=Math.floor(time*24);
        for(let i=0;i<4600;i++)rect(fade(i%2?a:b,rand()*.34),rand()*w,rand()*h,2+rand()*4,2+rand()*5);
      }
      if(fx==='film'||fx==='scratch'){
        for(let i=0;i<6;i++)rect(fade(a,.22+rand()*.22),w*rand()+8*sin(time*8+i),0,.8+rand()*1.3,h);
        for(let i=0;i<64;i++)dot(fade(a,.5),w*rand(),h*frac(rand()+time*.4),rand()*3);
      }
      if(fx==='vignette'||fx==='film'||fx==='gate') {
        const g=ctx.createRadialGradient(x,y,180,x,y,radius*(fx==='vignette'?1.25-.32*p:1));
        g.addColorStop(0,'#00000000');g.addColorStop(1,fade(fx==='vignette'?a:b,.86));rect(g,0,0,w,h);
      }
      if(fx==='gate'){
        for(let u of [0,w-54]){
          rect(b,u,0,54,h);
          for(let i=-1;i<h/75;i++)rect(fade(a,.85),u+12,(i+frac(time*2.6))*75,30,43);
        }
      }
      if(fx==='bars'){
        const z=h*.115*ease(Math.min(p,1-p)*4);
        rect(a,0,0,w,z);rect(a,0,h-z,w,z);
      }
      if(fx==='burn') {
        glow(a,w*p,h*.9,radius,.76);glow(b,w*p,h*.93,radius*.49,.77);
        for(let i=0;i<65;i++)glow(i%2?a:b,w*p+(rand()-.5)*500,h*(1-rand()*.44),60+rand()*75,.28);
      }
      if(fx==='light'){
        ctx.translate(w*(p*2-.5),y);ctx.rotate(.35);
        const g=ctx.createLinearGradient(-195,0,195,0);
        g.addColorStop(0,fade(a,0));g.addColorStop(.48,fade(a,.78));g.addColorStop(.68,fade(b,.37));g.addColorStop(1,fade(b,0));
        rect(g,-195,-radius,390,2*radius);
      }
      if(fx==='lens'){
        const u=w*p,z=h*(.26+.2*p);
        glow(a,u,z,270,.8);glow(b,u,z,68);
        for(const r of [2,9,31])rect(fade(a,1.4/r),0,z-r,w,2*r);
        for(let i=0;i<9;i++)dot(fade(i%2?a:b,.2),x+(x-u)*i/6,y+(y-z)*i/6,7+rand()*52);
      }
    }
    function energy(){
      const polar=(d,r)=>[x+cos(d)*r,y+sin(d)*r];
      if(fx==='bolt'){
        const strike=(u,z,l,thickness)=>{
          const pts=[[u,z]];
          for(let j=1;j<=18;j++)pts.push([u+=sin(j*15+time*18)*34+rand()*56-28,z+l*j/18]);
          for(const width of [28,12,4])path(width===4?b:fade(a,width===28?.14:.5),pts,width*thickness);
          return pts;
        };
        const pts=strike(x*.62,0,h,1);
        for(const j of [4,7,12])strike(...pts[j],h*.18,.45);
        glow(a,pts[7][0],pts[7][1],260,.5);
      }
      if(fx==='ring'||fx==='orbit'){
        const orbit=fx==='orbit';
        ctx.translate(x,y);ctx.rotate(-.42);if(orbit)ctx.scale(1,.42);
        for(let j=0;j<(orbit?3:v?15:3);j++){
          const r=orbit?290+j*62:v?260+j*8+10*sin(time*4+j):Math.max(1,(p-j*.035)*radius);
          const start=time*(j%2?2:-2)+rand()*tau, end=start+(orbit?.72:v?.21:1)*tau;
          const color=j%2?a:b;
          arc(fade(color,.25),0,0,r,start,end,20);
          arc(color,0,0,r,start,end,4);
          if(orbit||v)star(cos(end)*r,sin(end)*r,orbit?35:9,color);
        }
      }
      if(fx==='star'){
        const r=500*sin(Math.PI*p)**4;
        glow(a,x,y,2*r+1,.9);star(x,y,r,b);
        for(let i=0;i<54;i++){
          const d=rand()*tau;path(fade(a,.45),[polar(d,r*.1),polar(d,r*rand()*1.7)],4);
        }
      }
      if(fx==='meteor'){
        for(let j=0;j<28;j++){
          const f=frac(rand()+time*.53),u=w*(rand()*1.6-.55*f),z=f*(h+300)-150;
          const g=ctx.createLinearGradient(u,z,u+112,z-176);
          g.addColorStop(0,a);g.addColorStop(1,fade(b,0));
          path(g,[[u,z],[u+112,z-176]],5);star(u,z,13,b);
        }
      }
      if(fx==='rays'){
        for(let i=0;i<=26;i++){
          const u=w*(i/21-.15+sin(time*3)*.18);
          path(fade(i%2?a:b,.6),[[x,h],[u,0]],i%3?2:6);
        }
        glow(b,x,h,450);
      }
      if(['burst','speed','warp'].includes(fx)){
        for(let i=0;i<155;i++){
          const d=rand()*tau, c=i%2?a:b;
          const f=fx==='burst'?ease(p)*rand():frac(rand()+time*.85);
          const r=fx==='speed'?340+f*radius:radius*f*f;
          const end=r+rand()*(fx==='burst'?74:230)*f;
          path(fade(c,.25+.7*f),[polar(d,r),polar(d,end)],1+f*6);
          if(fx==='burst')glow(c,...polar(d,end),20*f+1);
        }
      }
    }
    function digital(){
      if(fx==='scan'||fx==='vhs'){
        for(let z=0;z<h;z+=7)rect(fade(a,.22),0,z,w,2);
        const z=frac(time*.45)*h;
        for(let i=-45;i<45;i++)rect(fade(b,(1-Math.abs(i)/45)*.23),0,z+i*2,w,2);
        if(fx==='vhs'){
          for(let j=0;j<100;j++)rect(fade(j%2?a:b,rand()*.6),rand()*w,z+rand()*80,rand()*300,rand()*5);
          rect(fade(a,.35),0,h-30,w,10);
        }
      }
      if(fx==='pixels'){
        for(let j=0;j<82;j++){
          const z=Math.floor(rand()*h/24)*24;
          const u=Math.floor((rand()*w+sin(j+time*9)*120)/24)*24;
          rect(fade(j%2?a:b,rand()*.68),u,z,24*(1+Math.floor(rand()*8)),24);
        }
      }
      if(fx==='code'){
        ctx.font='bold 25px monospace';
        for(let u=12;u<w;u+=36){
          const t=rand()+(time*.24)*(1+rand());
          for(let j=0;j<15;j++){
            ctx.fillStyle=j?fade(a,(1-j/15)*.75):b;
            ctx.fillText(Math.floor(rand()*16).toString(16),u,frac(t-j*30/h)*h);
          }
        }
      }
      if(fx==='radar'){
        for(let i=0;i<65;i++)path(fade(a,(65-i)*.003),[[x,y],[x+420*cos(time*3-i*.016),y+420*sin(time*3-i*.016)]],8);
        for(let j=1;j<5;j++)dot(fade(a,.76),x,y,j*105,2);
        for(let i=0;i<12;i++){
          const d=tau*rand(),r=400*rand();
          dot(fade(b,1-frac((time*3-d)/tau)),x+r*cos(d),y+r*sin(d),9);
        }
      }
      if(['focus','target','rec'].includes(fx)){
        const r=fx==='target'?182+74*(1-ease(p*4)):fx==='focus'?235+sin(time*4)*28:0;
        const u=x+(fx==='target'?sin(time*2)*102:0);
        for(const j of [-1,1])for(const k of [-1,1]){
          const l=u+(r||x-54)*j,t=y+(r||y-54)*k;
          path(fx==='rec'?b:a,[[l-j*72,t],[l,t],[l,t-k*72]],8);
        }
        if(fx==='rec'){
          dot(fade(a,.72+.28*cos(time*5)),116,115,18);
          ctx.fillStyle=b;ctx.font='bold 42px monospace';ctx.fillText('REC',155,130);
        }else{
          path(b,[[u-32,y],[u+32,y]],4);path(b,[[u,y-32],[u,y+32]],4);
          if(fx==='target')for(let i=0;i<4;i++)arc(a,u,y,r*.72,time+i*1.57,time+i*1.57+1,4);
        }
      }
      if(fx==='grid'){
        for(let i=-14;i<=14;i++)path(fade(a,.64),[[x,y],[x+i*w*.18,h]],3);
        for(let i=0;i<22;i++)rect(fade(b,.66),0,y+y*frac(i/22+time*.2)**3,w,3);
      }
      if(fx==='wave')for(let i=1;i<68;i++){
        const r=6+96*Math.abs(sin(i*.74+time*7)*cos(i*.13-time*2));
        rect(i%4?a:b,w*i/68,h*.8-r,w/110,r*2);
      }
    }
    function illustration(){
      if(['twinkle','hearts','confetti'].includes(fx)){
        for(let i=0;i<(fx==='confetti'?130:32);i++){
          const f=rand(),u=w*frac(rand()+.025*sin(i+time*4)),c=i%2?a:b,r=8+rand()*28;
          if(fx==='twinkle')star(u,h*f,r*(1+.84*sin(i+time*5)),c);
          if(fx==='hearts'){
            const z=(h+100)*frac(f-.28*time)-50;
            dot(c,u-r*.44,z,r*.56);dot(c,u+r*.44,z,r*.56);
            path(c,[[u-r*.92,z+r*.3],[u+r*.92,z+r*.3],[u,z+r*1.25]]);
          }
          if(fx==='confetti'){
            ctx.save();ctx.translate(u,(h+100)*frac(f+time*.34)-50);ctx.rotate(time*4+i);
            rect(i%3?c:'#ffffff',0,0,r,12*cos(time*7+i));ctx.restore();
          }
        }
      }
      if(fx==='comic'){
        for(let i=0;i<65;i++){
          const d=tau*i/65,r=260+rand()*190+30*sin(time*5+i);
          path(fade(i%3?a:b,.72),[[-.02,radius],[0,r],[.02,radius]].map(([q,l])=>[x+l*cos(d+q),y+l*sin(d+q)]));
        }
      }
      if(fx==='scribble'){
        const pts=[];
        for(let i=0;i<=145*ease(p*2.6);i++){
          const d=i*.062;pts.push([x+(343+2*d)*cos(d),y+181*sin(d)-53*cos(d)+i*.16]);
        }
        path(b,pts,21);path(a,pts,14);
      }
      if(fx==='arrows'){
        for(const j of [-1,1]){
          const u=x+j*(142+27*sin(time*6));
          const pts=[[u+j*204,y-91],[u,y],[u+j*105,y+36],[u,y],[u+j*33,y-91]];
          path(b,pts,30);path(a,pts,20);
        }
      }
      if(fx==='spotlight'){
        const u=x+sin(time*2)*w*.22;
        const g=ctx.createRadialGradient(u,y,206,u,y,333);
        g.addColorStop(0,fade(a,0));g.addColorStop(1,fade(b,.72));rect(g,0,0,w,h);dot(a,u,y,230,5);
      }
      if(fx==='dots'){
        for(let j=0;j<12;j++)for(let i=0;i+j<12;i++){
          const r=1+(12-i-j)*(1.2+.4*sin(time*4+i+j));
          dot(a,i*42,j*42,r);dot(b,w-i*42,h-j*42,r);
        }
      }
      if(fx==='ribbon'||fx==='aurora'){
        for(let i=0;i<41;i++){
          const pts=[];
          for(let j=0;j<=90;j++){
            const z=sin(j*.064+time*2+i*.033)*103+cos(j*.098-time*3)*48;
            pts.push([w*j/90,fx==='ribbon'?h*.75+z+i*2:h*.13+z+i*6]);
          }
          path(fade(i<20?a:b,.5*sin(Math.PI*i/41)),pts,fx==='ribbon'?3:13);
        }
      }
    }
    ctx.save();ctx.scale(scale,scale);
    ctx.globalAlpha=(spec.intensity??1)*(cut?1:ease(Math.min(p,1-p)*9));
    ctx.lineJoin='round';ctx.lineCap='round';
    if(cut)transition();
    else if(['mist','rain','snow','sparks','petals','bubbles','bokeh','fireflies'].includes(fx))atmosphere();
    else if(['grain','film','gate','scratch','bars','vignette','burn','light','lens'].includes(fx))film();
    else if(['bolt','ring','burst','meteor','star','warp','speed','rays','orbit'].includes(fx))energy();
    else if(['scan','vhs','pixels','code','radar','focus','rec','target','grid','wave'].includes(fx))digital();
    else illustration();
    ctx.restore();
  }

  function bind(tl,root,spec,w,h,start,duration){
    const c=document.createElement('canvas');
    c.style.cssText='position:absolute;inset:0;width:100%;height:100%';
    c.width=c.height=1;root.append(c);
    let progress=-1;
    const clock={
      get at(){return progress;},
      set at(value){
        progress=value;
        if(value<0||value>=1){if(c.width!==1)c.width=c.height=1;return;}
        if(c.width!==w){c.width=w;c.height=h;}
        draw(c,spec,value);
      }
    };
    tl.fromTo(clock,{at:0},{at:1,duration,ease:'none',immediateRender:false},start);
  }
  return {draw,bind};
})();
