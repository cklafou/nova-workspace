// @nova: Draw Observatory's original planetary horizon, dust lanes and stellar plates without network assets.
function paintSky(canvas) {
 if(!canvas)return;
 const c=canvas.getContext('2d'),W=1600,H=650;
 canvas.width=W;canvas.height=H;
 let seed=761;
 const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
 const noise=Float32Array.from({length:256*256},rand),at=(x,y)=>noise[(x&255)+((y&255)<<8)];
 function n(x,y){
  const a=Math.floor(x),b=Math.floor(y);
  let u=x-a,v=y-b;u*=u*(3-2*u);v*=v*(3-2*v);
  return (at(a,b)*(1-u)+at(a+1,b)*u)*(1-v)+(at(a,b+1)*(1-u)+at(a+1,b+1)*u)*v
 }
 function clouds(x,y){
  return .51*n(x,y)+.25*n(x*2.15,y*2.15)+.14*n(x*4.54,y*4.54)+.065*n(x*9,y*9)+.035*n(x*19,y*19)
 }
 const img=c.createImageData(W,H),d=img.data;
 const planet=[1178,1192,805],sx=1095,sy=379;
 for(let y=0,i=0;y<H;y++)for(let x=0;x<W;x++,i+=4){
  let a=clouds(x/205,y/155),b=clouds(x/79+a*2.3,y/66+a*2),dust=clouds(x/39,y/30);
  const dist=(y-780+.5*x+130*(a-.5)+62*(b-.5)),cloud=Math.exp(-Math.abs(dist)/128);
  let den=cloud*(.25+1.6*a)*Math.pow(b+.12,2.15)*(.42+dust),cool=Math.max(0,Math.min(1,(x-930)/620));
  const radial=Math.hypot(x-sx,(y-sy)*1.55),bloom=1/(1+radial*radial/61000),grain=(rand()-.5)*6;
  let r=10+grain+den*(130-77*cool)+88*bloom+13*a,
      g=10+grain+den*(92+55*cool)+55*bloom+9*a,
      z=28+grain+den*(236-38*cool)+154*bloom+23*a;
  const alt=Math.hypot(x-planet[0],y-planet[1])-planet[2];
  if(alt<0){
   const k=Math.exp(alt/42),j=Math.exp(alt/4),t=-Math.sqrt(-alt)*14;
   const striations=clouds(x/100,t/27+x*.0003+a*3);
   const relief=clouds(x/49+striations,t/15+striations*2);
   const high=Math.max(0,(striations*.64+relief*.36-.34))*Math.exp(alt/130);
   const val=(.22+bloom)*(.8+relief);
   r=9+grain*.5+val*(k*78+j*93+high*70);
   g=10+grain*.5+val*(k*55+j*98+high*55);
   z=26+grain*.5+val*(k*142+j*152+high*147);
  }else{
   const edge=(Math.exp(-alt/32)*.6+Math.exp(-alt/5)*.83)*(.29+bloom);
   r+=edge*130;g+=edge*157;z+=edge*210
  }
  d[i]=r;d[i+1]=g;d[i+2]=z;d[i+3]=255
 }
 c.putImageData(img,0,0);
 function glow(x,y,s,tint){
  const fill=c.createRadialGradient(x,y,0,x,y,s);
  tint.forEach(([pt,v])=>fill.addColorStop(pt,v));
  c.fillStyle=fill;c.fillRect(x-s,y-s,s*2,s*2)
 }
 function shine(x,y,size,bright){
  c.save();c.translate(x,y);c.fillStyle=bright?'#fffde6':'#dbf9ff';c.beginPath();
  c.moveTo(0,-size);c.quadraticCurveTo(.5,.1,size*.7,0);c.quadraticCurveTo(.8,.3,0,size);
  c.quadraticCurveTo(-.5,0,-size*.7,0);c.quadraticCurveTo(-.7,-.4,0,-size);c.fill();c.restore()
 }
 c.globalCompositeOperation='lighter';
 for(let i=0;i<4700;i++){
  const x=rand()*W,y=rand()*H;
  if(Math.hypot(x-planet[0],y-planet[1])<planet[2]+3)continue;
  let s=.26+Math.pow(rand(),9)*1.5;
  c.globalAlpha=.18+rand()*.73;
  c.fillStyle=rand()>.32?'#c2ceff':'#ffe7bf';c.beginPath();c.arc(x,y,s*.75,0,7);c.fill();
  if(s>1.52)glow(x,y,6,[[0,'#91bfff80'],[1,'#5e69ff00']])
 }
 c.globalAlpha=1;
 [[1414,108,17],[922,135,12],[819,283,9],[1513,290,11],[1091,62,8],[690,158,13],[1163,264,20],[994,287,9]].forEach(p=>shine(...p));
 glow(sx,sy,233,[[0,'#ffdec5'],[.08,'#ffbb93af'],[.35,'#ef93674c'],[1,'#a8295800']]);
 glow(sx,sy,66,[[0,'#ffffff'],[.2,'#fff8e0'],[.54,'#ffd1a694'],[1,'#ffc26e00']]);
 c.save();c.translate(sx,sy);c.scale(1,.024);glow(0,0,398,[[0,'#fffffc'],[.35,'#ffc095a2'],[1,'#feaa9400']]);c.restore();shine(sx,sy,88,true);
 c.globalCompositeOperation='source-over';
 // A small crescent moon with a separate shadowed surface.
 const mx=1314,my=194,rad=68;
 glow(mx,my,135,[[0,'#b3ccff64'],[1,'#c597ff00']]);
 const moon=c.getImageData(mx-rad,my-rad,2*rad,2*rad);
 for(let x=-rad;x<rad;x++)for(let y=-rad;y<rad;y++){
  const u=x/rad,v=y/rad,d2=u*u+v*v;if(d2>1)continue;
  const w=Math.sqrt(1-d2),light=Math.max(0,-u*.75+v*.59-w*.55);
  const lum=light*(.65+clouds(x/13,y/16)*.72)+Math.pow(1-w,3)*(.16+.43*light);
  const i=((y+rad)*2*rad+x+rad)*4;
  moon.data[i]=28+lum*222;moon.data[i+1]=24+lum*200;moon.data[i+2]=58+lum*222;
 }
 c.putImageData(moon,mx-rad,my-rad);
 c.lineWidth=1.1;
 for(const [r,stroke] of [[356,'#dbd5ff51'],[371,'#d5d8ff39'],[509,'#a7c9ff38']]){
  c.beginPath();c.setLineDash(r===371?[2,10]:[]);c.strokeStyle=stroke;c.arc(sx,sy,r,3.3,6.5);c.stroke()
 }
 c.setLineDash([]); c.strokeStyle='#cde9ff7a';
 for(let n=0;n<64;n++){
  const a=Math.PI+(n/64)*Math.PI;c.beginPath();c.moveTo(sx+356*Math.cos(a),sy+356*Math.sin(a));const r=n%4?361:369;c.lineTo(sx+r*Math.cos(a),sy+r*Math.sin(a));c.stroke()
 }
 for(const [x,y] of [[922,135],[1414,108],[1163,264]]){
  c.strokeStyle='#c9fcff99';c.beginPath();c.arc(x,y,13,0,7);c.stroke()
 }
}
function plateObs(i){
 const ink=['#78f0dc','#ccb1ff','#ffc391'][i];
 const art=[
 '<path d="M0 76H106C167 76 162 25 206 25H320M106 76H320" stroke-dasharray="4 6"/><path d="M0 76H106C167 76 162 113 206 113H320" stroke-width="2"/><circle cx="107" cy="76" r="18"/><circle cx="107" cy="76" r="6" fill="currentColor"/><circle cx="236" cy="113" r="4" fill="currentColor"/><path d="M228 18l14 14m0-14-14 14"/>',
 '<g transform="translate(154 73) rotate(-25)"><ellipse rx="116" ry="32"/><ellipse rx="133" ry="40" stroke-dasharray="2 6"/><ellipse rx="91" ry="40" transform="rotate(79)"/><circle r="54" stroke-opacity=".65"/><circle r="26" fill="#8664be"/><circle cx="110" cy="-11" r="6" fill="#ead8ff"/><circle cx="-92" cy="19" r="4" fill="currentColor"/></g>',
 '<g transform="translate(153 68)"><path d="M-164 0H167m-167-65V89" opacity=".4"/><circle r="51"/><circle r="64" stroke-dasharray="2 6"/><path d="M0-52A52 52 0 0 0 0 52Z" fill="currentColor" opacity=".26"/><path d="M0-35V0L26 13" stroke-width="2.5"/><circle cy="-51" r="5" fill="currentColor"/><circle r="3" fill="#fff"/><circle cx="-104" r="8"/><circle cx="105" r="8"/></g>'
 ][i];
 return '<svg class="obsPlate" style="color:'+ink+'" viewBox="0 0 320 145" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.2">'+art+'</svg>'
}
