let returnMode='grid',player='Player',starred,slots,activeGame,names=['Banana Kart DS','Monkey Puzzle League','Peel Quest','Split Racers','Yellow Planet'];
const jumps=[['Home','nds'],['Library','book'],['Settings','gear'],['Save Manager','cart'],['Recovery','tools'],['In-game menu','gamepad']];
let bindSampleGame,clearSampleSlots,activeCore='SuperDrastic';
const grids={'Save actions':[2,2],'In-game menu':[3,2],'Save state':[4,2],'Load state':[4,2]};
const layout=()=>grids[state()?.name];
function art(c,id,x,y,w){c.imageSmoothingEnabled=false;c.drawImage(photos['sprite-'+id]||photos['sprite-gear'],x,y,w,w)}
function sprite(it){
 let k=it.k;
 for(let [re,n] of [[/folio_access|sd2_roms/,'files'],[/folio_recovery|reset/,'tools'],[/save|folio_restore|quick_resume/,'cart'],[/wifi/,'phone'],[/update|^switch$/,'computer'],[/sleep|^power/,'moon'],[/sound|volume/,'music'],[/shader|brightness/,'picture']])if(re.test(k))return n;
 return it.icon==='gamepad'?'gba':it.icon;
}
function row(label,icon,help,run,opts=[]){return {label,icon,help,run,opts,k:'',kind:run?5:opts.length?0:3,at:0}}
function link(label,icon,help,dest=label){return row(label,icon,help,()=>openPage(dest))}
function ask(title,help,ok){
 data.Confirm=[row('Cancel','tools',help,()=>back()),row('Confirm','cart',help,()=>{back('confirm');ok()})];
 data.Confirm.forEach(i=>i.help=title+'? '+help);
 openPage('Confirm')
}
function jump(name){
 let was=mode;go('grid');returnMode=was==='library'?'library':'grid';
 if(name==='Home'){home=0;cue('back');go('home')}
 else if(name==='Library')library(0);
 else if(name==='Settings'){cue('select');go('grid')}
 else if(name==='In-game menu'){bindSampleGame();returnMode=was==='library'?'library':'home';openPage(name)}
 else {if(name==='This game'||name==='Load state'||name==='Save state')bindSampleGame();openPage(name)}
 $('#jump').value='';$('#jump').blur()
}
function pauseMenu(){if(mode==='list'&&state().name==='In-game menu')return back();jump('In-game menu')}
function highlight(){
 let n=mode==='grid'?'Settings':mode==='library'?'Library':mode==='home'?'Home':paths[0]?.name;
 document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-current',String(b.textContent===n)));
 $('#anbernic').setAttribute('aria-pressed',String(n==='In-game menu'))
}
function install(){
 player='Player';activeGame='Orchard';starred=new Set();game=0;returnMode='grid';
 activeCore='SuperDrastic';
 const gameSlots=new Map([[activeCore,names.map(()=>['Last night','','','Today','','','',''])]]);
 slots=gameSlots.get(activeCore)[0];
 clearSampleSlots=id=>{for(const bank of gameSlots.values())bank[id]=Array(8).fill('')};
 const copies=new Map(['Orchard',...names].map(n=>[n,['SuperDrastic   Protected   12/26  21:27','BananaDS   Auto #1   12/25  10:04']]));
 const syncGame=(core=current(byKey.nds_emulator)||'SuperDrastic',demo=false)=>{
  // Never show one emulator's simulated states in the other's slot picker.
  activeCore=core;
  if(!gameSlots.has(core))gameSlots.set(core,[]);
  slots=gameSlots.get(core)[demo?'orchard':game]??=Array(8).fill('');activeGame=demo?'Star Orchard':names[game];
  data['In-game menu'][4].label=core==='BananaDS'?'BananaDS menu':'DraStic menu';
  data['Emulator options'][0]=link(core,'nds','Folio settings for '+core+'.');
  if(!copies.has(activeGame))copies.set(activeGame,[]);
  populate()
 };
 bindSampleGame=syncGame;
 const mock=msg=>()=>toast(msg+' · Preview only');
 const action=(name,icon,help)=>row(name,icon,help,()=>ask(name,help,mock('Done')));
 function populate(){
  data.Restore=copies.get(activeGame).map(t=>row(t,'recent','Restore this copy for '+activeGame+'? Current files are protected first.',()=>ask('Restore '+t,'Replace both saves and clear Quick Resume.',mock('Backup restored'))));
 }
 populate();
 data['Save Manager']=['Orchard',...names].map(n=>row(n,'nds','SuperDrastic   512 KiB   12/26 21:27. Choose a game to manage its saves. Keep a separate copy on your computer.',()=>{activeGame=n;populate();openPage('Save actions')}));
 data['Save actions']=[
  row('Back up','cart','Keep a protected copy on TF1. Automatic backups never replace this copy.',()=>ask('Create protected backup','Keep a protected copy of '+activeGame+' on TF1.',()=>{copies.get(activeGame).unshift('SuperDrastic   Protected   Just now');populate();toast('Protected copy added to Restore')})),
  link('Restore','recent','Choose a protected or automatic backup. You can review it before restoring.'),
  row('Verify','search','Check the save format and compare both emulators. Check progress in the game.',mock('Sample save format looks valid')),
  link('More','files','Export a copy to TF1, choose a save for both emulators or set aside Quick Resume.')];
 data.More=['SuperDrastic','BananaDS'].flatMap(n=>[action('Keep '+n+' for both','cart','Protect current files, replace both saves and clear Quick Resume.'),action('Export '+n+' to TF1','files','Create an extra copy on TF1.')]);
 data.More.push(action('Set aside Quick Resume states','recent','Keep all eight manual slots.'));
 data['Check storage']=['TF1   Ready','TF2   Protected','Available space   21.4 GiB','Controls   Connected'].map(n=>row(n,'files','Sample storage status for a two-card setup.'));
 data['Wi-Fi networks']=['Home Wi-Fi','Guest network','Studio'].map(n=>row(n,'phone','Sample network. Use a made-up password.',()=>openKeys(n,()=>toast('Connected to sample network'))));
 data['Bluetooth devices']=['Controller','Wireless headphones'].map(n=>action(n,'gamepad','Pair with this example device.'));
 data['Software update']=[row('Check via Wi-Fi','computer','Check for signed Folio DS updates.',mock('No newer preview build')),link('Packages on TF1','files','Preview a verified local update.')];
 data['Packages on TF1']=[action('Alpha 1.2.1   RG DS Plus','cart','In the firmware a signed package is verified before it is written to the inactive slot.')];
 data['This game']=[row('Emulator','nds','Only for this game.',null,['System','SuperDrastic','BananaDS']),row('Name','book','Edit the title.',()=>openKeys('Game title',n=>data['This game'][1].label=n)),row('Favorite','star','Show on the favorites shelf.',null,['Off','On']),row('Artwork','picture','Choose artwork for this game.',null,['System','Box art','Screenshot']),link('Save Manager','cart','Manage save copies for this game.'),action('Delete game','tools','Removes the selected file on a writable card.')];
 data.Search=[row('Type a title','search','Search the sample library.',()=>openKeys('Search',q=>{let i=names.findIndex(n=>n.toLowerCase().includes(q.toLowerCase()));if(i<0)return toast('No results');library(0);game=i;draw()})),...names.map((n,i)=>row(n,'nds','Open this sample title.',()=>{library(0);game=i;draw()}))];
 data['In-game menu']=[row('Resume','nds','Return to the current game.',()=>{go('home');toast('Gameplay is simulated')}),link('Save','cart','Choose one of eight manual save slots.','Save state'),link('Load','recent','Load an occupied slot.','Load state'),link('Quick settings','gear','Volume, brightness and display options.'),link('DraStic menu','tools','A walkthrough of emulator options.','Emulator options'),action('Quit game','moon','Leave the game and return to Folio DS.')];
 for(let which of ['Save','Load'])data[which+' state']=slots.map((_,i)=>row('Slot '+(i+1),'cart','Select a slot.',()=>{
  if(which==='Load'){cue(slots[i]?'confirm':'notify');return toast(slots[i]?'Loaded sample slot '+(i+1):'Empty slot')}
  let save=()=>{slots[i]='Just now';draw();toast('Sample saved in slot '+(i+1))};
  if(slots[i])ask('Overwrite slot '+(i+1),'Replace the sample state.',save);else {cue('confirm');save()}
 }));
 data['Quick settings']=[data.Sound[0],data.Screens[1],row('Microphone','phone','Test microphone input.',mock('Microphone test'))];
 data['Emulator options']=[link('SuperDrastic','nds','Folio settings for this emulator.'),link('DS buttons','gamepad','Change button assignments.'),link('Hotkeys','tools','Controller shortcuts.'),row('Cheats','star','No cheats in the sample library.')];
 data['Speaker EQ']=['Bass','Midrange','Treble'].map(n=>row(n,'music','Adjust the example equalizer.',null,['Flat','+1','+2','-2','-1']));
 data['Screen colours']=['Red','Green','Blue','Contrast'].map(n=>row(n,'picture','Preview display controls.',null,['Default','+1','+2','-2','-1']));
 data['First-time setup']=[byKey.language,byKey.timezone,byKey.ds_name,link('Wi-Fi networks','phone','Choose a network.'),row('Finish','nds','Go to the home menu.',()=>jump('Home'))];
 data['Allowed games']=names.map(n=>row(n,'nds','Allow this game.',null,['Yes','No']));
 data['Scrape artwork']=[row('Source','picture','Choose a source.',null,['System','Box art','Screenshot']),action('Find artwork','search','Check the selected titles for artwork.')];
 const targets={network:'Wi-Fi networks',bt_devices:'Bluetooth devices',update:'Software update',folio_check:'Check storage',folio_saves:'Save Manager',folio_restore:'Save Manager',speaker_eq_page:'Speaker EQ',colors:'Screen colours',setup:'First-time setup',parental_games:'Allowed games',scrape:'Scrape artwork'};
 for(let it of Object.values(original).flat()){
  let r=byKey[it.k];if(!r||it.sub)continue;
  if(targets[it.k])r.sub=targets[it.k];
  else if(it.k==='ds_name')r.run=()=>openKeys('DS name',t=>player=t.slice(0,10));
  else if(it.kind===5&&/account|pin|hs_/.test(it.k))r.run=()=>openKeys(it.label,mock('Sample entry accepted'));
  else if(it.kind===5)r.run=()=>ask(it.label,it.help,mock('Complete'));
 }
 let nav=$('nav');nav.replaceChildren();
 for(let [n,id] of jumps){
  let b=document.createElement('button'),i=new Image();i.src=photos['sprite-'+id].src;i.alt='';b.append(i,n);b.onclick=()=>{b.blur();jump(n)};nav.append(b)
 }
 let select=$('#jump');select.replaceChildren(new Option('Browse all menus…',''));
 for(let n of Object.keys(data).sort())select.add(new Option(n,n));
 select.onchange=()=>{if(select.value)jump(select.value)}
}
function tiles(){
 let [cols,rows]=layout(),n=state().name,it=selected(),isSave=cols===2,isSlot=cols===4;
 if(cols===3){
  show('pause'+state().idx);
  upper.setTransform(1.6,0,0,1.6,0,0);lower.setTransform(1.6,0,0,1.6,0,0);
  label(upper,activeCore,588,83,23,270,'#375778','right');
  rect(upper,40,108,550,53,'#fafafa');label(upper,activeGame,52,137,32,510);
  rect(lower,272,5,350,43,'#fafafa');label(lower,activeGame,618,28,22,316,'#171a22','right');
  // The captured menu has a DraStic caption. Replace it on BananaDS launches.
  if(activeCore==='BananaDS'){
   rect(lower,232,276,176,35,state().idx===4?'#d5eaff':'#eff0f4');
   label(lower,items()[4].label,320,291,28,172,'#171a22','center')
  }
  rect(lower,355,356,250,36,'#eff0f4');
  let level=data.Screens[1].at;
  for(let i=0;i<10;i++)rect(lower,365+i*15,366,12,21,i<=level?'#315995':'#a2a5ad');
  label(lower,current(data.Screens[1]),601,376,22,65,'#315995','right');return
 }
 frame(upper);panel(upper,18,20,604,436,'white');art(upper,it.icon,48,50,96);
 label(upper,isSave?'Save Manager':activeCore,170,74,25,420,'#315995');
 label(upper,activeGame,170,112,32,420);
 label(upper,isSave?'SuperDrastic   512 KiB   12/26 21:27':it.label,50,194,26,540);
 rect(upper,50,264,540,2.5,'#bfc3cc');
 let help=isSlot?slots[state().idx]||'Empty slot':it.help,l='',y=305;font(upper,26);
 for(let w of help.split(' ')){if(upper.measureText(l+w).width>530){label(upper,l,50,y,26);y+=34;l=''}l+=w+' '}
 label(upper,l,50,y,26);
 frame(lower);panel(lower,18,14,604,54);label(lower,isSave?n:isSlot?n:'Paused',38,41,28);
 items().forEach((a,i)=>{
  let w=616/cols-12,h=isSave?152:130,x=18+(i%cols)*(w+12),y=82+Math.floor(i/cols)*(h+12),on=state().idx===i;
  panel(lower,x,y,w,h,on?'#e0edff':'#eff0f4',on);
  let sz=isSave?96:64;
  if(isSlot&&!slots[i])rect(lower,x+w/2-32,y+12,64,64,'#d9dce2');
  else art(lower,a.icon,x+(w-sz)/2,y+10,sz);
  label(lower,a.label,x+w/2,y+sz+24,isSave?30:25,w-15,'#171a22','center');
  if(!isSave)label(lower,isSlot?slots[i]||'Empty':['Menu','8 slots','Last save','Volume, brightness','Cheats, controls','Return home'][i],x+w/2,y+113,19,w-16,'#454953','center')
 });
 if(!isSave){panel(lower,18,367,604,42);label(lower,isSlot?'Eight manual slots':'Brightness  '+current(data.Screens[1]),38,388,23)}
 face(18,'B','Back');face(622,'A','Select')
}
function tileKey(k){
 let [cols]=layout(),p=state(),i=p.idx;
 if(cols===3&&i===6){
  if(k==='up')p.idx=4;
  else if(k==='a')return openPage('Quick settings');
  else if(['left','right','l','r'].includes(k)){let b=data.Screens[1];b.at=Math.max(0,Math.min(9,b.at+(['left','l'].includes(k)?-1:1)));update()}
  return draw()
 }
 if(cols===3&&k==='down'&&i>=3){p.idx=6;return draw()}
 if(k==='a')return change();
 if(k==='up'||k==='down')p.idx=(i+cols)%(cols*2);
 if(k==='left'||k==='right')p.idx=i-i%cols+(i%cols+cols+(k==='left'?-1:1))%cols;
 cue('scroll');draw()
}
function tileTap(x,y){
 if(layout()[0]===3){
  if(y>=414)return press(x<200?'b':x<510?'x':'a');
  if(y>=350&&y<=404){state().idx=6;if(x<350)return openPage('Quick settings');data.Screens[1].at=Math.max(0,Math.min(9,Math.floor((x-365)/15)));update();return draw()}
  let col=Math.floor((x-20)/204),r=Math.floor((y-58)/147);
  if(col>=0&&col<3&&r>=0&&r<2&&(x-20)%204<192&&(y-58)%147<135){state().idx=r*3+col;draw();change()}
  return
 }
 if(y>=414)return press(x<320?'b':'a');
 let [cols]=layout(),w=616/cols,h=cols===2?164:142,col=Math.floor((x-18)/w),r=Math.floor((y-82)/h);

 if(col<0||col>=cols||r<0||r>1||(x-18)%w>=w-12||(y-82)%h>=h-12)return;
 state().idx=r*cols+col;draw();change()
}
let entry='',keyTitle,done,ki=0,letters='1234567890QWERTYUIOPASDFGHJKL-ZXCVBNM.,?';
function openKeys(title,ok){entry='';keyTitle=title;done=ok;ki=0;mode='keyboard';cue('select');draw()}
function keyboard(){
 frame(upper);panel(upper,18,20,604,436,'white');art(upper,'nds',52,50,96);
 label(upper,keyTitle,170,90,32,410);para(upper,'Use example text only. Skip personal information, passwords and account details.');
 frame(lower);panel(lower,18,14,604,54);label(lower,entry+'_',38,41,28,560);
 [...letters].forEach((ch,i)=>{let x=20+i%10*60,y=84+Math.floor(i/10)*65;panel(lower,x,y,54,56,i===ki?'#e0edff':'#fff',i===ki);label(lower,ch,x+27,y+28,26,34,'#171a22','center')});
 ['Delete','Space','OK'].forEach((t,i)=>{panel(lower,20+200*i,350,192,56);label(lower,t,116+200*i,378,26,168,'#171a22','center')});
 face(18,'B','Cancel');face(622,'A','Type')
}
function inputChar(ch){if(entry.length<32){entry+=ch;cue('key')}draw()}
function typeKey(k){
 if(k==='a')return inputChar(letters[ki]);
 if(k==='start'&&entry.trim()){mode='list';done(entry.trim());cue('confirm');draw();return}
 cue('scroll');ki=(ki+40+({left:-1,right:1,up:-10,down:10}[k]||0))%40;draw()
}
function tapKeys(x,y){
 if(y>415)return press(x<320?'b':'a');
 if(y>=350&&y<406){if(x<220){entry=entry.slice(0,-1);cue('back')}else if(x<420)return inputChar(' ');else return typeKey('start');draw()}
 if(y>=84&&y<344&&x>=20&&x<620){ki=Math.floor((y-84)/65)*10+Math.floor((x-20)/60);typeKey('a')}
}
// Original DS uses a 640 x 480 background, with clock hands and a sixth
// calendar row supplied as transparent PNGs. Use local wall time on each tick.
function clockFace(d=new Date()){
 const c=upper,two=n=>String(n).padStart(2,'0');
 const year=d.getFullYear(),month=d.getMonth(),day=d.getDate();
 const first=new Date(year,month,1).getDay(),last=new Date(year,month+1,0).getDate();
 const six=first+last>35,steps=(d.getHours()%12)*6+Math.floor(d.getMinutes()/10);
 const hour=byKey.clock.at?d.getHours()%12||12:d.getHours();
 const draw=(name,x,y,w,h)=>c.drawImage(photos['ds-'+name],x,y,w,h);
 c.save();c.setTransform(1.6,0,0,1.6,0,0);c.imageSmoothingEnabled=false;
 draw('top-base',0,0,640,480);
 const frame=(x,w,h)=>{
  rect(c,x,116,w,2,'#a6a6a6');rect(c,x,116+h-2,w,2,'#a6a6a6');
  for(let left of [x,x+w-2])rect(c,left,118,2,h-4,'#a6a6a6')
 };
 frame(37,246,246);frame(317,286,six?286:246);
 draw(current(byKey.wifi)==='Off'?'topbar-wifi-offline':'topbar-wifi',320,0,40,40);
 draw('topbar-ds-original',521,0,40,40);
 draw('battery-user/level-08',600,0,40,40);
 label(c,player,12,19,34,242,'#fff');
 const txt=(s,x,y,z,width,col='#eff5f6',spacing=0)=>{
  c.letterSpacing=spacing+'px';label(c,s,x,y,z,width,col,'center');c.letterSpacing='0px'
 };
 txt(two(hour)+':'+two(d.getMinutes()),403,20,33,74,undefined,2.1);
 txt(two(month+1)+'/'+two(day),482,20,33,74,undefined,1.8);
 txt('76%',583,20,25,40);
 draw('clock/h-'+String(steps).padStart(3,'0'),40,120,240,240);
 draw('clock/m-'+two(d.getMinutes()),40,120,240,240);
 draw('clock/s-'+two(d.getSeconds()),40,120,240,240);
 rect(c,155,235,10,10,'#65686b');
 txt(two(month+1)+'/'+year,460,99,38,280,'#22262d',6.5);
 ['Su','Mo','Tu','We','Th','Fr','Sa'].forEach((s,i)=>txt(s,340+i*40,140,29,40,'#f6f7f9',.65));
 if(six)draw('calendar-row6-overlay',320,356,280,44);
 for(let n=1;n<=last;n++){
  const index=first+n-1,col=index%7,x=320+40*col,y=160+40*Math.floor(index/7);
  if(n===day)draw('calendar-focus',x,y,40,40);
  txt(String(n),x+22,y+20,28,40,n===day?'#253039':col===0?'#9a173e':col===6?'#1d4c9a':'#32343a',.8)
 }
 c.restore()
}
setInterval(()=>{if(ready&&mode==='home'){clockFace();if(!document.hidden&&$('#ticking').checked)cue('tick')}},1000);
$('#hardwareBack').onclick=()=>press('b');$('#anbernic').onclick=()=>press('m');
let stick=$('#stick');
stick.onpointerdown=e=>{let r=stick.getBoundingClientRect(),x=e.clientX-r.left-r.width/2,y=e.clientY-r.top-r.height/2;press(Math.abs(x)>Math.abs(y)?x<0?'left':'right':y<0?'up':'down')};
document.addEventListener('keydown',e=>{
 if(mode!=='keyboard')return;
 if(e.key==='Backspace'){e.preventDefault();e.stopImmediatePropagation();entry=entry.slice(0,-1);draw()}
 if(e.key==='Enter'){e.preventDefault();e.stopImmediatePropagation();typeKey('start')}
},true)

$('#zoom').onclick=e=>{
 const active=document.body.classList.toggle('zoom');
 e.currentTarget.setAttribute('aria-pressed',String(active));
 e.currentTarget.textContent=active?'Show handheld controls':'Enlarge both screens';
 e.currentTarget.blur();window.scrollTo(0,0)
}
