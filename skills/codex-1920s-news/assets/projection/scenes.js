function workbench(t) {
  desktop(t);
  for (let i = 1; i >= 0; i--) {
    const slip = progress(t, 3.9 + i * .35, 4.8 + i * .35);
    local(C - 40 + i * 112 + (i ? 1 : -1) * slip * 485, 492, (i ? 1 : -1) * (.1 + slip * .32), 1, () => {
      paper(-371, -343, 742, 686);
      for (let j = 0; j < 9; j++) line(-293, -214 + 60*j, 293, -214 + 60*j, lead, 2);
    });
  }
  local(C, 461 + 770 * (1-rampIn(t, 0, .7)), -.038, 1, () => {
    paper(-420, -326, 840, 652);
    block('FIELD NOTES', 0, -226, 32, ink, 8);
    line(-340, -168, 340, -168);
    type('Lantern Bot', 0, -71, 92);
    block('01    /    02', 0, 34, 34);
    stamp('少填两次表', 0, 181, 412, -.05, progress(t, 4, 4.32));
  });
}

function showcase(t) {
  stage(t);
  type('纸模小车', C, 186, 76, light, 'Serif', 15);
  line(100, 734, GW - 100, 734, light, 3);
  const x = lerp(-510, C, progress(t, 0, 1.55)) + t * 25;
  local(x, 640 + Math.sin(t*10)*3, 0, 1, () => {
    c.fillStyle = light;
    c.beginPath();
    c.moveTo(-377, 0);
    for (const pt of [[-377,-153],[-232,-186],[-151,-303],[113,-303],[220,-173],[383,-126],[397,0]]) c.lineTo(...pt);
    c.fill();
    box(-137,-277,119,102,ink);
    box(4,-277,110,102,ink);
    line(-232,-163,212,-163,ink,5);
    line(115,-302,218,-171,ink,4);
    for (const h of [-228,232]) {
      local(h, 6, x/86, 1, () => {
        circle(0,0,86,ink,light,6);
        circle(0,0,58,light);
        for(let j=0;j<6;j++){ c.rotate(TAU/6); line(0,0,0,58,ink,5); }
        circle(0,0,14,ink);
      });
    }
  });
}
const scenes = {workbench, showcase};
