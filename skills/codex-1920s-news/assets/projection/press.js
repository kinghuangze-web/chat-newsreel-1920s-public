const GH=1080, C=GW/2, ink='#211f1d', light='#efece0', lead='#77736a';
const mk=(w,h)=>Object.assign(document.createElement('canvas'),{width:w,height:h});
const back=(u,s=1.4)=>1+(s+1)*(u-1)**3+s*(u-1)**2;
const progress=(t,a,b)=>easeIO(seg(t,a,b));
const rampIn=(t,a,b)=>ease(seg(t,a,b));
async function loadFrames(paths){
  return Promise.all(paths.map(async path=>{
    const im=new Image();im.src=path;await im.decode();return im;
  }));
}
const stock=paperTex(1540,1120,'#e3dfd4',217,.045);
const desk=paperTex(1540,1120,'#353431',96,.14);
const grain=mk(640,480),gc=grain.getContext('2d');
const noise=gc.createImageData(640,480);
for(let i=0;i<noise.data.length;i+=4){
  noise.data[i]=noise.data[i+1]=noise.data[i+2]=hash(i*.052)*255;
  noise.data[i+3]=255;
}
gc.putImageData(noise,0,0);
function local(x,y,rot,zoom,draw){
  c.save();c.translate(x,y);c.rotate(rot);c.scale(zoom,zoom);draw();c.restore();
}
function fade(a,fn){
  if(a<=0)return;
  c.save();c.globalAlpha*=clamp(a);fn();c.restore();
}
function box(x,y,w,h,color,r=0){
  c.fillStyle=color;c.beginPath();c.roundRect(x,y,w,h,r);c.fill();
}
function outline(x,y,w,h,color=ink,lw=2,r=0){
  c.strokeStyle=color;c.lineWidth=lw;c.beginPath();c.roundRect(x,y,w,h,r);c.stroke();
}
function line(x,y,X,Y,color=ink,w=2){
  c.strokeStyle=color;c.lineWidth=w;c.beginPath();c.moveTo(x,y);c.lineTo(X,Y);c.stroke();
}
function circle(x,y,r,color,stroke=null,width=1){
  c.beginPath();c.arc(x,y,r,0,TAU);
  if(color){c.fillStyle=color;c.fill()}
  if(stroke){c.strokeStyle=stroke;c.lineWidth=width;c.stroke()}
}
function type(str,x,y,size,color=ink,font='Serif',spacing=0,weight=800){
  c.save();c.font=weight+' '+size+'px '+font;c.textBaseline='middle';c.textAlign='center';
  c.letterSpacing=spacing+'px';c.fillStyle=color;c.fillText(str,x+spacing/2,y);c.restore();
}
function block(str,x,y,size,color=ink,spacing=4){
  type(str,x,y,size,color,'Oswald',spacing,600);
}
function stack(str,x,y,size,color=light){
  [...str].forEach((a,i)=>type(a,x,y+i*(size+17),size,color));
}
function diamond(x,y,r,color=light){
  local(x,y,Math.PI/4,1,()=>box(-r,-r,r*2,r*2,color));
}
function paper(x,y,w,h,border=true){
  c.save();c.shadowColor='#0009';c.shadowOffsetX=6;c.shadowOffsetY=15;c.shadowBlur=19;
  c.drawImage(stock,0,0,w,h,x,y,w,h);c.restore();
  if(border){
    outline(x+14,y+14,w-28,h-28,ink,3);
    outline(x+22,y+22,w-44,h-44,ink,1);
  }
}
function metal(x,w){
  const g=c.createLinearGradient(x,0,x+w,0);
  ['#363633','#e7e4d9','#8b8a82','#e9e6d9','#494944'].forEach((v,i)=>g.addColorStop([0,.15,.55,.84,1][i],v));
  return g;
}
function star(x,y,r,color){
  local(x,y,0,1,()=>{
    for(let i=0;i<4;i++){
      c.rotate(Math.PI/4);line(-r,0,r,0,color,i%2?r/15:r/7);
    }
  });
}
function desktop(t){
  c.drawImage(desk,-10,-20);
  fade(.25,()=>{
    for(let i=0;i<22;i++){
      const y=i*58-80;
      line(0,y,GW,y+90,'#090907',2);
      line(0,y+2,GW,y+92,'#a39c8c',1);
    }
  });
  const pool=c.createRadialGradient(625+Math.sin(t*.4)*110,450,60,C,530,900);
  pool.addColorStop(0,'#ddd6c549');pool.addColorStop(1,'#00000087');
  box(0,0,GW,GH,pool);
}
function stage(t){
  box(0,0,GW,GH,'#141412');
  sunburst(c,C,462,t*.045,.78);
  beams(c,t,.38,0);
  for(const s of [-1,1]){
    local(C+685*s,480,0,1,()=>{
      for(let i=0;i<4;i++)line(-s*i*8,-405+i*23,-s*i*8,410-i*23,'#aea99b',i===0?3:1);
      for(const y of [-425,420])diamond(0,y,7);
    });
  }
}
function stamp(text,x,y,w,angle,u){
  if(u<=0)return;
  fade(Math.min(1,u*3),()=>local(x,y,angle,1+.85*(1-u)**4,()=>{
    outline(-w/2,-52,w,104,ink,7,8);
    outline(-w/2+9,-43,w-18,86,ink,2,4);
    type(text,0,0,55,ink,'Serif',6,900);
    fade(.48,()=>{
      for(let i=0;i<160;i++)box((hash(i*2)-.5)*w,(hash(i*4.1)-.5)*107,hash(i+21)*5,1.5,light);
    });
  }));
}
function reel(x,y,r,t){
  local(x,y,t*1.16,1,()=>{
    circle(0,0,r,metal(-r,r*2),ink,6);
    circle(0,0,r-10,null,ink,3);
    for(let i=0;i<7;i++){
      c.rotate(TAU/7);
      circle(0,-r*.64,r*.225,'#191918','#d5cebe',3);
      circle(0,-r*.64,r*.198,null,'#59564d',2);
      circle(0,-r*.33,4,ink);
    }
    circle(0,0,r*.2,ink,light,3);circle(0,0,r*.11,metal(-13,26));box(-4,-5,8,10,ink);
  });
}
function showFilm(frames,t,cx,cy,w,h){
  const im=frames[clamp(Math.floor(t*24),0,frames.length-1)];
  local(cx,cy,0,1,()=>{
    const scale=Math.min(w/im.width,h/im.height);
    w=im.width*scale;h=im.height*scale;
    box(-w/2-39,-h/2-8,w+78,h+16,'#0a0a09');
    c.drawImage(im,-w/2,-h/2,w,h);
    for(const s of [-1,1]){
      for(let j=0;j<Math.floor((h-30)/51);j++){
        box(s*(w/2+20)-9,-h/2+6+j*51+(t*196)%51,18,23,'#d4d0c2',3);
      }
    }
    outline(-w/2-39,-h/2-9,w+78,h+18,'#a9a597',2);
  });
}
function graphite(pts,u,w=5){
  if(u<=0)return;
  c.save();c.strokeStyle='#393630';c.lineWidth=w;c.lineJoin='round';c.lineCap='round';
  c.beginPath();c.moveTo(...pts[0]);
  for(let i=1;i<Math.ceil(pts.length*u);i++)c.lineTo(...pts[i]);
  c.stroke();c.restore();
}
