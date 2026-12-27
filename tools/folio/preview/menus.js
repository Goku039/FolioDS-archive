const $=s=>document.querySelector(s), screens=[$('#top'),$('#bot')], [upper,lower]=screens.map(c=>c.getContext('2d'));
const photos={},sounds={}, groups=Object.keys(original).slice(0,6), paths=[];
let data, byKey,mode='grid',group=0,home=0,game=0,shelf=3, timers=[],ready=false,notice;
const state=()=>paths[paths.length-1], items=()=>data[state().name], selected=()=>items()[state().idx]||data.Screens[1];
const current=it=>it?.opts[it.at]||'', vol=()=>Number.parseInt(current(data.Sound[0]))/100;
function reset(){
 data=JSON.parse(JSON.stringify(original));byKey={};
 for(let row of Object.values(data).flat()) if(row.k&&!byKey[row.k])byKey[row.k]=row;
 group=home=0;install();go('home');update();
}
const fallback={continue:'select',confirm:'select',group:'select',collapse:'back',key:'scroll',up:'select',down:'select',color:'scroll',fav:'select',notify:'back'};
let activeSound;
function syncLevel(){
 const level=current(byKey.sounds), gain=level==='Off'?0:Math.min(1,vol()*1.45)*(level==='Quiet'?.4:1);
 for(const a of Object.values(sounds)){
  a.volume=gain;
  if(!gain)a.pause()
 }
 return gain
}
function cue(name,solo=false){
 const a=sounds[name]||sounds[fallback[name]];
 if(!a||!syncLevel())return;
 if(solo&&activeSound)activeSound.pause();
 if(name!=='tick'||solo)activeSound=a;
 a.currentTime=0;
 a.play().catch(e=>{if(e.name!=='AbortError'&&solo)toast('Playback unavailable. Try another browser.')})
}
function installSounds(){
 const labels={boot:'Startup',continue:'Touch to continue',scroll:'Move cursor',select:'Open menu',group:'Expand group',collapse:'Close group',back:'Cancel',key:'Type a letter',up:'Increase value',down:'Decrease value',color:'Change colour',confirm:'Confirm',tick:'Clock tick'};
 const picker=$('#effect');
 for(const [id,label] of Object.entries(labels))if(sounds[id])picker.add(new Option(label,id));
 $('#audition').hidden=!sounds.confirm;
 $('#ticking').parentElement.hidden=!sounds.tick;
 $('#listen').onclick=e=>{
  e.currentTarget.blur();
  if(!ready)return;
  if(!syncLevel())return toast('Turn on menu sounds and raise the volume.');
  cue(picker.value,true)
 };
 $('#ticking').onchange=e=>{if(e.target.checked&&ready)cue('tick')}
}
function toast(t){
 clearTimeout(notice);
 let s=document.createElement('span');s.textContent=t;$('#toast').replaceChildren(s);
 notice=setTimeout(()=>$('#toast').replaceChildren(),2100)
}
function show(name){
 for(let i=0;i<2;i++){
  let c=i?lower:upper;
  c.setTransform(1,0,0,1,0,0);c.drawImage(photos[name+(i?'-bot':'-top')],0,0);
 }
}
function update(){
 syncLevel();
 $('#sound').textContent='♪ '+current(byKey.sounds);
 screens.forEach((c,i)=>c.style.filter='brightness('+(0.48+0.052*(1+data.Screens[i].at))+')');
}
function go(next){
 if(next==='grid')returnMode='grid';
 timers.forEach(clearTimeout);timers=[];paths.length=0;
 $('#toast').replaceChildren();mode=next;draw();
}
function boot(){
 go('boot');show('b0');
 [145,355,470,650,810,970].forEach((delay,i)=>timers.push(setTimeout(()=>{
  show('b'+(i+1));if(i===1)cue('boot');
 },delay)));
 timers.push(setTimeout(()=>{home=0;go('home')},3370))
}
function openPage(name,sound){
 if(!data[name]?.length)return toast('Available on the handheld');
 const expand=mode==='grid'&&groups.includes(name);
 paths.push({name,idx:0,start:0});mode='list';cue(sound??(expand?'group':'select'));draw()
}
function back(sound){
 cue(sound||(mode==='list'&&paths.length===1&&groups.includes(state().name)?'collapse':'back'));
 if(mode==='keyboard'){mode='list';draw()}
 else if(mode==='list'&&paths.length>1){paths.pop();draw()}
 else if(mode==='list')go(returnMode);
 else if(mode==='grid'||mode==='library'||mode==='boot')go('home');
 else go('grid');
}
function move(by,clamp=false){
 let p=state(),length=items().length;
 p.idx=clamp?Math.max(0,Math.min(length-1,p.idx+by)):(p.idx+length+by)%length;
 p.start=Math.max(p.idx-4,Math.min(p.start,p.idx));cue('scroll');draw()
}
function change(by=1,adjust=false){
 let it=selected();
 if(it.run)return it.run(by);
 if(it.sub&&data[it.sub]?.length)return openPage(it.sub);
 if(it.kind===4)return ask(it.label,it.help,()=>toast('Simulated. No files changed.'));
 if(it.k==='theme'||!it.opts.length||it.kind>2){
  cue('select');toast(it.kind===3?'Information only':'Folio DS Blue preview');return
 }
 let n=it.opts.length;
 it.at=it.kind===0?(it.at+n+by)%n:Math.max(0,Math.min(n-1,it.at+by));
 update();cue(state().name==='Screen colours'?'color':adjust?(by<0?'down':'up'):'confirm');draw();
 if(it.k==='splash')toast('Replay startup always shows the preview.');
}
function value(it){
 if(it.k==='nds_emus')return current(byKey.nds_emulator);
 if(it.k==='nds_emu_sd'||it.k==='nds_emu_bds')return current(byKey.nds_emulator)===it.label?'In use':'';
 if(it.k==='ds_name')return player;
 if(it.summary&&byKey[it.summary])return current(byKey[it.summary]);
 return current(it)
}
function rect(c,x,y,w,h,color){c.fillStyle=color;c.fillRect(x,y,w,h)}
function panel(c,x,y,w,h,fill='#eff0f4',focus=false){
 rect(c,x,y,w,h,'#444750');rect(c,x+2.5,y+2.5,w-5,h-5,'#a3a7af');rect(c,x+2.5,y+2.5,w-10,h-10,'#fff');rect(c,x+7.5,y+7.5,w-15,h-15,fill);
 if(focus)for(let i of [0,1])for(let j of [0,1]){
  rect(c,x-5+i*(w-15),y-5+j*(h+2.5),25,7.5,'#58798f');rect(c,x-5+i*(w+2.5),y-5+j*(h-15),7.5,25,'#58798f');
 }
}
function frame(c){
 c.setTransform(1.6,0,0,1.6,0,0);rect(c,0,0,640,480,'#fafafa');
 for(let x=0;x<640;x+=20)rect(c,x,0,2.5,480,'#e4e5e8');
 for(let y=0;y<480;y+=20)rect(c,0,y,640,2.5,'#e4e5e8');
}
const font=(c,size)=>{c.font=size+'px BIOS, monospace'; c.textBaseline='middle'};
function label(c,t,x,y,size,max=560,col='#262934',align='left'){
 font(c,size);c.textAlign=align;c.fillStyle=col;c.fillText(t,x,y,max)
}
function para(c,copy){
 let rows=[],l='',size=27;
 for(;size>=18;size--){
  rows=[];l='';font(c,size);
  for(const word of copy.split(/\s+/)){
   if(l&&c.measureText(l+' '+word).width>538){rows.push(l);l=''}
   l+=(l?' ':'')+word;
  }
  rows.push(l);if(rows.length*(size+5)<=275)break
 }
 rows.slice(0,12).forEach((s,i)=>label(c,s,50,175+i*(size+5),size,538,'#414552'))
}
function face(x,key,title){
 let w=Math.min(360,79+title.length*10);if(x>320)x-=w;
 panel(lower,x,419,w,46);rect(lower,x+14,431,23,23,'#343843');
 label(lower,key,x+25.5,442,20,18,'white','center');label(lower,title,x+45,442,22,w-58)
}
function rowList(){
 let p=state(),it=selected(),rows=items(),v=value(it);
 frame(upper);panel(upper,18,20,604,436,'white');
 const icon=sprite(it);
 upper.imageSmoothingEnabled=false;
 upper.drawImage(photos['sprite-'+icon],50,45,96,96);
 label(upper,p.name.toUpperCase(),170,54,20,420,'#474a51');
 label(upper,it.label,170,86,33,420);
 label(upper,v,170,123,25,420,'#315995');
 para(upper,it.help);
 frame(lower);panel(lower,18,14,604,54);
 let trail=paths.map(a=>a.name).join(' > ');font(lower,24);
 if(lower.measureText(trail).width>470)trail='... > '+p.name;
 label(lower,trail,36,41,24,470);
 if(rows.length>5)label(lower,String(p.idx+1).padStart(2,'0')+' / '+String(rows.length).padStart(2,'0'),602,41,21,90,'#454953','right');
 for(let i=p.start;i<Math.min(rows.length,p.start+5);i++){
  let y=82+(i-p.start)*64,on=i===p.idx,r=rows[i],v=value(r),arrows=r.opts.length>1&&r.kind<=2;
  panel(lower,18,y,604,56,on?'#e0edff':'#eff0f4',on);
  let col=on?'#161922':'#454953';font(lower,26);
  let w=Math.min(lower.measureText(v).width,255),right=arrows?566:586;
  art(lower,sprite(r),35,y+12,32);
  label(lower,r.label,80,y+28,28,right-w-(arrows?125:94),col);
  label(lower,v,right,y+28,26,255,col,'right');
  if(arrows)for(let j=0;j<7;j++){
   rect(lower,577+j,y+21+j,1.2,14-j*2,col);
   rect(lower,554-w-j,y+21+j,1.2,14-j*2,col)
  }
 }
 face(18,'B','Back');if(it.kind!==3)face(622,'A',it.kind===5?'Open':it.kind===4?it.label:'Change')
}
function draw(){
 if(!ready)return;
 if(mode==='grid')show('g'+group);
 if(mode==='list')layout()?tiles():rowList();
 if(mode==='keyboard')keyboard();
 if(mode==='home'){show('h'+home);clockFace()}
 if(mode==='library'){
  show(shelf===1?'fav':shelf===2?'recent':'game'+game);
  if(shelf===2&&game===1)show("recent2");
  if(shelf===0)for(let idx of starred)art(lower,'star',540*1.6,(69+idx*59)*1.6,48);
 }
 highlight();
 $('#live').textContent=mode==='grid'?groups[group]:mode==='list'?state().name+', '+selected().label+' '+value(selected()):mode;
}
function library(n){
 if(n===3)return pauseMenu();
 shelf=n;game=0;cue('select');go('library');
}
const totalGames=()=>shelf===1?1:shelf===2?2:5;
function press(k){
 if(!ready)return;
 $('#toast').replaceChildren();
 if(mode==='boot'){home=0;cue('continue');return go('home')}
 if(k==='b')return back();
 if(mode==='list'&&state().name==='In-game menu'&&k==='x')return openPage('Hotkeys');
 if(mode==='keyboard')return typeKey(k);
 if(k==='m')return pauseMenu();
 if(k==='start'){returnMode='grid';cue('select');return go(mode==='list'||mode==='grid'?'home':'grid')}
 if(mode==='grid'){
  if(k==='a')return openPage(groups[group]);
  if(k==='y')return openPage('Power');
  let delta={left:-1,right:1,up:3,down:3,l:-1,r:1}[k];
  if(delta){group=(group+6+delta)%6;cue('scroll')}
  else return toast('A opens a group. Y opens power options.')
 }else if(mode==='list'){
  if(layout())return tileKey(k);
  let delta={up:-1,down:1,l:-5,r:5}[k];
  if(delta)return move(delta,Math.abs(delta)===5);
  if(k==='a'||k==='right'||k==='left')return change(k==='left'?-1:1,k!=='a')
 }else if(mode==='home'){
  if(k==='a')return library(home);
  if(k==='y')return library(0);
  if(k==='x')return library(3);
  if(k==='l'||k==='r')return library(k==='l'?1:2);
  if(k==='select')return jump('Search');
  home=({up:home===3?1:0,down:home===0?1:3,left:1,right:2})[k]??home;
  cue('scroll')
 }else if(mode==='library'){
  if(k==='a')return pauseMenu();
  if(k==='x')return jump('This game');
  if(k==='select')return jump('Search');
  if(k==='y'){cue('fav');if(starred.has(game))starred.delete(game);else starred.add(game);draw();return toast(starred.has(game)?'Added to favorites':'Removed from favorites')}
  let n=totalGames();game=(game+(k==='up'||k==='left'?-1:1)+n)%n;cue('scroll')
 }
 draw()
}
function touch(x,y,swipe){
 if(mode==='boot')return press('a');
 if(mode==='keyboard')return tapKeys(x,y);
 if(mode==='grid'){
  if(y>=414)return press(x<220?'b':x<420?'y':'a');
  if(x<15||x>626||y<80||y>410)return;
  let g=Math.floor((x-15)/204)+3*(y>=245);
  if(group===g)return press('a');
  group=g;cue('scroll')
 }else if(mode==='list'){
  if(layout())return tileTap(x,y);
  if(Math.abs(swipe)>38)return press(swipe<0?'r':'l');
  if(y>=414)return press(x<320?'b':'a');
  if(y<79||y>=402)return;
  let p=state(),idx=p.start+Math.floor((y-79)/64);
  if(idx>=items().length)return;
  if(idx===p.idx)return change(x<400&&selected().kind<=2?-1:1);
  if(['Save Manager','More','Restore'].includes(p.name)){p.idx=idx;draw();return change()}
  return move(idx-p.idx)
 }else if(mode==='home'){
  if(y>=422.5){
   if(x<200)return press('select');
   if(x>=220&&x<420)return press('start');
   if(x>=440)return library(2);
   return
  }
  if(y>=62&&y<175&&(x<80||x>=560))return press(x<80?'left':'right');
  let row=Math.floor((y-62)/120);
  if(row<0||row>2||y-62-row*120>=113||x<82||x>=555)return;
  if(row===1&&x>=315&&x<322)return;
  home=row===0?0:row===1?(x<320?1:2):3;draw();return library(home)
 }else if(mode==='library'){
  if(y>=420)return press(['b','y','x','a'][Math.min(3,Math.floor(x/160))]);
  let idx=Math.floor((y-55)/59);
  if(idx<0||idx>=totalGames())return;
  if(game===idx)return press('a');
  game=idx;cue('scroll')
 }
 draw()
}
let pointer;
function point(e){
 const b=screens[1].getBoundingClientRect();
 return [(e.clientX-b.left)*640/b.width,(e.clientY-b.top)*480/b.height]
}
screens[1].onpointerdown=e=>{pointer=point(e);screens[1].setPointerCapture(e.pointerId)};
screens[1].onpointerup=e=>{if(ready&&pointer)touch(...pointer,point(e)[1]-pointer[1]);pointer=null};
screens[1].onpointercancel=()=>pointer=null;
screens[1].onwheel=e=>{if(mode==='list'||mode==='library'){e.preventDefault();press(e.deltaY<0?'up':'down')}};
document.querySelectorAll('[data-k]').forEach(b=>b.onclick=()=>{b.blur();press(b.dataset.k)});
document.addEventListener('keydown',e=>{
 if(['SELECT','INPUT'].includes(e.target.tagName))return;
 if(mode==='keyboard'&&e.key.length===1&&!e.ctrlKey&&!e.metaKey){e.preventDefault();return inputChar(e.key)}
 if(e.metaKey||e.altKey||e.ctrlKey||e.key==='Tab')return;
 if(e.target.tagName==='BUTTON'&&[' ','Enter'].includes(e.key)&&e.target.matches(':focus-visible'))return;
 let k=({ArrowUp:'up',ArrowDown:'down',ArrowLeft:'left',ArrowRight:'right',Enter:'a',Escape:'b',Backspace:'b',PageUp:'l',PageDown:'r',' ':'a'})[e.key]||e.key.toLowerCase();
 if(['left','right','up','down','l','r','a','b','x','y','m','start','select'].includes(k)){e.preventDefault();press(k)}
});
for(let [id,action] of Object.entries({download:boot,reset:()=>{reset();toast('Preview reset.')},sound:()=>{byKey.sounds.at=(byKey.sounds.at+1)%3;update();cue('select');draw()}})){
 $('#'+id).onclick=e=>{e.currentTarget.blur();if(ready)action()}
}
for(let [name,b64] of Object.entries(wav))sounds[name]=new Audio('data:audio/wav;base64,'+b64);
installSounds();
Promise.all([document.fonts.load('25px BIOS'), ...Object.entries(png).map(async ([n,base])=>{
 const img=photos[n]=new Image();img.src='data:image/png;base64,'+base;await img.decode()
})]).then(()=>{ready=true;reset()}).catch(()=>toast('Could not load the preview. Reload to retry.'));
