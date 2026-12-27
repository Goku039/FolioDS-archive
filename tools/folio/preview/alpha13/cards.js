// Local sample illustrations. The same scene is used for the label and its small banner icon.
const cardColors=['#f13639','#762cc5','#167766','#ff6b17','#172774'];
function surface(w,h=w){
 const a=document.createElement('canvas');a.width=w;a.height=h;return a.getContext('2d')
}
function scenery(id){
 const c=surface(80,58),ink='#17213b',sun='#ffda42',snow='#fff9da';
 const b=(x,y,w,h,col)=>fill(c,x,y,w,h,col);
 const disc=(x,y,r,col)=>{for(let j=-r;j<=r;j++){const n=Math.round(Math.sqrt(r*r-j*j));b(x-n,y+j,2*n+1,1,col)}};
 const star=(x,y,color)=>{b(x-1,y,3,1,color);b(x,y-1,1,3,color)};
 function sprite(rows,pal,x,y,z=2){
  for(const [j,line] of rows.entries())for(const [i,key] of [...line].entries())if(pal[key])b(x+i*z,y+j*z,z,z,pal[key])
 }
 const red='#ed3440';
 if(id===0||id===3){
  const dusk=id===3;
  b(0,0,80,58,ramp(c,0,30,dusk?'#582497':'#007ad7',dusk?'#ff9d37':'#8bfaff'));
  disc(39,21,12,sun);disc(39,21,10,'#fff6ae');
  for(let x=0;x<80;x++){
   const h=Math.round(6*Math.sin(x*.15)+3*Math.cos(x*.34));
   b(x,25+h,1,10,dusk?'#553586':'#3586b5');
   b(x,28+h,1,14,dusk?'#331c62':'#82c539')
  }
  for(let y=0;y<28;y++){
   let w=9+y*2;
   b(40-w,30+y,w*2,1,(y%10<5)?red:'white');w=Math.round(w*.84);
   b(40-w,30+y,w*2,1,dusk?'#353258':'#505779');
   if(y%12<8)b(39,30+y,2,1,'white')
  }
  const car=['....kkkkkkkk....','...krrrrryyrk...','..krkbbbbbbkrk..','..kkbwwbbbbkkk..','.krkkkkkkkkkrrk.','krrrrrrrrrrryyrk','kwwwrrrrrrrrwwwk','kyyykkkkkkkkyyyk','kkrrkggggggkrrkk','kkkkyyyyyyyykkkk','kkk..........kkk'];
  const ride=(x,y,r,z)=>sprite(car,{r,k:ink,w:snow,y:sun,b:'#61ddff',g:'#788093'},x,y,z);
  if(dusk){ride(42,25,'#5cfaff',2);ride(5,34,'#ff5727',2)}
  else{
   for(let y=0;y<8;y++)for(let x=0;x<3;x++)for(let dx of [0,68])b(dx+4*x,4*y+8,4,4,(x+y)%2?ink:snow);
   ride(16,21,red,3)
  }
 }else if(id===1){
  b(0,0,80,58,ramp(c,0,58,'#4f179d','#fa68af'));
  for(let i=0;i<18;i++){
   const x=i*29%80,y=i*13%55;
   b(x,y,10,10,ink);b(x+1,y+1,8,8,[sun,'#26d9b7','#61a0ff'][i%3]);b(x+2,y+2,6,2,'#ffffff99')
  }
  for(let side of [22,58]){disc(side,34,9,ink);disc(side,34,7,'#ff924a');disc(side,34,4,'#a9482c')}
  disc(40,31,19,ink);disc(40,31,17,'#84381d');
  for(let x of [33,47])disc(x,30,9,'#ffcf79');
  disc(40,40,12,'#ffcf79');
  for(let x of [33,47]){disc(x,30,4,ink);b(x-2,28,3,3,'white')}
  b(37,36,6,2,ink);b(34,40,12,3,ink);b(36,43,8,3,ink);b(38,43,4,2,red);
  for(let x of [14,64])star(x,20,'white')
 }else if(id===2){
  b(0,0,80,58,ramp(c,0,49,'#076793','#7affc3'));disc(40,30,18,'#fffea3');
  for(let x=0;x<80;x++){
   let h=35+Math.round(7*Math.sin(x*.14));
   b(x,h,1,30,'#449864');b(x,h+4,1,30,'#185857')
  }
  for(let x of [4,15,63,73])for(let i=0;i<15;i++)b(x-i,19+(x%11)+i*2,1+2*i,2,'#104345');
  for(let i=0;i<7;i++)star(12+i*9,18+(i*7)%20,snow);
  sprite(['.........k..','........kwk.','.......kwbk.','......kwbk..','.....kwbk...','.kk.kwbk....','.kykwbk.....','..kybk......','..kryk......','.krkkyk.....','kyk..kk.....','.k..........'],{k:ink,y:sun,w:snow,b:'#7ae5ff',r:red},22,18,3)
 }else{
  b(0,0,80,58,ramp(c,0,55,'#11114b','#773093'));
  for(let i=0;i<46;i++)b(i*37%79,(i*i*3)%57,1,1,'white');
  for(let x of [12,34,69])star(x,18+x%16,'white');
  disc(40,33,19,ink);disc(40,33,17,'#e98225');disc(38,31,15,sun);
  disc(31,25,4,'#ffef8b');disc(42,29,3,'#ee9f27');disc(32,40,3,'#ffae22');
  for(let i=0;i<80;i++){
   const t=i*Math.PI*2/80,x=Math.round(36*Math.cos(t)),y=Math.round(7*Math.sin(t)-x*.25);
   if(i<=40||Math.abs(x)>17)b(39+x,31+y,3,3,i<40?'#72ffff':'#40adff')
  }
 }
 return c.canvas
}
const scenes=cardColors.map((_,i)=>scenery(i));
const localArt=new Map(),labels=new Map();
const gameCode=id=>localArt.get(id)?.code||['BKRT','MPLG','PQLT','SRAC','YPLT'][id]||'FDS1';
function gameIcon(c,id,x,y,size){
 const entry=localArt.get(id),src=(gamePrefs.get(id)?.bottom&&coverFor(id,'bottom'))||entry?.icon||entry?.picture||scenes[id];
 if(!src)return art(c,'nds',x,y,size);
 const s=Math.min(src.width,src.height);
 fill(c,x,y,size,size,'#333');fill(c,x+1,y+1,size-2,size-2,'white');
 c.drawImage(src,Math.floor((src.width-s)/2),Math.floor((src.height-s)/2),s,s,x+2,y+2,size-4,size-4)
}
function cardFace(id){
 if(labels.has(id))return labels.get(id);
 const c=surface(384,416);
 set(c);
 const b=(x,y,w,h,col)=>fill(c,x,y,w,h,col);
 // Injection-moulded case, lock notch, recessed label and orientation arrow.
 for(let y=0;y<104;y++){
  const x=Math.max(0,8-y),r=y>=7&&y<16?92:96;
  b(x,y,r-x,1,'#13151b');if(y>0&&y<103)b(x+1,y,r-x-2,1,y<2?'#858893':y>100?'#23252a':'#47494e');
  if(y>1&&y<101)b(x+2,y,r-x-4,1,y<4?'#63666d':'#383b41')
 }
 b(6,9,84,81,'#202127');b(7,10,82,79,'#91939b');
 b(8,11,80,77,'#fff');text(c,'Nintendo DS',48,16,70,12,'#101018');
 const entry=localArt.get(id),picture=coverFor(id,'top');
 if(picture){
  const s=Math.min(80/picture.width,58/picture.height),w=Math.round(picture.width*s),h=Math.round(picture.height*s);
  b(8,22,80,58,'#1b2232');c.imageSmoothingEnabled=true;c.drawImage(picture,48-w/2,51-h/2,w,h);c.imageSmoothingEnabled=false
 }else if(scenes[id]){
  c.drawImage(scenes[id],8,22);
  const t=['BANANA KART','PUZZLE LEAGUE','PEEL QUEST','SPLIT RACERS','YELLOW PLANET'][id];
  b(8,22,80,13,cardColors[id]);b(8,35,80,1,'white');
  text(c,t,48,29,76,13,'#1e1e32');text(c,t,48,28,76,13,'#fff')
 }else{
  b(8,22,80,58,accent());b(8,22,80,58,ramp(c,22,58,'#fff6','#0004'));
  gameIcon(c,id,32,25,32);wrap(c,names[id],48,68,74,2,11,'white','center')
 }
 text(c,'NTR-'+gameCode(id),48,84,72,9);
 for(let j=0;j<5;j++){b(43+j,93+j,10-j*2,1,'#191b20');b(43+j,94+j,10-j*2,1,'#73757b')}
 if(labels.size>=24)labels.delete(labels.keys().next().value);
 labels.set(id,c.canvas);return c.canvas
}
function deckIcon(x,y){
 for(let i=2;i>=0;i--){
  let a=x+5*i,t=y-3*i;
  fill(D,a,t,23,26,'#1a1d24');fill(D,a+1,t+1,21,24,'#505056');
  fill(D,a+3,t+3,17,18,'white');fill(D,a+4,t+6,15,13,[accent(),'#6b8c58','#a54c38'][i]);
  if(!i){fill(D,a+7,t+7,9,5,'white');fill(D,a+7,t+13,9,5,'white');fill(D,a+3,t+19,17,2,'white');fill(D,a+1,t+21,21,4,'#505056');fill(D,a+10,t+22,3,1,'#aaa')}
 }
}
