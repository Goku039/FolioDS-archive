// A 256 x 192 coordinate system for each screen. The shell sends 640 x 480 input.
(()=>{
const U=upper,D=lower, base={reset,draw,press,touch,go,openPage,install,clockFace};
const two=n=>String(n).padStart(2,'0'), clamp=n=>Math.max(0,Math.min(1,n));
const colors=['#62849b','#b84b00','#f31217','#f386fc','#ff9100','#f2c400','#9bdf00','#00c900','#009c3b','#00a993','#00aeef','#0058ed','#070992','#8d10ca','#d518dc','#f91b85'];
const langs=['English','Deutsch','Français','Español','Italiano','日本語'];
const categories=['Options','Clock','User','Touch Screen'];
const pages=[
 [['Language',32,72],['Start-up',32,24],['Screens',80,72]],
 [['Alarm',80,72],['Date',80,24],['Time',128,72]],
 [['User Name',128,72],['Color',128,24],['Birthday',80,72],['Message',176,72]]
];
const guide=['User Name','Color','Date','Time','Birthday'];
const desc={
 Options:'Change other settings.',Clock:'Change date, time, and alarm settings.',User:'Enter user information.',
 'GBA Mode':'Select the screen you would like to use when starting GBA Mode.',Language:'Select the language to use.', 'Start-up':'Choose a start-up mode.', Screens:'Adjust the top and bottom screens.',
 'Folio DS':'Emulators, Wi-Fi, power, saves and recovery.', Alarm:'Set the time for the alarm.',Date:"Enter today’s date.",Time:'Enter the current time.',
 'User Name':'Enter your nickname.',Color:'Select your favorite color.',Birthday:'Enter your birthday.',Message:'Enter your personal message.',
 'Touch Screen':'Touch the center of the red square with the stylus.',Settings:'Change system settings here. Select the setting you’d like to change.'
};
const homes=[[32,24,192,48],[32,72,96,48],[128,72,96,48],[32,120,192,48],[4,169,24,22],[116,169,24,22],[228,169,24,22]];
const targets=[[31,31],[223,159],[127,95],[16,48],[240,48],[16,144],[240,144]];
let verified=new Set(),firstVisit=true;
let classicLayout=true;
let lastMiddle=1;
let prefs,scene,edit,step,child,focus,draft,field,kbd,dialog,enterTime,anim,frameID;
let bootSound,firstBoot,fromHome,lastSecond,selection,prior,slide,typed,keyset,keys,cal;
let libraryRows,recents,setupCopy;
const now=()=>new Date(Date.now()+prefs.offset);
const accent=()=>colors[scene==='edit'&&edit==='Color'?focus:prefs.color];
const elapsed=()=>performance.now()-enterTime;
const set=c=>{c.setTransform(4,0,0,4,0,0);c.imageSmoothingEnabled=false;c.globalAlpha=1};
const fill=(c,x,y,w,h,col)=>rect(c,x,y,w,h,col);
function ramp(c,y,h,a,b){let g=c.createLinearGradient(0,y,0,y+h);g.addColorStop(0,a);g.addColorStop(1,b);return g}
function text(c,t,x,y,w=240,s=14,col='#202020',a='center'){label(c,String(t),x,y,s,w,col,a)}
function wrap(c,t,x,y,w,lines=2,s=14,col='white',align='left'){
 let rows=[];
 do{
  rows=[];font(c,s);let l='';
  for(const word of t.split(/\s+/)){if(l&&c.measureText(l+' '+word).width>w){rows.push(l);l=''}l+=(l?' ':'')+word}
  rows.push(l); if(rows.length<=lines||s<=10)break;s--
 }while(true);
 rows.slice(0,lines).forEach((l,i)=>text(c,l,x,y+(i-(Math.min(rows.length,lines)-1)/2)*(s-1),w,s,col,align))
}
function ref(c,id,x,y,w,h,dx,dy,dw=w,dh=h,top=false){
 const im=photos[typeof id==='number'?'ref'+id+'_0':id],scale=im.height/384;
 c.drawImage(im,(im.width-256*scale)/2+x*scale,(y+(top?0:192))*scale,w*scale,h*scale,dx,dy,dw,dh)
}
function grid(c,dense=false){
 set(c);fill(c,0,0,256,192,'#f8f8f8');
 for(let y=0;y<192;y+=2)fill(c,0,y,256,1,'#eee');
 let pitch=dense?16:48;
 for(let x=dense?0:32;x<=256;x+=pitch)fill(c,x,0,1,192,'#c7c7c7');
 for(let y=dense?0:24;y<192;y+=pitch){
  fill(c,0,y,256,1,'#c7c7c7');
  if(!dense)for(let x=32;x<256;x+=48)fill(c,x-1,y-1,3,3,'#a4a4a4')
 }
}
function bars(){
 const a=accent();
 for(let i of [0,1]){
  let y=i*168;fill(D,0,y,256,24,a);fill(D,0,y,256,24,ramp(D,y,24,i?'#ffffff00':'#ffffffa8',i?'#ffffffa8':'#ffffff00'));
  fill(D,0,i?168:23,256,1,'#333')
 }
}
function plate(c,x,y,w,h,down=false){
 fill(c,x,y,w,h,'#555');fill(c,x+1,y+1,w-2,h-2,'white');
 fill(c,x+2,y+2,w-4,h-4,ramp(c,y,h,down?'#b3b3b3':'#fff',down?'#fff':'#ccc'));
 fill(c,x+1,y+h-2,w-2,1,'#aaa');fill(c,x+w-2,y+1,1,h-2,'#aaa')
}
function bracket(x,y,w,h,pad=0,c=D,color=accent()){
 x=Math.round(x)-pad;y=Math.round(y)-pad;w=Math.round(w)+2*pad;h=Math.round(h)+2*pad;
 let len=Math.min(9,Math.floor(Math.min(w,h)*.39));
 for(let i of [0,1])for(let j of [0,1]){
  const a=x+i*(w-3),b=y+j*(h-3);
  fill(c,x+i*(w-len)-1,b-1,len+2,5,'#fff');fill(c,a-1,y+j*(h-len)-1,5,len+2,'#fff');
  fill(c,x+i*(w-len),b,len,3,color);fill(c,a,y+j*(h-len),3,len,color)
 }
}
function cursor(x,y,w,h,pad=0){
 let next=[x,y,w,h];
 if(!selection||next.some((v,i)=>v!==selection[i])){prior=selection||next;selection=next;slide=performance.now()}
 let t=clamp((performance.now()-slide)/87);
 bracket(...next.map((v,i)=>prior[i]+(v-prior[i])*t),pad)
}
// @controls
function badge(c,name,x,y,size=48){
 plate(c,x,y,size,size);
 if(name==='GBA Mode')name='Screens';
 if(name==='Settings')return ref(c,0,4,148,40,40,x+4,y+4,size-8,size-8,true);
 if(name==='Folio DS')return art(c,'nds',x+5,y+5,size-10);
 let parent=categories.indexOf(name);
 if(parent>=0)return ref(c,0,36+48*parent,124,40,40,x+4,y+4,size-8,size-8);
 for(let [i,list] of pages.entries())for(let [n,s,t] of list)if(n===name)return ref(c,i+1,s+4,t+4,40,40,x+4,y+4,size-8,size-8);
}
function help(name,trail=[],copy=desc[name]){
 let y=144-16*trail.length;
 for(let [i,title] of [...trail,name].entries()){
  badge(U,title,0,y);fill(U,48,y,208,16,'#333');fill(U,48,y+1,208,15,ramp(U,y,16,'white','#bbb'));
  text(U,title,52,y+8,200,14,'#222','left');y+=16
 }
 fill(U,48,160,208,32,'white');fill(U,49,161,206,30,'#272727');
 wrap(U,copy,52,176,199)
}
function clock(){
 let d=now();base.clockFace(d);set(U);
 const day=d.getDate(),index=day-1+new Date(d.getFullYear(),d.getMonth(),1).getDay();
 const cx=128+index%7*16,cy=64+Math.floor(index/7)*16;
 fill(U,cx+.5,cy+.5,15,15,accent());fill(U,cx+2,cy+2,12,12,'#fff9');
 text(U,day,cx+8,cy+8,14,12,accent());

 // A long red seconds hand as on the original clock.
 const theta=d.getSeconds()*Math.PI/30;
 U.beginPath();U.moveTo(64,96);U.lineTo(64+40*Math.sin(theta),96-40*Math.cos(theta));U.strokeStyle='#ec2333';U.lineWidth=1.25;U.stroke();fill(U,62,94,4,4,'#555');
 fill(U,0,0,256,16,accent());fill(U,0,0,256,15,ramp(U,0,15,'#fff7','#fff0'));fill(U,0,15,256,1,'#333');
 let display=byKey.clock.at?d.getHours()%12||12:d.getHours();
 text(U,player,3,8,114,13,'white','left');
 text(U,two(display)+':'+two(d.getMinutes())+'  '+two(d.getMonth()+1)+'/'+two(d.getDate()),176,8,60,12,'white');
 U.drawImage(photos[current(byKey.wifi)==='Off'?'ds-topbar-wifi-offline':'ds-topbar-wifi'],127,0,16,16);
 U.drawImage(photos['ds-topbar-ds-original'],208,0,16,16);
 fill(U,226,1,12,12,'black');fill(U,227,2,10,10,'#eee');text(U,prefs.auto?'A':'M',232,7,9,12);
 U.drawImage(photos['ds-battery-user/level-08'],240,0,16,16);
 for(let x of [144,208,224,240])fill(U,x,0,1,15,'#0003')
}
// @home
function drawHome(){
 clock();grid(D);
 const row=['Nintendo DS','Favorites','Recent',displayName(recents[0])];
 for(let [i,[x,y,w,h]] of homes.slice(0,4).entries()){
  if(classicLayout&&i===3){
   plate(D,x+1,y+1,w-2,h-2);deckIcon(x+7,y+14);
   fill(D,x+46,y+3,1,h-6,'#aaa');
   text(D,'Game Library',x+119,y+16,132,17);
   text(D,allGames().length+' Nintendo DS games',x+119,y+32,132,13,'#535353');continue
  }
  if(classicLayout&&i>0){originalTile(i,x,y,w,h);continue}
  plate(D,x+1,y+1,w-2,h-2);
  if(classicLayout){
   gameIcon(D,recents[0],x+7,y+7,34);fill(D,x+46,y+3,1,h-6,'#aaa');
   text(D,displayName(recents[0]),x+119,y+17,130,15);
   text(D,'Last played',x+119,y+32,130,13,'#535353');continue
  }
  fill(D,x+46,y+3,1,h-6,'#aaa');fill(D,x+47,y+3,1,h-6,'#fff');
  art(D,['nds','fav','recent','cart'][i],x+8,y+8,32);
  if(i===3)text(D,'Resume',x+119,y+12,124,12,'#535353');
  text(D,row[i],x+(w+46)/2,y+(i===3?31:24),w-51,w===96?13:15)
 }
 for(let i of [4,5,6]){
  let [x,y]=homes[i];footerIcon(i,x,y)
 }
 if(prefs.ring)fill(D,247,171,4,4,accent());
 cursor(...homes[home]);
}
function settings(){
 const t=elapsed(),opening=anim==='launch',off=opening?1550:0;
 if(opening&&t<270){
  drawHome();D.globalAlpha=clamp(t/230);gridFade();D.globalAlpha=1;
  footerIcon(5,116,169-Math.round(128*clamp(t/270)));return
 }
 clock();grid(D);
 if(opening&&t<off){
  if(t>1000)for(let c of [U,D]){c.globalAlpha=clamp(Math.min((t-1000)/210,(1550-t)/210));fill(c,0,0,256,192,'black');c.globalAlpha=1}
  return
 }
 const spread=anim==='still'?1:clamp((t-off)/330),slideY=Math.round((1-spread)*48);
 const p=anim==='collapse'&&pages[group]?1-clamp(t/235):scene==='group'?clamp(t/235):0;
 U.save();U.translate(0,slideY+Math.round((1-p)*16));
 if(p>0)help(categories[group],['Settings']);else{U.translate(0,-16);help('Settings')}
 U.restore();
 if(spread<1){
  let h=Math.round(spread*24);fill(D,0,0,256,h,accent());fill(D,0,192-h,256,h,accent())
 }else{
  bars();footer(scene==='group'?'Go back':'Home','Select');
  if(scene==='main'){
   shoulder(false)
  }
 }
 D.globalAlpha=1-.82*p;
 for(let [i,n] of categories.entries()){
  if(i&&spread===0)continue;
  badge(D,n,32+Math.round(i*48*spread),120+slideY/2)
 }
 D.globalAlpha=1;
 if(p>0&&pages[group]){
  for(let [name,x,y] of pages[group])badge(D,name,Math.round(32+48*group+(x-32-48*group)*p),Math.round(120+(y-120)*p))
 }
 if(scene==='group'){let [,x,y]=pages[group][child];if(p===1)cursor(x,y,48,48)}
 else if(p===0)cursor(32+group*48,120+slideY/2,48,48)
}
function gridFade(){D.save();D.fillStyle=pattern;D.fillRect(0,0,256,192);D.restore()}
const paper=document.createElement('canvas');paper.width=1024;paper.height=768;grid(paper.getContext('2d'));
const pattern=D.createPattern(paper,'no-repeat');pattern.setTransform(new DOMMatrix().scale(.25));
const glyph=['111101101101111','010010010010010','111001111100111','111001111001111','101101111001001','111100111001111','111100111101111','111001001001001','111101111101111','111101111001111'];
function number(n,x,y,s,fg,edge,DrawTo=D){
 [...String(n)].forEach((d,i)=>{
  for(let j=0;j<15;j++)if(glyph[d][j]==='1'){
   let a=x+i*4*s+(j%3)*s,b=y+Math.floor(j/3)*s;
   if(edge)fill(DrawTo,a-1,b-1,s+2,s+2,edge)
  }
  for(let j=0;j<15;j++)if(glyph[d][j]==='1')fill(DrawTo,x+i*4*s+(j%3)*s,y+Math.floor(j/3)*s,s,s,fg)
 })
}

function progress(){
 grid(U,true);const d=now();
 const values=[player,'',two(d.getMonth()+1)+'/'+two(d.getDate())+'/'+d.getFullYear(),two(d.getHours())+':'+two(d.getMinutes()),prefs.birthday.map(two).join('/')];
 for(let i=0;i<5;i++){
  let x=16+48*i,y=22+i*16;
  if(i<step){
   for(let v=y+7;v<96;v+=2)fill(U,x+16,v,1,1,'#666');
   if(i===1)fill(U,x+12,y-4,9,9,accent());else text(U,values[i],x+16,y,60,12,accent());
   U.globalAlpha=.16
  }
  plate(U,x,96,32,32);number(i+1,x+10,102,4,'#fff','#555',U);
  if(i<4)for(let j=0;j<5;j++)fill(U,x+37+3*(2-Math.abs(j-2)),105+j*3,3,3,'#444');
  U.globalAlpha=1;
 }
 if(step<5){
  for(let j=0;j<16;j++){let dx=Math.floor(j/2);fill(U,31+48*step-dx,128+j,2*dx+2,1,'#666');if(j>1)fill(U,32+48*step-dx,128+j,2*dx,1,'white')}
  help(edit)
 }
}
function palette(){
 fill(D,16,32,145,129,'#888');fill(D,17,33,143,127,'white');
 for(let i=0;i<16;i++){
  const x=32+32*(i%4),y=40+32*Math.floor(i/4);
  fill(D,x,y,16,16,colors[i]);
  if(focus===i){D.strokeStyle='#444';D.lineWidth=1;D.setLineDash([2,1]);D.strokeRect(x-3.5,y-3.5,23,23);D.setLineDash([])}
 }
 fill(D,176,64,65,81,'#888');fill(D,177,65,63,79,'white');
 text(D,'Choose Color',208,73,60,12);fill(D,192,96,32,32,accent())
}
const fields=()=>edit==='Date'?[[16,48,'Month'],[80,48,'Day'],[144,96,'Year']]:[[64,48,edit==='Birthday'?'Month':'Hour'],[144,48,edit==='Birthday'?'Day':'Minute']];
function stepper(x,w){
  for(let j=0;j<2;j++){
   let y=32+80*j;plate(D,x,y,w,32);
   for(let k=-4;k<=4;k++)fill(D,x+w/2-1.5+k*3,y+(j?20:8)+(j?-3:3)*Math.abs(k),3,3,'#454545')
  }
}
function digits(){
 const tm=['Time','Alarm'].includes(edit);
 if(tm){fill(D,112,64,32,48,'#777');for(let y of [72,96])fill(D,123,y,10,9,'white')}
 for(let [i,[x,w,l]] of fields().entries()){
  stepper(x,w);
  fill(D,x,64,w,48,i===field?accent():'#777');
  let s=6,t=two(draft[i]);number(t,x+(w-(4*t.length-1)*s)/2,73,s,'white');
  text(D,l,x+w/2,152,w,14)
 }
 if(edit==='Alarm'){plate(D,6,74,48,28);text(D,draft[2]?'On':'Off',30,88,45,14);if(field===2)cursor(6,74,48,28)}
}
function keyRows(){
 const layouts=[['1234567890-=','qwertyuiop','asdfghjkl','zxcvbnm,./'],['!@#$%^&*()_+','QWERTYUIOP','ASDFGHJKL','ZXCVBNM<>?'],['1234567890?!','àáâäæçèéêë','ìíîïñòóôö','ùúûüß¿¡.,:'],['!@#$%^&*()=_','~<>[]{}:;+','/|.,?!-~"','1234567890'],['♥★♪!?1234567','ABCDEFGHJK','LMNOPQRST','UVWXYZ.,!?']];
 keys=[];let add=(s,x,y,w=16)=>keys.push({s,x,y,w});
 for(let i=0;i<5;i++)add(['abc','ABC','é','@','♪'][i],16,64+i*16);
 layouts[keyset].forEach((r,i)=>[...r].forEach((s,j)=>add(s,[44,52,60,68][i]+16*j,64+16*i)));
 add('Erase',212,80,28);add('CAPS',41,96,19);add('SHIFT',41,112,27);
 add('SPACE',108,128,80);add('Cancel',40,144,100);add('Confirm',140,144,100)
}
function typePanel(){
 keyRows();let max=textLimit();
 for(let i=0;i<max;i++){
  let w=16,x=max===10?48+i*16:24+(i%13)*16;D.save();if(max===26)D.translate(0,i<13?-8:8);
  fill(D,x,32,w,16,'#525252');fill(D,x+1,32,w-2,16,i===typed.length&&(Date.now()%1000)<650?'#e86400':'#333');
  text(D,typed[i]||'',x+w/2,40,w,14,'white');D.restore()
 }
 fill(D,40,63,201,97,'#888');fill(D,41,64,199,95,'#fff');
 for(let [i,{s,x,y,w}] of keys.entries()){
  if(i<=4||y===144)plate(D,x,y,w,16,i===keyset);else fill(D,x,y,w-1,15,w>16?'#ccc':'#eee');
  text(D,s,x+w/2,y+8,w-1,w>16&&w<50||i<5?10:14);
  if(i===kbd){D.lineWidth=1;D.strokeStyle='#ee3434';D.strokeRect(x+.5,y+.5,w-1,15)}
 }
}
function editor(){
 grid(D,step>=0||edit==='Language');bars();
 if(step>=0){if(edit==='Language'){set(U);ref(U,5,0,0,256,192,0,0,256,192,true)}else progress()}
 else{clock();help(edit,fromHome?[]:group===3?['Settings']:['Settings',categories[group]])}
 if(edit==='Language'){
  langs.forEach((l,i)=>{let x=16+128*(i%2),y=32+48*Math.floor(i/2);plate(D,x,y,96,32);
   if(i===5)ref(D,5,170,136,43,15,x+26,y+8);else text(D,l,x+48,y+16,90,15);
   if(i===focus)cursor(x,y,96,32,3)
  });
  footer(step>=0?'':'Go back','OK')
 }else if(edit==='Start-up'){
  for(let i=0;i<2;i++){
   let y=32+64*i;
   D.globalAlpha=i===focus?1:.54;
   plate(D,16,y,224,64);fill(D,17,y+1,222,62,i===focus?accent():'#eee');fill(D,17,y+1,222,62,'#fffb');
   fill(D,16,y,224,17,'#444');fill(D,17,y+1,222,15,i===focus?accent():'#ddd');
   fill(D,17,y+1,222,15,ramp(D,y,16,'#fffe','#fff5'));
   text(D,i?'A  Auto Mode':'M  Manual Mode',128,y+9,200,14);
   let lines=i?['If a DS Card or a Game Pak is','inserted when you turn on the power, the','game will begin automatically.']:['The Main Menu will appear','automatically when you turn','the power on.'];
   lines.forEach((s,j)=>text(D,s,128,y+25+14*j,212,14));D.globalAlpha=1
  }
  cursor(16,32+64*focus,224,64,2);footer('Cancel')
 }else if(edit==='GBA Mode'){
  drawHandheld(focus);
  for(let i=0;i<2;i++){let y=48+i*64;plate(D,144,y,96,32);text(D,i?'Touch':'Top',192,y+9);text(D,'Screen',192,y+23)}
  cursor(144,48+focus*64,96,32,2);footer('Cancel')
 }else if(edit==='Touch Screen'){
  grid(D,true);bars();
  const point=i=>{
   let [x,y]=targets[i];
   for(let j=0;j<3;j++)fill(D,x-4+j*2,y-4+j*2,9-j*4,9-j*4,j===1?'white':verified.has(i)?'#119948':'#e21b1b')
  };
  if(cal<3){
   point(cal);fill(D,32,112,192,32,'white');text(D,'Press B to cancel.',128,128,180,14,'#777')
  }else{
   for(let i=3;i<7;i++)point(i);
   fill(D,32,48,192,96,'white');
   text(D,'Calibration complete. Touch the',128,91,187,14,'#666');
   text(D,'marks to test the calibration.',128,104,187,14,'#666');
   keyControl('X','Try again',144,4,110);
   footer('Cancel')
  }
 }else if(['Message','User Name'].includes(edit)){typePanel();footer('Erase','Input')}
 else{if(edit==='Color')palette();else digits();footer()}
}
function modal(){
 const {copy,choice,when}=dialog;
 const y=63+Math.round(115*(1-clamp((performance.now()-when)/160)));
 D.save();D.beginPath();D.rect(0,24,256,144);D.clip();
 for(let i=0;i<3;i++){
  const x=25+i*2,h=66-i*4,w=256-2*x,v=y+i*2;
  D.beginPath();D.moveTo(x+5,v);D.lineTo(x+w-5,v);D.lineTo(x+w,v+5);D.lineTo(x+w,v+h-5);D.lineTo(x+w-5,v+h);D.lineTo(x+5,v+h);D.lineTo(x,v+h-5);D.lineTo(x,v+5);D.closePath();
  D.fillStyle=['#111','#f47900','#242424'][i];D.fill()
 }
 for(let j=6;j<62;j+=2)fill(D,30,y+j,196,1,'#191919');
 wrap(D,copy,128,y+33,184,4,14,'white','center');
 if(choice!==undefined)for(let i of [0,1]){let x=32+i*112;plate(D,x,135,80,26);text(D,i?'Yes':'No',x+40,148);if(i===choice)bracket(x,135,80,26,1)}
 D.restore();
 if(choice!==undefined)footer('Go back','OK')
}
function bootFrame(){
 const t=elapsed(),n=Math.min(56,Math.floor(t/50));
 if(t>=1015&&!bootSound){bootSound=true;cue('boot',true)}
 for(let c of [U,D]){
  set(c);
  if(firstBoot&&c===D){fill(c,0,0,256,192,'#fcfcfc');continue}
  ref(c,t>=2850?4:'boot'+n,0,0,256,192,0,0,256,192,c===U)
 }
 if(firstBoot&&t>=2850){beginSetup();return}
 if(!firstBoot&&t>=2850&&((t-2850)%1050)>660)fill(D,0,161,256,31,'#fcfcfc')
}
// @cards
// @library
// @local-files
// The two reference-only wireless pages stay inside this tab.
let room=0,stroke=null,posts=[],inkDistance=0,lastInkSound=0;
// @download
const board=document.createElement('canvas');board.width=848;board.height=320;
const pen=board.getContext('2d');set(pen);
const localScene=()=>['rooms','download','sketch'].includes(scene);
function drawLocal(){
 if(scene==='download')return drawDownload();
 clock();grid(D,true);bars();
 const title='PictoChat';
 text(D,title,128,12,235,15,'white');
 if(scene==='rooms'){
  text(D,'Choose a chat room.',128,40,240,15);
  for(let i=0;i<4;i++){
   let x=22+i%2*110,y=56+Math.floor(i/2)*54;
   plate(D,x,y,102,46);text(D,'Room '+('ABCD'[i]),x+51,y+15,100,15);text(D,'0 / 16',x+51,y+31,98,13);
   if(i===room)cursor(x,y,102,46,1)
  }
  footer('Go back','Enter');return
 }
 grid(U,true);fill(U,0,0,256,16,accent());text(U,'Room '+('ABCD'[room])+'    /    '+player,128,8,244,14,'white');
 posts.forEach((canvas,i)=>{fill(U,21,19+i*86,214,82,'#777');fill(U,22,20+i*86,212,80,'white');U.drawImage(canvas,22,20+i*86,212,80)});
 text(D,'Draw a message.',128,40,224);
 fill(D,21,53,214,82,'#777');fill(D,22,54,212,80,'white');D.drawImage(board,22,54,212,80);
 keyControl('X','Clear',90,142,76,20,13);
 footer('Leave','Send')
}
function localInput(k){
 if(scene==='download')return downloadKey(k);
 if(k==='b'){cue('back');return scene==='sketch'?enter('rooms'):showHome()}
 if(scene==='rooms'){
  if(k==='a'){posts=[];pen.clearRect(0,0,212,80);cue('group');return enter('sketch')}
  room=(room+(['up','down'].includes(k)?2:k==='left'?3:1))%4;cue('scroll')
 }else if(scene==='sketch'&&['x','a'].includes(k)){
  if(k==='a'){let copy=board.cloneNode();copy.getContext('2d').drawImage(board,0,0);posts=[...posts.slice(-1),copy];cue('confirm')}else cue('back');
  pen.clearRect(0,0,212,80)
 }
 paint()
}
function localTouch(x,y){
 if(scene==='download')return downloadTap(x,y);
 if(y>=168)return localInput(x<128?'b':'a');
 if(scene==='rooms'&&y>=56&&y<164){room=Math.floor((y-56)/54)*2+Number(x>=128);return localInput('a')}
 if(scene==='sketch'&&x>=88&&x<168&&y>=140&&y<=165)return localInput('x')
}
function ink(e){
 const [a,b]=point(e),x=a/2.5-22,y=b/2.5-54;
 if(!stroke&&(x<0||x>=212||y<0||y>=80))return;
 if(!stroke){
  stroke=[x,y];inkDistance=0;lastInkSound=performance.now();cue('key')
 }else{
  // Count distance on the drawing surface, independent of event frequency.
  inkDistance+=Math.hypot(stroke[0]-x,stroke[1]-y);
  if(inkDistance>=16&&performance.now()-lastInkSound>=95&&x>=0&&x<212&&y>=0&&y<80){
   cue('scroll');inkDistance=0;lastInkSound=performance.now()
  }
 }
 pen.strokeStyle=accent();pen.lineWidth=2;pen.lineCap='round';pen.beginPath();pen.moveTo(...stroke);pen.lineTo(x+.01,y);pen.stroke();stroke=[x,y];paint()
}
screens[1].addEventListener('pointerdown',e=>{if(scene==='sketch'&&mode==='classic')ink(e)});
screens[1].onpointermove=e=>{if(stroke&&e.buttons&&mode==='classic'&&scene==='sketch')ink(e)};
for(let evt of ['pointerup','pointercancel'])screens[1].addEventListener(evt,()=>stroke=null);
for(let id of ['dsView','folioView'])$('#'+id).onclick=e=>{
 e.currentTarget.blur();classicLayout=id==='dsView';
 $('#dsView').setAttribute('aria-pressed',String(classicLayout));$('#folioView').setAttribute('aria-pressed',String(!classicLayout));
 jump('Home')
};
// @folio-settings
// @companion
// @setup
const hints={
 home:'Tap the lower screen or use the arrow keys. The small DS at the bottom opens Settings.',
 main:'Press R or tap Folio to slide to device settings. B returns Home.',
 group:'Choose an icon. Press B to return to the four categories.',
 boot:'Tap the lower screen or press Enter to continue.',
 library:'Swipe or use the arrows to change cartridges. Tap the title or press A to play. X opens game options, including the emulator.',
 edit:'Use the arrows to edit. Confirm with A or cancel with B.',
 intro:'Tap the lower screen or press Enter to begin setup.',
 finish:'Confirm to restart the preview with your new settings.'
};
function paint(){
 cancelAnimationFrame(frameID);
 if(turn&&drawTurn())return;
 if(!ready)return;
 if(isOsPage())return drawOsPage();
 if(mode!=='classic'){base.draw();$('#tip').textContent=mode==='keyboard'?'Use sample text only. Press Enter to finish.':'Select a row with the arrows, then use A or tap it again. L and R turn pages.';return}
 set(U);set(D);
 const currentScene=scene;
 if(scene==='companion')drawCompanion();
 if(scene==='home')drawHome();
 if(localScene())drawLocal();
 if(scene==='library')drawLibrary();
 if(scene==='boot')bootFrame();
 if(scene==='main'||scene==='group')settings();
 if(scene==='edit'){
  editor();
  if(elapsed()<155){
   // Reveal editor controls from the middle of the touch screen.
   const edge=72*(1-clamp(elapsed()/155));
   D.save();D.beginPath();D.rect(0,24,256,edge);D.rect(0,168-edge,256,edge);D.clip();gridFade();D.restore()
  }
 }
 if(scene==='deviceSetup')drawDeviceSetup();
 if(scene==='intro'){grid(U,true);grid(D,true);bars()}
 if(scene==='finish'){progress();grid(D,true);bars()}
 if(currentScene!==scene)return;
 if(dialog)modal();
 if(anim==='reveal'&&elapsed()<180)for(let c of [U,D]){c.globalAlpha=1-clamp(elapsed()/180);fill(c,0,0,256,192,'white');c.globalAlpha=1}
 let hint=hints[scene];
 if(scene==='companion')hint=companionShown?'Tap Game to return. L/R switch tabs in this preview. M opens the emulator menu.':'Tap the small page icon in the top-right corner of the lower screen. M opens the emulator menu.';
 if(scene==='deviceSetup')hint='Use the arrows or tap an option. Start skips an optional step. All services here are simulated.';
 if(localScene())hint='Offline demonstration. No wireless connections are made. Press B to leave.';
 if(scene==='download')hint='Update simulation only. No connection, download or card writes. B goes back.';
 if(scene==='sketch')hint='Draw on the white panel. X clears, A sends locally, and B leaves the room.';
 if(scene==='home'&&classicLayout)hint='Tap Game Library to browse your games. The top card opens your last game.';
 if(scene==='edit'){
  if(edit==='GBA Mode')hint='Display selection demonstration only. Folio is focused on Nintendo DS games.';
  if(isTyping())hint='Type on your keyboard or tap letters. Enter confirms. Use a sample nickname.';
  if(edit==='Language')hint='Select a language and confirm. This walkthrough uses English throughout.';
  if(edit==='Touch Screen')hint='Tap the red targets on the lower screen. This tests the preview only.';
 }
 if(scene==='boot'&&firstBoot)hint='First setup starts after the chime. Your profile stays in this tab.';
 if(dialog?.choice!==undefined)hint='Choose Yes or No, then press A. You can also tap either answer.';
 if($('#tip').textContent!==hint)$('#tip').textContent=hint;
 const n=scene==='companion'?'Companion':scene==='download'?'Updates':step>=0?'First setup':scene==='library'?'Library':scene==='home'?'Home':scene==='boot'?'': 'Settings';
 for(let b of document.querySelectorAll('nav button'))b.setAttribute('aria-current',String(b.textContent===n));
 $('#anbernic').setAttribute('aria-pressed','false');
 let msg=dialog?.copy||(scene==='companion'?companionName():'')||(scene==='download'?downloadLabel():'')||(scene==='library'?libraryLabel():'')||(scene==='home'&&classicLayout?[displayName(recents[0]),'PictoChat','DS Download Play','Game Library'][home]:null)||(scene==='deviceSetup'?setupLabel():'')||({main:categories[group],group:pages[group]?.[child]?.[0],edit,home:['Nintendo DS','Favorites','Recent','Resume','Brightness','Settings','Alarm'][home]})[scene]||scene;
 if($('#live').textContent!==msg)$('#live').textContent=msg;
 const t=elapsed();
 if((scene==='library'&&motion)||(scene==='download'&&(jobs[ota.page]||ota.page==='search'))||(scene==='boot'&&t<2900)||t<(anim==='launch'?1940:340)||performance.now()-slide<95||(dialog&&performance.now()-dialog.when<190))frameID=requestAnimationFrame(paint)
}
function stop(){
 turn=null;
 timers.forEach(clearTimeout);timers=[];dialog=null;$('#toast').replaceChildren()
}
function enter(name,animation=''){
 stop();scene=name;anim=animation;enterTime=performance.now();selection=null;mode='classic';paths.length=0;paint()
}
function showHome(){step=-1;fromHome=false;enter('home','reveal')}
function launchSettings(){folioIndex=0;home=5;step=-1;group=0;child=0;fromHome=false;cue('select',true);enter('main','launch')}
function startBoot(setup=false){
 step=-1;bootSound=false;firstBoot=setup;
 for(let s of Object.values(sounds))s.pause();
 // Pre-authorize the delayed chime on browsers that require a user gesture.
 let a=sounds.boot;a.muted=true;a.play().catch(()=>{});a.pause();a.muted=false;
 enter('boot')
}
function beginSetup(){
 if(deviceSetup?.inProgress)return showSetup(deviceSetup.index);
 setupCopy={prefs:{...prefs},player};step=0;fromHome=false;openEditor('Language')
}
function popup(copy,ok,no,delay=0){
 dialog={copy,ok,no,when:performance.now(),choice:no?1:undefined};paint();
 if(delay)timers.push(setTimeout(()=>{if(dialog?.ok===ok){dialog=null;ok()}},delay))
}
function answer(yes){
 const d=dialog;dialog=null;timers.forEach(clearTimeout);timers=[];
 if(!yes&&d.no){cue('back');d.no()}else d.ok()
}
function finish(){
 step=5;enter('finish');
 popup('Setup complete. Restart Folio DS now?',()=>{applySetup();cue('confirm');enter('finish');for(let c of [U,D])fill(c,0,0,256,192,'black');cancelAnimationFrame(frameID);timers.push(setTimeout(()=>startBoot(false),900))},()=>showSetup(4))
}
function openEditor(name){
 edit=name;field=0;cal=0;verified.clear();keyset=0;kbd=5;
 const d=now();
 focus=({Language:prefs.language,'GBA Mode':prefs.gba||0,Color:prefs.color,'Start-up':Number(prefs.auto)})[name]??0;
 typed=name==='User Name'?(step===0&&player==='Player'?'':player):prefs.message;
 draft=({Birthday:prefs.birthday,Date:[d.getMonth()+1,d.getDate(),d.getFullYear()],Alarm:prefs.alarm,Time:[d.getHours(),d.getMinutes()]})[name]?.slice();
 enter('edit')
}
function exitEditor(){
 if(fromHome)return showHome();
 if(step>=0){
  if(edit==='Language'){prefs=setupCopy.prefs;player=setupCopy.player;return showHome()}
  if(step===0)return openEditor('Language');
  return openEditor(guide[--step])
 }
 enter(group===3?'main':'group')
}
function commit(){
 if(edit==='Language'){
  return popup('Use '+langs[focus]+' as the language?',()=>{
   prefs.language=focus;cue('confirm');
   if(step<0)return exitEditor();
   enter('intro');popup('Before you begin, you must adjust system settings. Please touch the Touch Screen or press any button.',()=>{cue('continue');openEditor(guide[0])})
  },paint)
 }
 const d=now();
 if(edit==='User Name'){
  if(!typed.trim())return popup('Please enter a nickname.',paint);
  player=typed.trim()
 }
 if(edit==='GBA Mode')prefs.gba=focus;
 if(edit==='Message')prefs.message=typed;
 if(edit==='Start-up')prefs.auto=!!focus;
 if(edit==='Color')prefs.color=focus;
 if(edit==='Birthday')prefs.birthday=draft.slice();
 if(edit==='Date'){d.setFullYear(draft[2],draft[0]-1,draft[1]);prefs.offset=d-Date.now()}
 if(edit==='Time'){d.setHours(draft[0],draft[1],0,0);prefs.offset=d-Date.now()}
 if(edit==='Alarm'){prefs.alarm=draft.slice();prefs.ring=draft[2];prefs.lastAlarm=''}
 cue('confirm');
 popup(edit==='Touch Screen'?'Touch Screen test complete.':edit+' setting saved.',()=>{
  if(step<0)return exitEditor();
  if(++step===guide.length)return showSetup(0);
  openEditor(guide[step])
 },null,900)
}
function adjust(by){
 if(field===2&&edit==='Alarm')draft[2]=!draft[2];
 else if(edit==='Date'||edit==='Birthday'){
  const days=()=>new Date(draft[2]||2000,draft[0],0).getDate();
  const min=[1,1,2000][field],max=[12,days(),2099][field],v=draft[field]+by;
  draft[field]=v>max?min:v<min?max:v;
  draft[1]=Math.min(draft[1],days())
 }else{let max=field?60:24;draft[field]=(draft[field]+max+by)%max}
 cue(by>0?'up':'down');paint()
}
function isTyping(){return scene==='edit'&&['User Name','Message'].includes(edit)}
function textLimit(){return state()?.typing?.max??(edit==='Message'?26:10)}
function type(s){
 if(state()?.typing&&(s==='Confirm'||s==='Cancel'))return endOsText(s==='Confirm');
 if(s==='Confirm')return commit();
 if(s==='Cancel'){cue('back');return exitEditor()}
 if(s==='Erase')typed=typed.slice(0,-1);
 else if(s==='CAPS'||s==='SHIFT')keyset=keyset===1?0:1;
 else if(typed.length<textLimit())typed+=s==='SPACE'?' ':s;
 cue('key');paint()
}
function chooseKey(i){kbd=i;if(i<5){keyset=i;cue('scroll');paint()}else type(keys[i].s)}
function direction(list,i,k){
 let [x,y]=list[i],best=Infinity,next=i;
 for(let [j,[a,b]] of list.entries()){
  let diff=({left:x-a,right:a-x,up:y-b,down:b-y})[k],perp=Math.abs(k==='left'||k==='right'?y-b:x-a);
  if(diff<=0)continue;let cost=diff+perp*2;
  if(cost<best){best=cost;next=j}
 }
 return next
}
function editPress(k){
 if(k==='b'){
  if(isTyping()&&typed.length)return type('Erase');
  cue('back');return exitEditor()
 }
 if(edit==='Touch Screen'){
  if(cal>=3&&k==='a')return commit();
  if(k==='x'){cal=0;verified.clear();cue('back');paint()}return
 }
 if(isTyping()){
  if(k==='start')return commit();
  if(k==='a')return chooseKey(kbd);
  kbd=direction(keys.map(t=>[t.x+t.w/2,t.y]),kbd,k);cue('scroll');return paint()
 }
 if(k==='a'||k==='start')return commit();
 if(!['left','right','up','down'].includes(k))return;
 let by=k==='left'||k==='up'?-1:1,vertical=k==='up'||k==='down';
 if(draft){
  if(vertical)return adjust(-by);
  field=(field+draft.length+by)%draft.length
 }else{
  let count=edit==='Color'?16:edit==='Language'?6:2,cols=count===16?4:count===2?1:2;
  focus=(focus+count+by*(vertical?cols:1))%count
 }
 cue(edit==='Color'?'color':'scroll');paint()
}
function legacy(name,bind=false,sound){
 stop();paths.length=0;returnMode='classic';if(bind)bindSampleGame(emulatorFor(game));
 if(name==='This game')loadGameOptions();
 if(name==='Search')refreshGameSearch();
 base.openPage(name,sound)
}
function resume(){
 game=recents[0];if(companionEnabled(game))return previewCompanion(false);legacy('In-game menu',true)
}
function chooseHome(){
 if(classicLayout&&home<4){
  if(!home)return resume();
  if(home===3)return library(0);
  if(home===2)return startDownload();
  cue('group');room=0;return enter('rooms')
 }
 if(home<3)return library(home);
 if(home===3)return resume();
 if(home===4){
  let next=(data.Screens[1].at+2)%10;
  data.Screens[0].at=data.Screens[1].at=next;update();cue('up');paint();return toast('Brightness  '+current(data.Screens[1]))
 }
 if(home===5)return launchSettings();
 fromHome=true;cue('group');openEditor('Alarm')
}
function chooseCategory(){
 child=0;fromHome=false;cue('group');if(group===3)return openEditor('Touch Screen');enter('group','expand')
}
function chooseChild(){
 let name=pages[group][child][0];
 if(classicLayout&&name==='Screens'){cue('group');return openEditor('GBA Mode')}
 if(name==='Screens')return legacy(name,false,'group');
 cue('group');openEditor(name)
}
function input(k){
 settle();
 if(!ready)return;
 if(scene==='library'&&mode==='classic'&&motion?.effect==='in')return browse(k);
 if(isOsPage())return osKey(k);
 if(mode!=='classic')return base.press(k);
 $('#toast').replaceChildren();
 if(dialog){
  if(dialog.choice===undefined)return answer(true);
  if(k==='b'||k==='a'||k==='start')return answer(k!=='b'&&dialog.choice);
  dialog.choice=1-dialog.choice;cue('scroll');return paint()
 }
 if(scene==='boot'){
  if(firstBoot)return beginSetup();
  cue('continue',true);home=0;return prefs.auto?resumeAfterBoot():showHome()
 }
 if(scene==='deviceSetup')return setupKey(k);
 if(scene==='edit')return editPress(k);
 if(scene==='companion')return companionBtn(k);
 if(k==='m')return pauseMenu();
 if(scene==='library')return browse(k);
 if(localScene())return localInput(k);
 if(scene==='home'){
  if(k==='start')return launchSettings();
  if(k==='select')return legacy('Search');
  if(k==='a')return chooseHome();
  if(k==='l'||k==='r')return library(k==='l'?1:2);
  if(k==='b')return;
  const moves={
   down:[lastMiddle,3,3,5,4,5,6],up:[0,0,0,lastMiddle,3,3,3],
   left:[0,1,1,3,4,4,5],right:[0,2,2,3,5,6,6]
  };
  home=moves[k]?.[home]??home;if(home===1||home===2)lastMiddle=home
 }else if(scene==='main'){
  if(k==='b'||k==='start'){
   cue('back');
   return showHome()
  }
  if(k==='a')return chooseCategory();
  if(k==='r')return changeSettingsPage(true);
  if(!['left','right'].includes(k))return;
  anim='';group=(group+(['left','l'].includes(k)?3:1))%4
 }else if(scene==='group'){
  if(k==='b'){cue('collapse');return enter('main','collapse')}
  if(k==='a')return chooseChild();
  child=direction(pages[group].map(a=>a.slice(1)),child,k)
 }else return;
 cue('scroll');paint()
}
function resumeAfterBoot(){showHome();resume()}
function tap(px,py,swipe){
 settle();
 if(isOsPage())return osTap(px/2.5,py/2.5,swipe);
 if(mode!=='classic')return base.touch(px,py,swipe);
 let x=px/2.5,y=py/2.5;
 const hit=(a,b,w,h)=>x>=a&&y>=b&&x<a+w&&y<b+h;
 if(dialog){
  if(dialog.choice===undefined)return answer(true);
  if(y>=168)return input(x<128?'b':'a');
  if(y>=131)return answer(x>=128);
  return
 }
 if(scene==='deviceSetup')return setupTap(x,y);
 if(scene==='boot')return input('a');
 if(localScene())return localTouch(x,y);
 if(scene==='home'){
  let i=homes.findIndex(r=>hit(...r));if(y>=168)i=x<70?4:x>186?6:5;
  if(i>=0){home=i;if(i===1||i===2)lastMiddle=i;chooseHome()}return
 }
 if(scene==='companion')return companionTap(x,y);
 if(scene==='library')return libraryTouch(x,y,swipe);
 if(scene==='edit'&&edit==='Touch Screen'){
  if(cal>=3){
   if(y>=168)return input(x<128?'b':'a');
   if(hit(144,0,112,24))return input('x');
   for(let i=3;i<7;i++)if(Math.hypot(targets[i][0]-x,targets[i][1]-y)<15){verified.add(i);cue('key');paint()}
   return
  }
  if(hit(32,112,192,32))return input('b');
  const [a,b]=targets[cal];
  if(Math.hypot(a-x,b-y)>13)return cue('back');
  cal++;cue('key');return paint()
 }
 if(y>=168){if(x<128&&step>=0&&edit==='Language')return;return input(x<128?'b':'a')}
 if(scene==='main'&&hit(182,0,74,24))return input('r');
 if(scene==='main'&&hit(32,120,192,48)){group=Math.floor((x-32)/48);return chooseCategory()}
 if(scene==='group'){
  let i=pages[group].findIndex(([,a,b])=>hit(a,b,48,48));
  if(i>=0){child=i;return chooseChild()}
  if(y>=120)return input('b');
 }
 if(scene!=='edit')return;
 if(isTyping()){
  let i=keys.findIndex(r=>hit(r.x,r.y,r.w,16));if(i>=0)chooseKey(i);return
 }
 if(edit==='Language'){
  for(let i=0;i<6;i++)if(hit(16+128*(i%2),32+48*Math.floor(i/2),96,32)){focus=i;paint();return commit()}
 }else if(edit==='Start-up'){
  if(hit(16,32,224,128)){focus=y>=96?1:0;cue('scroll');paint()}
 }else if(edit==='GBA Mode'){
  if(x>130){focus=y>=96?1:0;cue('scroll');paint()}
 }else if(edit==='Color'){
  if(hit(24,32,128,128)){focus=Math.floor((x-24)/32)+4*Math.floor((y-32)/32);cue('color');paint()}
 }else if(draft){
  if(edit==='Alarm'&&hit(6,74,48,28)){field=2;return adjust(1)}
  for(let [i,[a,w]] of fields().entries())if(hit(a,32,w,112)){
   field=i;if(y<64||y>=112)return adjust(y<64?1:-1);
   cue('scroll');return paint()
  }
 }
}
jumps.splice(0,jumps.length,['Home','nds'],['Settings','gear'],['Library','book'],['Folio','tools'],['Save Manager','cart'],['In-game menu','gamepad'],['Companion','book']);
install=function(){
 base.install();starred.add(0);
 installFolio();installUpdates();installFiles();
 const resumeAction=data['In-game menu'][0].run;
 data['In-game menu'][0].run=()=>scene==='companion'&&returnMode==='classic'?back():resumeAction();
 for(const setting of [byKey.nds_companion,byKey.nds_challenge].filter(Boolean)){
  data.BananaDS=data.BananaDS.filter(row=>row!==setting);
  if(!data['Nintendo DS'].includes(setting))data['Nintendo DS'].push(setting)
 }
 Object.assign(byKey.nds_companion,{label:'Game companion',opts:['Off','Pokémon only','All games'],at:2,help:'Tap the top-right icon on the lower screen. The game keeps running.'});
 for(let name of ['Start-up','Language','Date','Time','Alarm','User Name','Color','Birthday','Message','Touch Screen'])$('#jump').add(new Option('DS  /  '+name,'DS:'+name))
};
reset=function(){
 prefs={language:0,offset:0,birthday:[1,1],alarm:[7,0,false],ring:false,message:'',auto:false,color:0};
 resetCards();resetUpdates();stroke=null;posts=[];pen.clearRect(0,0,212,80);
 folioIndex=0;deviceSetup=null;lastMiddle=1;step=-1;recents=[0,1];fromHome=false;for(let a of Object.values(sounds))a.pause();base.reset();
 if(firstVisit&&location.hash==='#companion')jump('Companion');firstVisit=false
};
go=function(n){
 if(n==='home')return showHome();
 if(n==='grid'){step=-1;group=0;child=0;return enter('main')}
 if(n==='classic'){if(scene==='library')returnToCards();return enter(scene)}
 base.go(n)
};
library=function(n){
 if(n===3)return resume();
 openShelf(n)
};
openPage=function(n){
 if(n==='First-time setup')return jump(n);
 if(n==='Search')refreshGameSearch();
 if(n==='Software update')return startDownload(true);
 // Folio settings use the list model, so the legacy grid check misses expansions.
 base.openPage(n,isOsPage()?'group':undefined)
};
jump=function(n){
 $('#jump').value='';$('#jump').blur();
 if(!ready)return;
 stop();step=-1;fromHome=false;selection=null;
 if(n==='Companion')return previewCompanion(true); // Star Orchard, icon first
 if(n==='First-time setup')return startBoot(true);
 if(n==='Software update'){home=2;return startDownload()}
 if(n==='Home'){home=0;cue('back');return showHome()}
 if(n==='Settings')return launchSettings();
 if(n==='Library'){home=classicLayout?3:0;return library(0)}
 if(n==='Folio'){scene='main';home=5;group=0;child=0;return legacy(n)}
 if(n.startsWith('DS:')){
  let name=n.slice(3);group=pages.findIndex(g=>g.some(a=>a[0]===name));if(group<0)group=3;
  child=pages[group]?.findIndex(a=>a[0]===name)||0;cue('group');return openEditor(name)
 }
 if(scene!=='library'||mode!=='classic')scene='home';
 legacy(n,['This game','In-game menu','Save state','Load state'].includes(n))
};
draw=paint;touch=tap;press=input;
$('#setup').onclick=e=>{e.currentTarget.blur();jump('First-time setup')};
$('#download').onclick=e=>{e.currentTarget.blur();if(ready)startBoot(false)};
document.addEventListener('keydown',e=>{
 if(!ready||e.ctrlKey||e.metaKey||e.altKey||['SELECT','INPUT'].includes(e.target.tagName))return;
 if(isOsPage()&&state().typing){
  const s=({Enter:'Confirm',Escape:'Cancel',Backspace:'Erase'})[e.key]||(e.key.length===1?e.key:'');
  if(s){e.preventDefault();e.stopImmediatePropagation();type(s)}
  return
 }
 if(mode!=='classic')return;
 let action;
 if(!dialog&&isTyping()){
  if(e.key==='Enter')action=commit;
  else if(e.key==='Escape')action=exitEditor;
  else if(e.key.length===1)action=()=>type(e.key)
 }else if(e.key==='s'&&scene==='home')action=launchSettings;
 if(action){e.preventDefault();e.stopImmediatePropagation();action()}
},true);
setInterval(()=>{
 if(!ready||document.hidden)return;
 if(isOsPage()){if(lastSecond!==now().getSeconds()){lastSecond=now().getSeconds();paint()}return}
 if(mode!=='classic')return;
 const d=now(),sec=d.getSeconds(),newSecond=lastSecond!==sec;lastSecond=sec;
 if(scene==='home'&&newSecond&&!dialog){
  if(prefs.ring&&d.getHours()===prefs.alarm[0]&&d.getMinutes()===prefs.alarm[1]&&prefs.lastAlarm!==Math.floor(+d/60000)){
   prefs.lastAlarm=Math.floor(+d/60000);cue('notify');popup('Alarm   '+prefs.alarm.slice(0,2).map(two).join(':'),paint)
  }else if($('#ticking').checked)cue('tick')
 }
 if((newSecond||isTyping()||scene==='boot')&&!(scene==='finish'&&!dialog))paint()
},150);
})();
