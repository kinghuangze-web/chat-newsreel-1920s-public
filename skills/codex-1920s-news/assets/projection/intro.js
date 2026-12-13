function intro(t){
  box(0,0,GW,GH,'#161513');
  const on=.25+.75*rampIn(t,0,.4);
  sunburst(c,C,460,t*.12,on);
  beams(c,t,on,0);
  globe(c,C,395,lerp(66,206,rampIn(t,.04,.84)),t*1.42,on);
  decoTitle(c,.31,t,edition.title,edition.subtitle,715,115);
  fade(rampIn(t,.79,1.12),()=>{
    block(edition.date,C,902,29,light,6);
    for(const s of [-1,1]){
      diamond(C+s*237,902,6);
      for(let j=0;j<3;j++)line(C+s*258,895+j*7,C+s*(417-j*34),895+j*7,light,1.6);
    }
  });
}
