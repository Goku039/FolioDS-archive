// Screen positions are shared by the handheld drawing, labels and selection controls.
function drawHandheld(active){
 const rim='#797979',edge='#b0b0b0',white='#fafafa',ink='#585858';
 function shell(x,y,w,h){
  const part=(a,b,l,t,col)=>{
   fill(D,a+3,b,l-6,t,col);fill(D,a,b+3,l,t-6,col);fill(D,a+1,b+1,l-2,t-2,col)
  };
  part(x+1,y+2,w,h,'#c2c2c2');part(x,y,w,h,rim);part(x+1,y+1,w-2,h-2,edge);
  part(x+2,y+2,w-4,h-5,white)
 }
 shell(11,97,122,62);shell(15,32,114,67);
 fill(D,19,98,106,3,edge);fill(D,19,98,106,1,'white');
 for(let x of [24,109])for(let i=0;i<4;i++)for(let j=0;j<3;j++)fill(D,x+i*3,73+j*3,1,1,'#858585');
 fill(D,17,126,16,5,ink);fill(D,22.5,120.5,5,16,ink);
 for(let [x,y] of [[112,116],[124,116],[118,110],[118,122]]){
  fill(D,x-2,y-3,4,6,ink);fill(D,x-3,y-2,6,4,ink)
 }
 for(let x of [43,49,93,99])fill(D,x,152,2,4,edge);
 for(let i=0;i<2;i++){
  const cy=64+i*64, on=i===active;
  if(!i){fill(D,41,39,62,50,'#525252');fill(D,42,40,60,48,'#666')}
  fill(D,46,cy-20,52,40,rim);fill(D,47,cy-19,50,38,on?'#738494':'#7b898b');
  if(on)text(D,'GAME BOY',72,cy,46,11,'#fff');
  fill(D,98,cy-2,46,4,white);fill(D,98,cy-1,46,2,on?accent():'#acacac')
 }
}

// Pixel symbols on the same 48-pixel buttons as the original four groups.
const swatches=['#8541bc','#db591c','#008e92','#48526b','#00a026'];
function osIcon(c,key,tint,x,y,size=48){
 plate(c,x,y,size,size);
 c.save();c.translate(x+size/12,y+size/12);c.scale(size/48,size/48);
 fill(c,0,0,40,40,swatches[tint]);
 for(let j=0;j<40;j+=2){fill(c,j,0,1,40,'#0000000b');fill(c,0,j,40,1,'#ffffff12')}
 c.translate(4,4);c.scale(2,2);
 let b=(x,y,w=1,h=1)=>fill(c,x,y,w,h,'#fff');
 function outline(x,y,w,h){
  b(x,y,w);b(x,y+h-1,w);b(x,y,1,h);b(x+w-1,y,1,h)
 }
 function line(x,y,a,d){
  const n=Math.max(Math.abs(x-a),Math.abs(y-d));
  for(let i=0;i<=n;i++)b(Math.round(x+(a-x)*i/n),Math.round(y+(d-y)*i/n))
 }
 function plus(x,y){b(x-1,y,3);b(x,y-1,1,3)}
 function screen(){outline(2,2,12,9);b(7,11,2,2);b(4,13,8)}
 function cart(){outline(3,1,10,14);outline(5,3,6,6);for(let i=5;i<12;i+=2)b(i,11,1,3)}
 switch(key){
 case 'name':outline(1,4,14,8);b(3,4,1,8);b(6,7,7);break;
 case 'banana':
  b(11,1,2,3);b(10,4,4,3);b(9,7,5,2);b(7,9,6,2);b(4,11,7,2);b(1,10,3,2);b(5,13,4);break;
 case 'pad':
  b(3,3,10);b(2,4,1,3);b(13,4,1,3);b(1,7,1,6);b(14,7,1,6);
  b(2,12,2);b(12,12,2);b(4,11);b(11,11);b(5,10,6);plus(5,7);b(10,8);b(11,6);break;
 case 'ds':outline(3,1,10,7);outline(1,8,14,7);outline(5,3,6,3);outline(5,10,6,3);plus(3,11);b(12,12);b(13,10);break;
 case 'music':b(5,3,1,10);b(12,1,1,10);b(6,3,3,2);b(9,2,3,2);b(1,11,4,3);b(2,10,3);b(8,9,4,3);b(9,8,3);break;
 case 'picture':outline(1,2,14,12);line(2,11,6,7);line(6,7,10,11);line(9,10,12,7);b(11,4,2,2);break;
 case 'sun':
  outline(5,5,6,6);b(7,1,2,3);b(7,12,2,3);b(1,7,3,2);b(12,7,3,2);
  for(let a of [2,12])for(let q of [2,12])b(a,q,2,2);break;
 case 'signal':
  for(let i=0;i<4;i++)b(1+4*i,11-i*3,2,3+i*3);break;
 case 'wifi':
  for(let i=0;i<3;i++){let x=1+i*2,y=2+i*4;b(x+2,y,12-2*x);b(x,y+1,2);b(14-x,y+1,2);b(x-1,y+2);b(16-x,y+2)}
  b(7,13,2,2);break;
 case 'bt':b(7,1,1,14);line(7,1,12,5);line(12,5,4,11);line(4,5,12,11);line(12,11,7,15);break;
 case 'share':outline(1,5,14,9);b(1,3,6);b(1,4);b(7,4);b(4,9,8);b(9,7);b(10,8);b(9,11);b(10,10);break;
 case 'moon':b(6,1,4);b(4,2,4);b(3,3,4,2);b(2,5,4,6);b(6,9,2,2);b(3,11,10,2);b(5,13,6);b(8,10,6);b(13,9);plus(12,4);break;
 case 'handheld':
  // One pixel of space separates the illuminated screens from the casing.
  b(2,0,12);b(1,1,1,6);b(14,1,1,6);b(2,7,12);
  b(5,2,6,4);
  b(1,8,14);b(0,9,1,6);b(15,9,1,6);b(1,15,14);
  b(5,10,6,4);plus(2,11);b(12,12);b(13,10);break;
 case 'sliders':
  for(const [x,y] of [[4,3],[10,8],[6,13]]){
   b(1,y,x-2);outline(x-1,y-1,3,3);b(x+2,y,13-x)
  }
  break;
 case 'update':b(7,1,2,10);line(3,7,7,11);line(8,11,12,7);b(1,11,1,4);b(14,11,1,4);b(2,14,12);break;
 case 'save':cart();break;
 case 'shield':b(2,3,12);b(5,2,6);b(2,4,1,6);b(13,4,1,6);line(2,9,7,14);line(8,14,13,9);line(5,8,7,10);line(7,10,11,6);break;
 case 'chip':outline(3,3,10,10);outline(5,5,6,6);for(let j=4;j<13;j+=3){b(j,1,1,2);b(j,13,1,2);b(1,j,2);b(13,j,2)}break;
 case 'power':b(7,1,2,7);b(3,3,2);b(11,3,2);b(2,4);b(13,4);b(1,5,1,6);b(14,5,1,6);line(1,10,5,14);line(14,10,10,14);b(5,14,6);break;
 default:screen()
 }
 c.restore()
}

// Every shortcut points to the existing page. Changes made by either route
// use the same row object, including the emulator, volume and brightness.
const osGroups=[
 ['Games','pad','Choose an emulator and set game controls.',[
  ['Nintendo DS','ds','Default emulator, buttons and quick resume.'],
  ['SuperDrastic','chip','Graphics, sound and hotkeys for SuperDrastic.'],
  ['BananaDS','banana','Graphics and features for BananaDS.'],
  ['DS buttons','pad','Change the button assignments for DS games.'],
  ['Other systems','screen','Additional platforms and RetroArch options.']
 ]],
 ['Display & audio','music','Adjust the screens, sound and artwork.',[
  ['Screens','sun','Brightness and colours for both screens.'],
  ['Sound','music','Volume, menu sounds and speaker EQ.'],
  ['Look & sound','picture','Theme, home row, clock and boot animation.'],
  ['Scrape artworks','share','Choose game artwork and artwork sources.']
 ]],
 ['Connections','wifi','Set up wireless connections and sharing.',[
  ['Network','wifi','Turn Wi-Fi on or off and manage connections.'],
  ['Bluetooth','bt','Pair a controller or headphones.'],
  ['Wi-Fi networks','signal','Choose a sample wireless network.'],
  ['File sharing','share','File sharing on your local network.'],
  ['Home server','screen','Server and save sync preferences.']
 ]],
 ['Device','handheld','Power, saves, updates and recovery.',[
  ['System','sliders','Language, storage, hotkeys and system options.'],
  ['Sleep & power','moon','Lid, sleep, wake and LED settings.'],
  ['Save Manager','save','Manage backups and sample save files.'],
  ['Recovery','shield','Storage checks, repairs and rollback.'],
  ['Updates','update','Software updates and previous versions.'],
  ['Power','power','Restart and power options for the handheld.']
 ]]
];
const branchIndex=n=>osGroups.findIndex(a=>a[0]===n);
const isOsPage=()=>mode==='list'&&!layout();
function installFolio(){
 byKey.about.help='Folio DS for RG DS Plus. Based on BananaLinux (BananaOS 0.8.1). Copyright 2026 JorreFog and the Banana contributors. MIT license included with Folio DS.';
 const item=([name,icon,help])=>({...link(name,'tools',help),symbol:icon});
 data.Folio=osGroups.map(item);
 for(const [name,,,children] of osGroups){
  data[name]=children.map(item);
  for(const [dest] of children)if(!data[dest]?.length)throw Error('Missing settings page '+dest)
 }
 $('#jump').add(new Option('Folio','Folio'));
 // Exported help for Wi-Fi contained a snapshot of the old on/off state.
 byKey.wifi.help='Turn wireless networking on or off. Choose Network to see sample access points.'
}
function osContext(){
 const p=state(),item=selected(),root=p.name==='Folio',branch=branchIndex(p.name);
 const via=paths.map(t=>branchIndex(t.name)).find(i=>i>=0);
 const category=via??Math.max(0,osGroups.findIndex(a=>a[3].some(([n])=>n===paths[0].name)));
 const [name,symbol,,links]=osGroups[category];
 const key=links.find(([n])=>n===p.name)?.[1]||symbol;
 return {p,item,root,branch,category,name,key}
}
function osHelp(tint,symbol,title,subtitle,copy,expanded=false){
 clock();
 const h=expanded?120:32,y=176-h;
 if(!expanded){
  badge(U,'Settings',0,y-16);
  fill(U,48,y-16,208,16,'#333');fill(U,48,y-15,208,15,ramp(U,y-16,16,'#fff','#bbb'));
  text(U,title,52,y-8,198,14,'#222','left')
 }
 osIcon(U,symbol,tint,0,y);
 fill(U,48,y,208,16,'#333');fill(U,48,y+1,208,15,ramp(U,y,16,'#fff','#bbb'));
 text(U,subtitle,52,y+8,198,14,'#222','left');
 fill(U,48,y+16,208,h,'#fff');fill(U,49,y+17,206,h-2,'#252525');
 if(expanded){
  fill(U,0,y+48,256,h-32,'#252525');
  text(U,'Press Y to close',152,y+31,194,13,'#ddd');
  wrap(U,copy,5,y+48+(h-32)/2,246,9,13)
 }else wrap(U,copy,52,176,199,2,14)
}
function positions(index){
 // First tile opens directly above its parent. The others expand outwards.
 const cols=[0,1,2,3].sort((a,b)=>Math.abs(a-index)-Math.abs(b-index));
 return cols.flatMap(col=>[[32+48*col,72],[32+48*col,24]])
}
function drawOsHub({root,branch,p,item}){
 const tint=root?p.idx:branch,pt=positions(branch);
 osHelp(tint,item.symbol,root?'Settings   /   Folio':'Folio   /   '+p.name,item.label,item.help);
 grid(D);bars();footer(root?'Home':'Go back','Select');
 if(root)shoulder(true);
 p.born??=performance.now();
 const open=clamp((performance.now()-p.born)/235);
 const collapsed=root&&p.closing!==undefined;
 const spread=root?(collapsed?1-clamp((performance.now()-p.closing)/205):0):open;
 const travel=root&&!collapsed?open:1;
 for(let [i,[,icon]] of osGroups.entries()){
  D.globalAlpha=1-.82*spread;
  osIcon(D,icon,i,32+Math.round(48*i*travel),120)
 }
 D.globalAlpha=1;
 if(spread>0){
  const from=root?p.idx:branch,coords=root?positions(from):pt;
  for(let [i,[,symbol]] of osGroups[from][3].entries()){
   const [x,y]=coords[i],anchor=32+48*from;
   osIcon(D,symbol,from,Math.round(anchor+(x-anchor)*spread),Math.round(120+(y-120)*spread))
  }
 }
 if(open<1||collapsed&&spread>0){frameID=requestAnimationFrame(paint);return}
 const [x,y]=root?[32+48*p.idx,120]:pt[p.idx];
 cursor(x,y,48,48);
 if(performance.now()-slide<95)frameID=requestAnimationFrame(paint)
}
function osChoices(){
 const p=state(),editing=p.choice!==undefined;
 const labels=editing?selected().opts:items().map(i=>i.label);
 const perGame=editing&&p.name==='This game'&&p.idx===0;
 const cols=perGame||labels.some(s=>s.length>25)?1:2;
 const count=cols===1?4:6,index=editing?p.choice:p.idx;
 const page=Math.floor(index/count),total=Math.ceil(labels.length/count);
 const first=page*count,n=Math.min(count,labels.length-first);
 const rows=Math.ceil(n/cols),h=perGame?36:cols===1?30:36,gap=perGame?9:cols===1?5:10;
 const w=perGame?202:cols===1?222:110;
 let boxes=[];
 for(let i=0;i<n;i++){
  let x=cols===1||n===1?128-w/2:11+124*(i%2);
  let y=96-(rows*h+(rows-1)*gap)/2+Math.floor(i/cols)*(h+gap);
  boxes.push([x,y,w,h])
 }
 return {editing,labels,cols,count,index,page,total,first,boxes}
}
function osCopy(it){
 if(it.k==='wifi')return 'Wireless networking is '+current(it).toLowerCase()+'. Select to change it.';
 if(it.k==='nds_emulator')return 'Choose the default emulator for DS games.';
 const msg=it.help||'Select this option for details.';
 if(msg.length<=61)return msg;
 const short=msg.split(/[.!?] /)[0];
 if(short.length<60)return short+'.';
 return msg.slice(0,52).replace(/\s+\S*$/,'')+'...  Y More'
}
function drawOptions(ctx){
 const {p,item,category,key}=ctx;
 const {editing,labels,page,total,index,first,boxes}=osChoices();
 const currentLabel=editing?labels[index]:value(item);
 const caption=editing?item.label:p.name==='This game'?['This game','Library','Extras'][page]:p.name;
 const name=editing?item.label+'   /   '+currentLabel:item.label;
 let helpText=editing?'Choose a value. Press A to confirm or B to cancel.':osCopy(item);
 if(p.info)helpText=item.help||item.label;
 if(gamePage(p))drawGameTop(p,item,helpText);
 else osHelp(category,key,'Folio   /   '+caption,name,helpText,p.info);
 grid(D,true);bars();
 text(D,caption,7,12,total>1?113:182,14,'#fff','left');
 if(total>1){
  plate(D,126,3,25,18);text(D,'<',138,12,20,16);
  text(D,(page+1)+' / '+total,172,12,39,13,'#fff');
  plate(D,194,3,25,18);text(D,'>',206,12,20,16)
 }
 if(p.info){plate(D,222,3,29,18);text(D,'Close',236,12,26,12)}else keyControl('Y','?',222,3,29,18,12);
 boxes.forEach(([x,y,w,h],i)=>{
  const idx=first+i,label=labels[idx],r=items()[idx];
  const v=editing?'':r.detail||value(r);
  plate(D,x,y,w,h,editing&&idx===item.at);
  if(!editing&&p.name==='Recovery'){
   const symbol=['sliders','save','picture','sliders','update','share','power','power'][idx];
   osIcon(D,symbol,[3,3,1,0,3,2,3,3][idx],x+5,y+7,22);
   text(D,idx===2?'Restore theme':label,x+30,y+h/2,w-34,12,[2,6,7].includes(idx)?'#97233c':'#222','left');
   return
  }
  const mid=x+w/2;
  if(editing&&idx===item.at&&!(p.name==='This game'&&p.idx===0)){
   fill(D,x+5,y+h/2-2.5,5,5,accent())
  }
  if(editing&&p.name==='This game'&&p.idx===0){
   // A check marks the committed selection. Brackets follow the pending choice.
   const cy=y+h/2;
   fill(D,x+10,cy-7,14,14,'#535353');fill(D,x+11,cy-6,12,12,'white');
   if(idx===item.at){
    for(let j=0;j<4;j++)fill(D,x+12+j,cy-1+j,2,2,accent());
    for(let j=0;j<7;j++)fill(D,x+15+j,cy+2-j,2,2,accent())
   }
   text(D,label,x+33,cy,idx?156:97,16,'#222','left');
   if(!idx)text(D,current(byKey.nds_emulator),x+w-8,cy,65,12,'#375778','right');
   return
  }
  if(v){
   text(D,label,mid,y+h/2-6,w-8,13);
   text(D,v,mid,y+h/2+7,w-8,13,'#375778')
  }else if(label.length>17&&w<150)wrap(D,label,mid,y+h/2,w-10,2,13,'#222','center');
  else text(D,label,mid,y+h/2,w-(editing?22:9),14)
 });
 bracket(...boxes[index-first],2);
 footer(editing?'Cancel':'Go back',editing?'Confirm':item.kind===3?'Info':'Select')
}
function drawOsPage(){
 const ctx=osContext(),hub=ctx.root||ctx.branch>=0;
 const {p,item}=ctx;
 if(hub)drawOsHub(ctx);
 else if(p.typing)drawInput(p);
 else if(isTool(p))drawTool(p);
 else if(isPercent(p,item))drawPercent(ctx);
 else drawOptions(ctx);
 if(hub)panelID='';
 else{
  const view=osChoices();
  revealPanel(['options',p.name,p.typing?'keyboard':isTool(p)?(p.actions?'actions':p.dirs?.length||0):view.editing?p.idx:'list',view.page].join('/'))
 }
 const label=p.choice===undefined?value(item):item.opts[p.choice];
 const live=[p.name,item.label,label].filter(Boolean).join(', ');
 if($('#live').textContent!==live)$('#live').textContent=live;
 const tip=!p.typing&&isTool(p)?toolTip(p):p.info?'Y or B closes the help panel.':p.name==='This game'&&p.idx===0&&!p.typing?(item.kind===3?item.help:p.choice===undefined?'L/R turns pages. Find Companion on Extras. Choose Emulator to override the default.':'The check shows the saved choice. Press A to confirm or B to cancel.'):ctx.root?'Press L or tap DS to return to the original settings. B returns Home.':p.typing?'Type sample text. Enter confirms and Esc cancels.':isPercent(p,item)?'Use the arrows to adjust. Press A to confirm or B to cancel.':hub?'Choose an icon. The upper screen describes it. B goes back one level.':
  p.choice!==undefined?'Choose a value, then press A to confirm. B cancels the change.':
  'Tap an option to open it. Y shows details. Turn pages with L and R or the arrows above.';
 if($('#tip').textContent!==tip)$('#tip').textContent=tip;
 const n=paths[0].name;
 for(const b of document.querySelectorAll('nav button'))b.setAttribute('aria-current',String(b.textContent===n));
 $('#anbernic').setAttribute('aria-pressed',String(n==='In-game menu'))
}
function osActivate(){
 const p=state(),r=selected();p.info=false;
 if(p.choice!==undefined){
  if(r.field)return confirmGameChoice(p,r);
  if(r===byKey.timezone)setRegion(p.choice);else r.at=p.choice;

  delete p.choice;update();cue('confirm');paint();return
 }
 if(!r.sub&&!r.run&&r.kind<=2&&r.opts.length>1&&r.k!=='theme'){
  p.choice=r.at;cue('group');return paint()
 }
 if(r.kind===3&&!r.run&&!r.sub){p.info=true;cue('group');return paint()}
 selection=null;
 return change()
}
function osKey(k){
 const {p,root,branch}=osContext();
 $('#toast').replaceChildren();
 if(p.typing){
  if(k==='b')return type(typed.length?'Erase':'Cancel');
  if(k==='a')return inputKey(kbd);
  if(k==='x')return type('SHIFT');
  if(k==='y')return type('SPACE');
  if(k==='l')return inputKey(41);
  if(k==='start')return type('Confirm');
  kbd=direction(keys.map(t=>[t.x+t.w/2,t.y]),kbd,k);cue('scroll');return paint()
 }
 if(isTool(p))return toolKey(p,k);
 if(root&&k==='l')return changeSettingsPage(false);
 if(root&&k==='r')return;
 if(p.info&&(k==='a'||k==='y')){p.info=false;cue('back');return paint()}
 if(k==='b'){
  if(root){cue('back');return showHome()}
  if(p.info){p.info=false;cue('back');return paint()}
  if(p.choice!==undefined){delete p.choice;cue('back');return paint()}
  if(branch>=0&&paths.length>1)paths[paths.length-2].closing=performance.now();
  selection=null;return back(root||branch>=0?'collapse':'back')
 }
 if(k==='start')return showHome();
 if(k==='m')return pauseMenu();
 if(k==='a')return osActivate();
 if(root||branch>=0){
  if(root&&['left','l','right','r'].includes(k))p.idx=(p.idx+(['left','l'].includes(k)?3:1))%4;
  else if(!root)p.idx=direction(positions(branch).slice(0,items().length),p.idx,k);
  delete p.closing;
 }else{
  if(k==='y'){p.info=!p.info;cue('scroll');return paint()}
  if(isPercent(p,selected())){
   const by={left:-1,right:1,up:1,down:-1}[k];
   if(!by)return;
   p.choice=Math.max(0,Math.min(selected().opts.length-1,p.choice+by));
   cue(by>0?'up':'down');return paint()
  }
  const {index,count,labels,cols,editing}=osChoices();
  let delta={left:-1,right:1,up:-cols,down:cols,l:-count,r:count}[k];
  if(delta===undefined)return;
  let next=Math.max(0,Math.min(labels.length-1,index+delta));
  if(editing)p.choice=next;else p.idx=next;
  p.info=false
 }
 cue('scroll');paint()
}
function osTap(x,y,swipe){
 const {p,root,branch}=osContext();
 if(!p.typing&&isTool(p))return toolTap(p,x,y,swipe);
 if(p.typing&&y>=168)return osKey(x<49?'b':x<89?'x':x<145?'y':'start');
 if(root&&y<24&&x<=68)return osKey('l');
 if(y>=168)return osKey(x<128?'b':'a');
 const inside=([a,b,w=48,h=48])=>x>=a&&x<a+w&&y>=b&&y<b+h;
 if(p.typing){
  const i=keys.findIndex(r=>inside([r.x,r.y,r.w,23]));
  if(i>=0)inputKey(i);return
 }
 if(isPercent(p,selected())){
  if(inside([80,32,96,32]))return osKey('up');
  if(inside([80,112,96,32]))return osKey('down');
  return
 }
 if(root||branch>=0){
  if(!root&&y>=120)return osKey('b');
  const boxes=root?osGroups.map((_,i)=>[32+i*48,120]):positions(branch).slice(0,items().length);
  const idx=boxes.findIndex(inside);
  if(idx>=0){p.idx=idx;return osActivate()}
  return
 }
 const {boxes,first,editing,total}=osChoices();
 if(Math.abs(swipe)>55)return osKey(swipe<0?'r':'l');
 if(y<24){
  if(x>=220)return osKey('y');
  if(total>1&&x>=124)return osKey(x<172?'l':'r');
  return
 }
 const i=boxes.findIndex(inside);if(i<0)return;
 p.info=false;
 if(editing){p.choice=first+i;cue('scroll');return paint()}
 p.idx=first+i;return osActivate()
}

function isPercent(p,r){
 return p.choice!==undefined&&r.opts.every(s=>/^\d+%$/.test(s))
}
function drawPercent({p,item,category,key}){
 const val=item.opts[p.choice],digits=val.slice(0,-1);
 osHelp(category,key,p.name,item.label,p.info?item.help:'Use the arrows to adjust the level.',p.info);
 grid(D);bars();footer('Cancel','Confirm');stepper(80,96);
 fill(D,80,64,96,48,accent());
 number(digits,128-(digits.length*4-1)*3,73,6,'white');
 text(D,val,128,155,96,14)
}
openKeys=function(name,accept){
 typed='';kbd=10;keyset=0;
 const secret=state().name==='Wi-Fi networks'||/password|pin|secret/i.test(name);
 state().typing={name,accept,secret,max:secret?63:name==='DS name'?10:26};cue('group');paint()
};
function endOsText(save){
 const target=state().typing;
 if(save&&target.secret&&state().name==='Wi-Fi networks'&&typed.length<8)return toast('Use at least 8 sample characters.');
 if(save&&!target.allowEmpty&&!typed.trim())return toast('Enter sample text first.');
 delete state().typing;
 if(save)target.accept(typed.trim());
 typed='';cue(save?'confirm':'back');paint()
}
