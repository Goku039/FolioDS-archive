// Design units are DS dots. This renderer is also used to bake the handheld theme.
function wordmark(c,layer){
 c.save();
 c.fillStyle='#101010';
 const path=s=>c.fill(new Path2D(s),'evenodd');
 if(layer==='word'){
  c.translate(25,64);
  const N='M0 15V0H2.8L13 10.2V0H16V15H13L3 5V15Z';
  for(let x of [0,27,81]){c.save();c.translate(x,0);path(N);c.restore()}
  fill(c,20,0,3,15,'#101010');
  path('M46 0H61V2.8H55V15H52V2.8H46ZM63 0H78V2.8H66V6H75V8.6H66V12.2H78V15H63ZM100 0H110Q117 0 117 7.5T110 15H100ZM103 2.8V12.2H110Q114 12.2 114 7.5T110 2.8Z')
 }else if(layer==='ds'){
  path('M166 64H181C196 64 205 69 205 79.5S196 95 181 95H166ZM175 68V91H181C190 91 195 87 195 79.5S190 68 181 68ZM231 70C221 67 215 68 215 71C215 75 235 77 235 86C235 94 224 97 206 93V88C216 92 225 92 225 88C225 83 206 82 206 72C206 65 216 62 231 65Z')
 }else{
  const grey='#929292';
  c.strokeStyle=grey;c.lineWidth=2.6;c.beginPath();c.roundRect(68.5,139.6,119,25.4,13);c.stroke();
  c.fillStyle=grey;c.font='900 19px "Liberation Sans",sans-serif';c.textAlign='left';c.textBaseline='alphabetic';
  const w=c.measureText('Nintendo').width;
  c.save();c.translate(79,159);c.scale(94/w,1);c.lineWidth=.57;c.strokeText('Nintendo',0,0);c.fillText('Nintendo',0,0);c.restore();
  c.font='bold 11px sans-serif';c.fillText('®',173,152)
 }
 c.restore()
}
function screenOutline(c,x,y,w,h,color){
 c.save();c.strokeStyle=color;c.lineWidth=w/6;c.beginPath();
 c.roundRect(x-w*5/12,y-h/2+w/12,w*5/6,h-w/6,w/7);c.stroke();c.restore()
}
function safety(c,prompt){
 c.save();
 // Use a narrow grid of explicit strokes, including the warning and URL.
 const letters={
 A:[14,17,17,31,17,17,17],B:[30,17,17,30,17,17,30],C:[15,16,16,16,16,16,15],
 D:[30,17,17,17,17,17,30],E:[31,16,16,30,16,16,31],F:[31,16,16,30,16,16,16],
 G:[15,16,16,23,17,17,15],H:[17,17,17,31,17,17,17],I:[1,1,1,1,1,1,1],
 K:[17,18,20,24,20,18,17],L:[16,16,16,16,16,16,31],M:[17,27,21,21,17,17,17],
 N:[17,25,25,21,19,19,17],O:[14,17,17,17,17,17,14],P:[30,17,17,30,16,16,16],
 R:[30,17,17,30,20,18,17],S:[15,16,16,14,1,1,30],T:[31,4,4,4,4,4,4],
 U:[17,17,17,17,17,17,14],V:[17,17,17,17,10,10,4],W:[17,17,17,21,21,27,17],
 X:[17,17,10,4,10,17,17],Y:[17,17,10,4,4,4,4],'.':[0,0,0,0,0,0,1],'-':[0,0,0,15,0,0,0]
 };
 function line(s,x,y,w,h,bold=false){
  let width=a=>a===' '?4:a==='I'||a==='.'?2:6,units=0;
  for(let a of s)units+=width(a);
  let k=w/(units-1),l=h/7;
  for(let a of s){
   if(a!==' ')letters[a].forEach((m,j)=>{
    let n=width(a)-1;
    for(let i=0;i<n;i++)if(m&(1<<(n-1-i)))fill(c,x+k*i,y+j*l,k+(bold?.69:.12),l+.09,bold?'#151515':'#282828')
   });
   x+=k*width(a)
  }
 }
 function type(label,y,w,color){
  c.save();c.font='14px BIOS, monospace';c.fillStyle=color;c.textAlign='center';c.textBaseline='middle';
  c.translate(128,y);c.scale(w/c.measureText(label).width,1.12);c.fillText(label,0,0);c.restore()
 }
 if(prompt)type('Touch the Touch Screen to continue.',173,184,'#777');
 else{
  c.fillStyle='#ffda17';c.lineJoin='round';c.lineWidth=1.2;c.strokeStyle='#181818';
  let p=new Path2D('M26 27 L32 14 L39 27Z');c.fill(p);c.stroke(p);
  fill(c,31.5,18,1.75,4.5,'#171717');fill(c,31.5,23.6,1.75,1.6,'#171717');
  line('WARNING - HEALTH AND SAFETY',42,15,188,11,true);
  for(let [s,y,w] of [['BEFORE PLAYING, READ THE HEALTH',43.5,160],['AND SAFETY PRECAUTIONS BOOKLET',61.5,160],
    ['FOR IMPORTANT INFORMATION',79.5,130],['ABOUT YOUR HEALTH AND SAFETY.',97.5,154],
    ['TO GET AN EXTRA COPY FOR YOUR REGION, GO ONLINE AT',126.5,224]]){
   letters[',']=[0,0,0,0,0,2,4];line(s,128-w/2,y,w,y>120?7:9)
  }
  type('www.nintendo.com/healthsafety/',149,166,'#7774cc')
 }
 c.restore()
}
function bootFrame(){
 const t=elapsed(),r=(start,len)=>clamp((t-start)/len);
 if(t>=1015&&!bootSound){bootSound=true;cue('boot',true)}
 for(const c of [U,D]){set(c);fill(c,0,0,256,192,'#fafafa')}
 U.save();
 for(const [id,delay] of [['word',470],['ds',520],['seal',520]]){
  U.globalAlpha=r(delay,id==='word'?145:270);wordmark(U,id)
 }
 U.globalAlpha=r(490,320);
 for(const sign of [-1,1]){
  screenOutline(U,153.5,79.5+sign*(8+42*(1-r(520,225))),18,15,sign===1?'#999':'#111');
  for(let j=0;j<3;j++){
   const u=r(735+j*85,1180),travel=(1-(1-u)**3),w=18+22*Math.sin(Math.min(1,u*3.5)*Math.PI);
   U.save();U.globalAlpha=u>0?.64*(1-u)**1.75:0;
   screenOutline(U,153.5+sign*(j-1)*45*travel,79.5+sign*(8+55*travel),w,w*.82,'#666');U.restore()
  }
 }
 U.restore();
 if(!firstBoot){
  D.save();D.globalAlpha=r(445,140);safety(D,false);
  if(t>=2310&&(t<2850||(t-2850)%1050<660)){D.globalAlpha=1;safety(D,true)}
  D.restore()
 }
 if(firstBoot&&t>=2850)beginSetup()
}
// The eight root icons and their children are made of integer masks, not texture crops.
function badge(c,name,x,y,size=48){
 plate(c,x,y,size,size);
 c.save();c.translate(x,y);c.scale(size/48,size/48);
 let group=categories.indexOf(name);
 if(group<0)group=pages.findIndex(l=>l.some(r=>r[0]===name));
 const face=['#ce186a','#174cca','#0ca426','#c59b04'][group]||'#464646';
 fill(c,4,4,40,40,face);
 for(let j=4;j<44;j+=2){fill(c,j,4,1,40,'#0000000d');fill(c,4,j,40,1,'#ffffff14')}
 c.translate(4,4);c.scale(2,2);
 const b=(x,y,w=1,h=1,v='#fff')=>fill(c,x,y,w,h,v);
 function frame(x,y,w,h){b(x,y,w);b(x,y+h-1,w);b(x,y,1,h);b(x+w-1,y,1,h)}
 function line(x,y,u,v,w=1){let n=Math.max(Math.abs(x-u),Math.abs(y-v));for(let i=0;i<=n;i++)b(x+Math.round((u-x)*i/n),y+Math.round((v-y)*i/n),w,w)}
 function disk(x,y,r,inside){for(let j=-r;j<=r;j++)for(let i=-r;i<=r;i++)if(i*i+j*j<=r*r+r/2)b(x+i,y+j,1,1,inside)}
 function clock(x,y,r){disk(x,y,r);b(x,y-r+1,1,r,face);b(x,y,Math.ceil(r*.7),1,face)}
 function calendar(x,y,w,h){frame(x,y,w,h);b(x,y+3,w);for(let j=4;j<h;j+=2)for(let i=2;i<w-1;i+=2)b(x+i,y+j)}
 switch(name){
 case 'Options':
  for(let [j,row] of ['0011100','0001110','1000111','1100111','1111111','0111111','0011111'].entries())for(let i=0;i<7;i++)if(row[i]==='1')b(2+i,2+j);
  line(7,8,15,16,2);line(8,7,16,15,2);b(16,16,2,2);break;
 case 'Clock':calendar(7,3,12,11);disk(7,12,7,face);clock(7,12,5);break;
 case 'User':
  b(7,2,6);b(6,3);b(13,3);b(5,4,1,5);b(14,4,1,5);b(6,9);b(13,9);
  line(6,10,2,13);line(13,10,17,13);b(2,13,1,6);b(17,13,1,6);b(2,18,16);break;
 case 'Touch Screen':frame(6,6,8,8);b(9,1,2,18);b(1,9,18,2);break;
 case 'Start-up':b(10,3,7);b(16,3,1,14);b(10,16,7);b(2,9,11,2);line(8,5,12,9,2);line(8,13,12,9,2);break;
 case 'Language':
  disk(10,10,8);disk(10,10,7,face);b(2,10,17);b(4,6,13);b(4,14,13);b(6,6,1,9);b(14,6,1,9);
  for(let i=0;i<4;i++){b(7+i,5-i);b(13-i,5-i);b(7+i,15+i);b(13-i,15+i)}break;
 case 'Screens':case 'GBA Mode':
  frame(5,5,10,10);frame(6,6,8,8);b(2,7,3,7);b(15,7,3,7);b(1,8,1,4);b(18,8,1,4);b(3,9,1,3,face);b(2,10,3,1,face);b(16,11,1,1,face);b(17,9,1,1,face);break;
 case 'Alarm':clock(10,10,6);line(2,6,6,2,2);line(13,2,17,6,2);b(4,16,2,2);b(15,16,2,2);break;
 case 'Time':clock(10,10,8);break;
 case 'Date':calendar(2,3,16,14);b(15,13,3,4,face);line(13,16,17,12);break;
 case 'User Name':case 'Message': {
  // The profile and speech point toward each other on the two green tiles.
  let flipped=name==='Message';
  if(flipped){c.translate(20,0);c.scale(-1,1)}
  b(0,3,3);b(3,4);b(4,5,1,5);b(3,10);line(3,11,6,13);b(6,14,1,6);
  b(7,5,12,4);for(let i=8;i<19;i+=3)b(i,6,2,2,face);
  b(7,9,2);b(6,10);
  if(flipped){b(7,2,12,3);for(let i=8;i<19;i+=3)b(i,3,2,1,face)}
  break;
 }
 case 'Color':for(let i=0;i<4;i++)for(let j=0;j<4;j++)b(3+i*4,3+j*4,3,3);break;
 case 'Birthday':frame(4,12,12,5);b(2,17,16);for(let i=0;i<3;i++){b(6+4*i,8,1,4);b(5+4*i,5,3,2);b(6+4*i,4)}break;

 case 'Settings':case 'Folio DS':frame(2,2,16,8);frame(1,10,18,8);b(6,4,8,5);b(6,12,8,5);b(2,14,3);b(3,13,1,3);b(15,15);b(16,13);break;
 }
 c.restore()
}
function languageIntro(){
 grid(U,true);
 ['Select the language to use.','Wähle die gewünschte Sprache.','Sélectionnez la langue à utiliser.',
 'Selecciona el idioma que quieras.','Seleziona la lingua del sistema.'].forEach((t,i)=>text(U,t,128,14+i*32,234,14));
 japanese(U,52,169,'使用する言語を選択してください。');
 fill(U,0,168+14,256,10,ramp(U,182,10,'#fff',accent()))
}
function japanese(c,x,y,t){
 c.save();c.fillStyle='#222';c.textAlign='center';c.textBaseline='middle';c.font='10px "Noto Sans CJK JP","Yu Gothic","Meiryo",sans-serif';
 c.fillText(t,x+(t.length>4?76:22),y+6,t.length>4?200:42);c.restore()
}
