const shelves=['All games','Favorites','Recent'];
const reduced=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
let motion=null,inserted=false,focusGames=new Map();
const chooseRows=()=>shelf===1?[...starred]:shelf===2?[...recents]:allGames();
function resetCards(){
 motion=null;inserted=false;focusGames.clear();labels.clear();localArt.clear();gamePrefs.clear();coverFiles.clear();cardShaders.clear();
 names.splice(scenes.length);$('#fileNote').textContent=''
}
function libraryLabel(){
 return 'Game Library / '+shelves[shelf]+' / '+(libraryRows.length?displayName(game):'No games')
}
function openShelf(n,at){
 motion=null;inserted=false;shelf=n;libraryRows=chooseRows();
 game=at??focusGames.get(n)??recents[0];if(!libraryRows.includes(game))game=libraryRows[0]??0;
 if(!reduced())motion={effect:'open',start:performance.now(),duration:250};
 step=-1;cue('group');enter('library')
}
function animateCard(effect,duration,by=0){
 motion=reduced()?null:{effect,duration,by,start:performance.now()};paint()
}
function playCard(){
 if(!libraryRows.length)return;
 const id=game;
 function open(){
  if(scene!=='library'||mode!=='classic')return;
  motion=null;inserted=true;game=id;
  recents=[id,...recents.filter(i=>i!==id)];if(companionEnabled(game))return previewCompanion(false);legacy('In-game menu',true)
 }
 if(reduced())return open();
 cue('group');animateCard('in',540);timers.push(setTimeout(open,540))
}
function returnToCards(){
 if(!inserted)return;
 inserted=false;if(!reduced())motion={effect:'out',duration:400,start:performance.now()}
}
function drawCards(idx){
 const t=motion?clamp((performance.now()-motion.start)/motion.duration):1;
 const effect=motion?.effect,smooth=a=>a*a*(3-2*a);
 const swipe=effect==='slide'?motion.by*(1-smooth(t)):0;
 const drop=effect==='in'?(t<.25?-8*smooth(t*4):-8+170*smooth(clamp((t-.25)/.63))):
  effect==='out'?162*(1-smooth(clamp(t/.73)))-6*Math.sin(Math.PI*t):effect==='open'?26*(1-t)**3:0;
 if(t===1&&effect!=='in')motion=null;
 const len=libraryRows.length;
 grid(U,true);
 fill(U,0,0,256,17,accent());fill(U,0,0,256,16,ramp(U,0,16,'#fff7','#fff0'));
 fill(U,0,16,256,1,'#424242');
 text(U,'Nintendo DS',6,8,131,14,'white','left');
 text(U,len?(idx+1)+' / '+len:'0 / 0',249,8,97,13,'white','right');
 fill(U,0,161,256,22,ramp(U,161,22,'#0000','#0002'));
 fill(U,52,177,152,11,'#787b83');fill(U,53,178,150,9,'white');fill(U,55,179,146,8,'#28292c');
 U.save();U.beginPath();U.rect(0,17,256,167);U.clip();
 const cards=[];
 for(let d=-2-Math.ceil(Math.abs(swipe));d<=2+Math.ceil(Math.abs(swipe));d++){
  if(len<3&&(idx+d<0||idx+d>=len))continue;
  const pos=d+swipe,weight=1-clamp(Math.abs(pos));if(Math.abs(pos)>1.7)continue;
  cards.push({weight,pos,id:libraryRows[((idx+d)%len+len)%len]})
 }
 for(const {weight,pos,id} of cards.sort((a,b)=>a.weight-b.weight)){
  const w=Math.round(85+37*weight),h=Math.round(w*104/96);
  const x=Math.round(128-w/2+pos*117),y=Math.round(167-h+weight*drop);
  fill(U,x+3,y+4,w,h,'#16172335');
  U.drawImage(cardFace(id),x,y,w,h);
  if(weight<1)fill(U,x,y,w,h,'rgba(247,248,249,'+(.31*(1-weight))+')')
  // The hardware theme's star belongs to the moving card, including its neighbors.
  if(starred.has(id)){
   const size=Math.round(18+6*weight);
   art(U,'favorite',x+w-Math.round(size*.69),y-6,size)
  }
 }
 U.restore();
 fill(U,0,184,256,8,'#92949b');fill(U,0,185,256,7,ramp(U,185,7,'white','#bbb'))
}
function bannerLines(id){
 if(gamePrefs.get(id)?.title)return [displayName(id)];
 const meta=localArt.get(id);
 if(meta?.lines?.length)return meta.lines;
 return meta?[names[id]]:[names[id],'Folio DS']
}
function gameDetails(){
 const lines=bannerLines(game);
 const core=emulatorFor(game);
 // One stationary DS panel. Only the upper-screen cartridge rail moves.
 const x=29,y=34,w=198,h=124;
 plate(D,x,y,w,h);
 fill(D,x+3,y+3,w-6,95,ramp(D,y,95,'#fff','#f1f1f1'));
 gameIcon(D,game,108,41,40);
 // Native DS banners already contain the intended title and credit breaks.
 if(lines.length===3){
  text(D,lines[0],128,89,184,17);
  text(D,lines[1],128,105,184,17)
 }else wrap(D,lines[0],128,lines.length===2?97:105,184,2,19,'#1c1c1c','center');
 if(lines.length>1)text(D,lines.at(-1),128,120,180,14,'#424242');
 fill(D,32,132,192,1,'#aaa');fill(D,32,133,192,1,'white');
 fill(D,121,135,1,18,'#aaa');fill(D,122,135,1,18,'white');
 text(D,'NTR-'+gameCode(game),76,144,82,13,'#393939');
 text(D,core,173,144,93,14);
 bracket(x,y,w,h,2);
 if(libraryRows.length>1){
  for(const dir of [-1,1])for(let j=-9;j<=9;j++){
   const left=dir<0?8+Math.abs(j):244-Math.abs(j);
   fill(D,left,96+j,4,1,'#65676b')
  }
 }
}
function drawLibrary(){
 libraryRows=chooseRows();
 if(!libraryRows.includes(game))game=libraryRows[0]??0;
 const idx=libraryRows.indexOf(game);
 if(idx>=0){focusGames.set(shelf,game);drawCards(idx)}
 else{
  motion=null;grid(U,true);plate(U,17,41,222,110);art(U,'favorite',110,49,36);
  text(U,'No favorites yet.',128,101,200,17);
  text(U,'Press Y on a game to add it.',128,125,206,14)
 }
 grid(D);bars();
 keyBadge(D,'L',10,12);keyBadge(D,'R',219,12);
 for(let i=0;i<3;i++){
  const x=20+i*64;
  if(shelf===i)plate(D,x,3,63,18);
  text(D,shelves[i],x+31,12,60,13,shelf===i?'#222':'white')
 }
 plate(D,231,2,23,20);art(D,'search',234,4,16);
 if(idx<0)text(D,'No games here.',128,96,208,16);
 else gameDetails();
 ['Back',starred.has(game)&&idx>=0?'Unstar':'Star','Options','Play'].forEach((t,i)=>{
  if(i===0||idx>=0)keyControl('BYXA'[i],t,2+64*i,171,60,19,13)
 })
}
function moveCard(by){
 const n=libraryRows.length;if(n<2)return;
 const i=libraryRows.indexOf(game);
 game=libraryRows[(i+by+n)%n];
 cue('scroll');animateCard('slide',220,n===2?libraryRows.indexOf(game)-i:by)
}
function browse(k){
 if(motion?.effect==='in'&&k!=='b')return;
 if(k==='b'){motion=null;cue('back');return showHome()}
 if(k==='select'){motion=null;return legacy('Search')}
 if(k==='l'||k==='r')return switchShelf((shelf+(k==='l'?2:1))%3);
 if(!libraryRows.length)return;
 if(k==='a'||k==='start')return playCard();
 if(k==='x'){motion=null;return legacy('This game',true)}
 if(k==='y'){
  const idx=libraryRows.indexOf(game);
  starred.has(game)?starred.delete(game):starred.add(game);
  if(shelf===1)game=[...starred][Math.min(idx,starred.size-1)]??0;
  cue('fav');return paint()
 }
 if(['up','down','left','right'].includes(k))moveCard(['up','left'].includes(k)?-1:1)
}
function libraryTouch(x,y,swipe){
 if(motion?.effect==='in')return;
 if(Math.abs(swipe)>46)return moveCard(swipe<0?1:-1);
 if(y<24){
  if(x<19)return browse('l');if(x>=231)return browse('select');
  if(x>=212)return browse('r');return switchShelf(Math.max(0,Math.floor((x-20)/64)))
 }
 if(y>=168)return browse(['b','y','x','a'][Math.floor(x/64)]);
 if(!libraryRows.length||y<34||y>=158)return;
 if(x<29||x>=227)return moveCard(x<29?-1:1);
 browse('a')
}
// The shell reports vertical travel. Catch horizontal drags before a release
// over the details panel could accidentally launch the highlighted game.
const priorRelease=screens[1].onpointerup;
screens[1].onpointerup=e=>{
 if(mode==='classic'&&scene==='library'&&pointer){
  const [x,y]=point(e),dx=x-pointer[0],dy=y-pointer[1];
  if(Math.abs(dx)>46&&Math.abs(dx)>Math.abs(dy)){
   pointer=null;browse(dx<0?'right':'left');return
  }
 }
 priorRelease(e)
};
const oldWheel=screens[1].onwheel;
screens[1].onwheel=e=>{
 if(mode!=='classic'||scene!=='library')return oldWheel(e);
 e.preventDefault();browse(e.deltaY>0?'down':'up')
};
const gamePrefs=new Map();
// Same precedence as run-nds. An unset override follows future system changes.
function emulatorFor(id){
 if(localArt.get(id)?.dsiOnly)return 'BananaDS';
 return gamePrefs.get(id)?.emulator||current(byKey.nds_emulator)
}
// @per-game
function switchShelf(n){
 const next=n===1?[...starred]:n===2?recents:null;
 openShelf(n,!next||next.includes(game)?game:undefined)
}
