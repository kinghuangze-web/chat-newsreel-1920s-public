const prev=mk(GW,GH),next=mk(GW,GH);
const output=mk(GW,GH),Y=output.getContext('2d');
for (const s of TL.secs) {
  if(!Object.hasOwn(scenes,s.id) || typeof scenes[s.id]!=='function') throw Error('Missing scene '+s.id);
  if(!['cut','wipe','blinds','roller','iris','sweep'].includes(s.transition)) throw Error('Invalid transition '+s.id);
}
function paintScene(scene,t,target){
  c.save();
  c.setTransform(1,0,0,1,0,0);
  c.clearRect(0,0,GW,GH);
  if(!scene)intro(t);
  else scenes[scene.id](Math.max(0,t-scene.t0));
  c.restore();
  const motion=scene?.footage===true;
  const f=Math.floor(t*24);
  filmLook(c,f,motion?.82:.46);
  c.save();c.globalAlpha=.043;
  c.drawImage(grain,Math.floor(hash(f)*120),Math.floor(hash(44*f)*132),500,338,0,0,GW,GH);
  c.restore();
  const x=motion?(hash(f*.231)-.5)*2.65:0;
  const y=motion?(hash(f*1.02)-.5)*3.43:0;
  const exposure=1+(hash(f*19)-.5)*(motion?.052:.025)+.013*Math.sin(t*17);
  const dest=target.getContext('2d');
  dest.save();dest.filter='grayscale(1) brightness('+exposure.toFixed(3)+')';
  dest.drawImage(B,-3+x,-3+y,GW+6,GH+6);dest.restore();
}
function transition(kind,u){
  Y.drawImage(prev,0,0);
  const q=easeIO(u);
  if(kind==='wipe'||kind==='sweep'){
    const x=lerp(-330,GW+330,q);
    Y.save();
    if(kind==='sweep'){Y.translate(GW,0);Y.scale(-1,1)}
    Y.beginPath();Y.moveTo(-400,0);Y.lineTo(x+310,0);Y.lineTo(x-310,GH);Y.lineTo(-400,GH);
    Y.closePath();Y.clip();
    if(kind==='sweep'){Y.translate(GW,0);Y.scale(-1,1)}
    Y.drawImage(next,0,0);Y.restore();
    Y.save();
    if(kind==='sweep'){Y.translate(GW,0);Y.scale(-1,1)}
    Y.strokeStyle=light;Y.lineWidth=6;Y.beginPath();Y.moveTo(x+310,0);Y.lineTo(x-310,GH);Y.stroke();Y.restore();
  }else if(kind==='blinds'){
    Y.fillStyle='#050505';Y.fillRect(0,0,GW,GH);
    for(let i=0;i<12;i++){
      const a=progress(u,i*.025,.725+i*.025);
      const k=Math.max(.003,Math.abs(Math.cos(Math.PI*a)));
      const h=GH/12,y=i*h;
      Y.drawImage(a<.5?prev:next,0,y,GW,h,0,y+h*(1-k)/2,GW,k*h);
    }
  }else if(kind==='roller'){
    const y=Math.floor(GH*q);
    Y.drawImage(prev,0,y);Y.drawImage(next,0,y-GH);
    Y.fillStyle='#100f0e';Y.fillRect(0,y-11,GW,22);
  }else{
    Y.save();Y.beginPath();Y.arc(C,450,1030*q,0,TAU);
    Y.clip();Y.drawImage(next,0,0);Y.restore();
    Y.beginPath();Y.arc(C,450,1030*q,0,TAU);
    Y.strokeStyle='#151411';Y.lineWidth=12;Y.stroke();
  }
}
function subtitles(t){
  const q=TL.cues.find(cue=>t>=cue.t0-.014&&t<cue.t1-.014);
  const g=X.createLinearGradient(0,890,0,1030);
  g.addColorStop(0,'#09090900');g.addColorStop(.36,'#090909ef');g.addColorStop(1,'#090909');
  X.fillStyle=g;X.fillRect(GX,890,GW,190);
  if(!q)return;
  const rows=q.display_lines||[q.text];
  if(rows.length>2)throw Error('Too many subtitle rows: '+q.id);
  let size=rows.length===2?36:46;
  do{
    X.font='600 '+size+'px Sans';
    if(rows.every(s=>X.measureText(s).width<=GW-100))break;
    size--;
  }while(size>=28);
  if(size<28)throw Error('Reflow subtitle '+q.id);
  X.textBaseline='middle';X.textAlign='center';X.fillStyle='#fafafa';
  for(const [i,str]of rows.entries()){
    const y=rows.length===2?958+i*52:982;
    X.fillText(str,960,y);boxes.push(textBounds(X,q.id,str,960,y));
  }
}
function render(t){
  t=clamp(t,0,TL.dur-1/24);
  boxes=[];hostRect=null;
  const k=TL.secs.findIndex(s=>t>=s.t0&&t<s.t1);
  const scene=TL.secs[k];
  currentScene=scene?.id||'intro';
  const boundary=TL.secs.findIndex((s,i)=>i>0&&s.transition!=='cut'&&t>=s.t0-.19&&t<s.t0+.29);
  if(boundary>0){
    const cut=TL.secs[boundary];
    paintScene(TL.secs[boundary-1],Math.min(t,cut.t0-1/24),prev);
    paintScene(cut,t,next);
    transition(cut.transition,seg(t,cut.t0-.19,cut.t0+.29));
  }else{
    paintScene(scene,t,output);
  }
  X.fillStyle='black';X.fillRect(0,0,W,H);
  X.save();X.beginPath();X.roundRect(GX,0,GW,GH,26);X.clip();
  X.drawImage(output,GX,0);
  if(t<TL.intro+.29&&t>TL.intro-.26){
    const r=t<TL.intro?1020*(1-progress(t,TL.intro-.26,TL.intro)):1020*rampIn(t,TL.intro,TL.intro+.29);
    irisMask(X,{x:GX,y:0,width:GW,height:GH},r,960,451);
  }
  if(t>=TL.intro){
    c.clearRect(0,0,GW,GH);
    if(typeof cameo==='function')hostRect=cameo(t,c)??null;
    if(hostRect)X.drawImage(B,GX,0);
    subtitles(t);
  }
  if(t>TL.dur-.25){
    const r=1030*(1-progress(t,TL.dur-.25,TL.dur-1/24));
    irisMask(X,{x:GX,y:0,width:GW,height:GH},r,960,472);
  }
  X.restore();
}
window.render=render;
window.sample=t=>{render(t);return{t,scene:currentScene,boxes,host:hostRect}};
render(0);
window.READY=true;
if(location.protocol==='file:' || location.search==='?play'){
  const start=performance.now();
  function play(now){
    render(((now-start)/1000)%TL.dur);
    requestAnimationFrame(play);
  }
  requestAnimationFrame(play);
}
