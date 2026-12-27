// Offline walkthrough. The handheld reads live data from either emulator.
// Use the same 256 x 192 layout, selection brackets and stylus surface as Home.
const companionTabs=['Status','Guide','Sketch'];
const pencil=surface(296,114);
let companionTab=0,orchardDemo=false,companionShown=false,sheet=0,guideSheets=[],trail=null,historyInk=[];
const pokemonId=id=>/^(ADA|APA|CPU|IPK|IPG|IRB|IRA|IRE|IRD)[ESO]$/.test(gameCode(id));
function companionEnabled(id){
 const choice=gamePrefs.get(id)?.companion;
 if(choice==='Off')return false;
 const base=current(byKey.nds_companion);
 return choice==='On'||base==='All games'||(base==='Pokémon only'&&pokemonId(id))
}
function companionName(){return 'Companion / '+(companionShown?companionTabs[companionTab]:'Game')}
function previewCompanion(demo){
 orchardDemo=demo;companionShown=false;companionTab=sheet=0;trail=null;historyInk=[];
 pencil.clearRect(0,0,296,114);
 const manual=demo?"Star Orchard\nCatch twelve falling stars.\nUse Left and Right to move.\nHold A to move faster.\nAfter six catches, stars fall faster.":localArt.get(game)?.guide||(!game?
 'First circuit\n\nKeep left at the lighthouse.\nTake the fork by the pier.\nLook for the yellow flag.\n\nSecond circuit\n\nKeep a boost for the hill.\nTurn after the bridge.':'');
 const rows=[];font(D,13);
 for(const section of manual.split(/\r?\n/)){
  let line='';
  for(const word of section.split(/\s+/)){
   if(line&&D.measureText(line+' '+word).width>217){rows.push(line);line=''}
   line+=(line?' ':'')+word
  }
  rows.push(line)
 }
 guideSheets=[];
 if(manual)while(rows.length)guideSheets.push(rows.splice(0,6));
 step=-1;enter('companion')
}
function drawCompanion(){
 const sample=orchardDemo||game<scenes.length;
 const cover=orchardDemo?photos['orchard-top']:coverFor(game,'top')||scenes[game];
 if(cover){U.imageSmoothingEnabled=false;U.drawImage(cover,0,0,256,192)}
 else{grid(U,true);U.drawImage(cardFace(game),72,32,112,124)}
 if(!orchardDemo){
  fill(U,0,172,256,20,'#132339e0');text(U,emulatorFor(game),6,182,110,14,'white','left');
  text(U,'Preview',248,182,96,13,'white','right')
 }
 grid(D,true);
 if(!companionShown){
  const lowerArt=orchardDemo?photos['orchard-bottom']:coverFor(game,'bottom');
  if(lowerArt)D.drawImage(lowerArt,0,0,256,192);
  else{
   plate(D,26,34,204,123);gameIcon(D,game,108,46,40);
   wrap(D,gameTitle(game),128,107,184,2,17,'#222','center');
   text(D,'Game preview',128,139,190,13,'#435c74')
  }
  // The overlay reserves the inner corner for notification counts.
  const rows=/* companion pixels */[], colors={'#':'#20283b',W:'#fff',S:'#96afc3',B:'#315887',L:'#84d9ed',Y:'#ffdc35'};
  D.save();D.resetTransform();
  rows.forEach((row,j)=>[...row].forEach((code,i)=>{
   if(code==='.')return;
   const edge=k=>Math.floor(k*70/20);
   fill(D,951+edge(i),3+edge(j),edge(i+1)-edge(i),edge(j+1)-edge(j),colors[code])
  }));D.restore();
  return
 }
 bars();text(D,orchardDemo?'Star Orchard':gameTitle(game),7,12,180,15,'white','left');
 plate(D,194,2,59,22);text(D,'Game',223,13,54,14);
 const box=(x,y,w,h,label,active=false)=>{
  plate(D,x,y,w,h,active);if(active){fill(D,x+2,y+2,w-4,h-4,'#e0edfb');bracket(x,y,w,h)}
  text(D,label,x+w/2,y+h/2,w-5,14)
 };
 const tall=companionTab===0;
 fill(D,7,30,242,tall?125:96,'#333');fill(D,8,31,240,tall?123:94,'white');
 if(tall){
  const sec=Math.floor(elapsed()/1000);
  const fields=[['Game card',gameCode(game)],[emulatorFor(game)==='SuperDrastic'?'Display time (est.)':'Emulated time',two(Math.floor(sec/3600))+':'+two(Math.floor(sec/60)%60)+':'+two(sec%60)],[emulatorFor(game)==='SuperDrastic'?'Display FPS':'Frames per second',sample?'60':'--']];
  if(orchardDemo)fields.splice(0,fields.length,['Game card','FORC'],['Stars caught','0'],['Stars left','12'],['Basket position','128']);
  else if(game===0)fields.push(['Lap','2 / 3'],['Points','564']);
  fill(D,8,31,240,22,'#e0ebf4');
  fields.forEach(([name,v],i)=>{
   let y=42+i*20;
   text(D,name,16,y,134,14,'#252932','left');text(D,v,197,y,89,14,'#305980')
  });
  fill(D,14,92,228,1,'#c5c9d0');
  if(!sample)wrap(D,localArt.get(game)?.revision===0&&['A2DE','C2SE','C2SP'].includes(gameCode(game))?'Experimental reader matched. Live data needs the emulator.':pokemonId(game)?'Supported Pokémon editions use the original companion on the handheld.':'Hardware readings require a running game.',128,117,219,3,13,'#38485b','center');
  text(D,sample?'Sample readings':'Preview only',128,144,220,12,'#536c82')
 }else{
  if(companionTab===1){
   if(guideSheets.length)guideSheets[sheet].forEach((s,i)=>text(D,s,16,40+i*14,222,13,'#222','left'));
   else wrap(D,'Place a .txt or .md guide with the same name beside the game.',128,79,214,4,14,'#222','center')
  }else{
   for(let y=45;y<124;y+=13)fill(D,10,y,236,1,'#d6e6f5');
   fill(D,24,34,1,91,'#f4b5b5');D.drawImage(pencil.canvas,10,34,236,91)
  }
  const reading=companionTab===1;
  box(7,130,59,24,reading?'Previous':'Undo');
  box(190,130,59,24,reading?'Next':'Clear');
  text(D,reading?(sheet+1)+' / '+Math.max(1,guideSheets.length):'This session only',128,142,118,13)
 }
 companionTabs.forEach((t,i)=>box(4+83*i,161,81,27,t,i===companionTab))
}
function companionBtn(k){
 if(k==='m'){
  companionShown=false;trail=null;
  if(orchardDemo){bindSampleGame('SuperDrastic',true);return legacy('In-game menu')}
  return legacy('In-game menu',true)
 }
 if(k==='b'&&!companionShown){cue('back');return openShelf(0,game)}
 if(k==='b'||k==='open'){companionShown=!companionShown;cue(companionShown?'group':'back')}
 else if(companionShown&&['left','l','right','r'].includes(k)){
  companionTab=(companionTab+(['left','l'].includes(k)?2:1))%3;cue('scroll')
 }else if(companionShown&&['x','y'].includes(k))return companionTool(k==='x');
 paint()
}
function rememberInk(){
 if(historyInk.length>=12)historyInk.shift();
 historyInk.push(pencil.getImageData(0,0,296,114))
}
function companionTool(right){
 if(companionTab===1)sheet=Math.max(0,Math.min(guideSheets.length-1,sheet+(right?1:-1)));
 if(companionTab===2){
  if(right){rememberInk();pencil.clearRect(0,0,296,114)}
  else if(historyInk.length)pencil.putImageData(historyInk.pop(),0,0)
 }
 cue('scroll');paint()
}
function companionTap(x,y){
 if(!companionShown)return;
 if(y<26&&x>193)return companionBtn('b');
 if(y>=160){companionTab=Math.min(2,Math.floor(x/85));cue('scroll');paint();return}
 if(companionTab&&y>=129&&y<155&&(x<66||x>189))companionTool(x>189)
}
function pencilPoint(e,start){
 if(mode!=='classic'||scene!=='companion'||!companionShown||companionTab!==2)return;
 const [a,b]=point(e), x=Math.floor((a/2.5-10)*296/236), y=Math.floor((b/2.5-34)*114/91);
 if(x<0||x>=296||y<0||y>=114){trail=null;return}
 if(start){rememberInk();trail=[x,y];cue('key')}
 if(!trail)return;
 pencil.strokeStyle='#252932';pencil.fillStyle='#252932';pencil.lineWidth=2;pencil.lineCap='round';
 pencil.beginPath();pencil.moveTo(...trail);pencil.lineTo(x,y);pencil.stroke();pencil.fillRect(x,y,2,2);
 trail=[x,y];paint()
}
screens[1].addEventListener('pointerdown',e=>{
 if(mode!=='classic'||scene!=='companion')return;
 const [a,b]=point(e),x=a/2.5,y=b/2.5;
 if((!companionShown&&x>=226&&y<30)||(companionShown&&x>=234.25&&y<21.75)){
  pointer=null;companionBtn(companionShown?'b':'open');return
 }
 pencilPoint(e,true)
});
screens[1].addEventListener('pointermove',e=>{if(trail&&e.buttons)pencilPoint(e,false)});
for(const event of ['pointerup','pointercancel'])screens[1].addEventListener(event,()=>trail=null);
