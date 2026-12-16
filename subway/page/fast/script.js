{
const D=JSON.parse(document.getElementById('data').textContent);
const ST=D.st, COL=D.col, RUN={fast:D.fast,slow:D.slow};
const css=v=>getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const hm=s=>{s=Math.round(s);const h=Math.floor(s/3600)%24,m=Math.floor(s%3600/60);return String(h).padStart(2,'0')+':'+String(m).padStart(2,'0')};
const ms=s=>{s=Math.round(s);return Math.floor(s/60)+':'+String(s%60).padStart(2,'0')};
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// projection
const ids=Object.keys(ST);let la0=1e9,la1=-1e9,lo0=1e9,lo1=-1e9;
for(const k of ids){const[,a,o]=ST[k];la0=Math.min(la0,a);la1=Math.max(la1,a);lo0=Math.min(lo0,o);lo1=Math.max(lo1,o)}
const kx=Math.cos((la0+la1)/2*Math.PI/180);
const map=document.getElementById('map'),g=map.getContext('2d');let W=0,H=0,sc=1,ox=0,oy=0;
const P=id=>{const[,a,o]=ST[id];return[ox+(o-lo0)*kx*sc,oy+(la1-a)*sc]};
function fit(){const r=map.getBoundingClientRect(),dp=devicePixelRatio||1;W=r.width;H=r.height;map.width=W*dp;map.height=H*dp;g.setTransform(dp,0,0,dp,0,0);
 const pw=(lo1-lo0)*kx,ph=la1-la0;sc=Math.min((W-24)/pw,(H-24)/ph);ox=(W-pw*sc)/2;oy=(H-ph*sc)/2}
// position + coverage at time t
function state(A,t){let n=0,pos=null,act='Waiting for the first train';
 for(const a of A){if(t<a.a){if(!pos)pos=a.s[0];break}
  if(t<=a.b){const f=(t-a.a)/Math.max(1,a.b-a.a);
   if(a.k==='r'){const x=f*(a.s.length-1),i=Math.min(a.s.length-2,Math.floor(x)),[x0,y0]=P(a.s[i]),[x1,y1]=P(a.s[i+1]);
    const seen=Math.round(a.n*f);n+=seen;return{n,xy:[x0+(x1-x0)*(x-i),y0+(y1-y0)*(x-i)],act:'Riding the '+a.r+' to '+a.t}}
   const[x0,y0]=P(a.s[0]),[x1,y1]=P(a.s[a.s.length-1]);return{n,xy:[x0+(x1-x0)*f,y0+(y1-y0)*f],act:'Running to '+a.t}}
  n+=a.n;pos=a.s[a.s.length-1];act=t>A[A.length-1].b?'Finished at '+A[A.length-1].t:'Waiting at '+a.t}
 return{n,xy:P(pos),act}}
function trail(A,t,color,wid){for(const a of A){if(a.a>t)break;const pts=a.s.map(P);let m=pts.length;
  if(t<a.b&&a.k==='r'){m=Math.max(1,Math.ceil((t-a.a)/(a.b-a.a)*(pts.length-1))+1)}
  g.strokeStyle=a.k==='r'?(color||COL[a.r]||'#888'):css('--dim');g.lineWidth=wid;g.setLineDash(a.k==='w'?[3,4]:[]);
  g.beginPath();pts.slice(0,a.k==='w'&&t<a.b?1:m).forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));
  if(a.k==='w'&&t>=a.b)g.lineTo(...pts[pts.length-1]);g.stroke()}g.setLineDash([])}
let T=8700;
function draw(){g.clearRect(0,0,W,H);g.fillStyle=css('--line');for(const k of ids){const[x,y]=P(k);g.fillRect(x-1.2,y-1.2,2.4,2.4)}
 g.globalAlpha=.55;trail(RUN.slow,T,css('--slow'),2);g.globalAlpha=1;trail(RUN.fast,T,null,3);
 const s=state(RUN.slow,T),f=state(RUN.fast,T);
 for(const[o,c,r]of[[s,css('--slow'),6],[f,css('--fast'),7]]){g.fillStyle=c;g.beginPath();g.arc(o.xy[0],o.xy[1],r,0,7);g.fill();g.strokeStyle=css('--bg');g.lineWidth=2;g.stroke()}
 document.getElementById('clk').textContent=(T>=86400?'+1 ':'')+hm(T);
 document.getElementById('fs').textContent=f.n;document.getElementById('ss').textContent=s.n;
 document.getElementById('fa').textContent=f.act;document.getElementById('sa').textContent=s.act;
 document.getElementById('scrub').value=T}
const scrub=document.getElementById('scrub'),play=document.getElementById('play'),spd=document.getElementById('spd');
let on=false,last=0;
function tick(ts){if(!on)return;const dt=last?(ts-last)/1000:0;last=ts;T=Math.min(+scrub.max,T+dt*(+spd.value));draw();if(T>=+scrub.max){on=false;play.textContent='Replay'}else requestAnimationFrame(tick)}
play.onclick=()=>{if(T>=+scrub.max)T=+scrub.min;on=!on;play.textContent=on?'Pause':'Play';last=0;if(on)requestAnimationFrame(tick)};
scrub.oninput=()=>{T=+scrub.value;draw()};
document.getElementById('back').onclick=()=>{T=Math.max(+scrub.min,T-3600);draw()};
document.getElementById('fwd').onclick=()=>{T=Math.min(+scrub.max,T+3600);draw()};
const ro=new ResizeObserver(()=>{fit();draw();drawLead()});ro.observe(map);
// lead chart
const lead=document.getElementById('lead'),lg=lead.getContext('2d');
function times(A){const out=[];let n=0;for(const a of A){for(let i=0;i<a.n;i++)out.push(a.a+(a.b-a.a)*(i+1)/a.n);n+=a.n}return out}
const tf=times(RUN.fast),ts=times(RUN.slow),pts=tf.map((t,i)=>[t,((ts[i]??ts[ts.length-1])-t)/60]);
function drawLead(){const r=lead.getBoundingClientRect(),dp=devicePixelRatio||1,w=r.width,h=r.height;lead.width=w*dp;lead.height=h*dp;lg.setTransform(dp,0,0,dp,0,0);
 const L=40,B=24,x0=8700,x1=85000,ymax=140,X=t=>L+(t-x0)/(x1-x0)*(w-L-10),Y=v=>h-B-v/ymax*(h-B-10);
 lg.clearRect(0,0,w,h);lg.font='13px Inter,sans-serif';lg.fillStyle=css('--dim');lg.strokeStyle=css('--line');
 for(const v of[0,30,60,90,120]){lg.beginPath();lg.moveTo(L,Y(v));lg.lineTo(w-10,Y(v));lg.stroke();lg.fillText(v+'m',4,Y(v)+4)}
 for(let t=3*3600;t<=24*3600;t+=3*3600){lg.fillText(hm(t),X(t)-16,h-6)}
 lg.strokeStyle=css('--fast');lg.lineWidth=2.5;lg.beginPath();pts.forEach(([t,v],i)=>i?lg.lineTo(X(t),Y(Math.max(0,v))):lg.moveTo(X(t),Y(Math.max(0,v))));lg.stroke();
 const xb=X(20.8*3600);lg.fillStyle=css('--mo');lg.fillRect(xb-1,10,2,h-B-10);lg.fillText('Bronx 6',xb+5,22)}
// decisive timelines
const t0=20*3600,t1=26*3600,pc=t=>((Math.min(t1,Math.max(t0,t))-t0)/(t1-t0)*100).toFixed(2);
document.getElementById('tls').innerHTML=[['fast','Fast runner'],['slow','7 mph runner']].map(([k,lab])=>{
 const bars=RUN[k].filter(a=>a.b>t0&&a.a<t1&&a.k==='r').map(a=>`<i style="left:${pc(a.a)}%;width:${(pc(a.b)-pc(a.a)).toFixed(2)}%;background:${esc(COL[a.r]||'#888')}" title="${esc(a.r+' '+a.f+' to '+a.t+', '+hm(a.a)+'–'+hm(a.b)+', +'+a.n)}"></i>`).join('');
 return `<div class="lab">${lab}</div><div class="tl">${bars}<em style="left:${pc(84901)}%"></em></div>`}).join('');
// runs table
const sw={};for(const a of RUN.slow)if(a.k==='w')sw[a.f+'|'+a.t]=a.b-a.a;
document.getElementById('runs').innerHTML=RUN.fast.filter(a=>a.k==='w'&&a.b-a.a>90).sort((x,y)=>(y.b-y.a)-(x.b-x.a)).map(a=>{const s=sw[a.f+'|'+a.t];
 return `<tr><td>${esc(a.f)}</td><td>${esc(a.t)}</td><td class="n">${ms(a.b-a.a)}</td><td class="n">${s?ms(s):'not in plan'}</td></tr>`}).join('');
}
