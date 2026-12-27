// Settings for the current cartridge. Store names, not offsets into a changing
// list of shaders. No choice here writes to the global emulator rows.
const inherit='As in Settings';
const artSources=['System','As fetched','libretro','TwilightBoxart','IGDB'];
const cardShaders=new Set();
const tuning=['emulator','shader','scale','mic','companion','threads','timing','speed'];
const gamePages=['This game','Performance','Guide','Achievements','Find box art','Remove game'];
const gamePage=p=>gamePages.includes(p.name);
function gameData(id=game){
 if(!gamePrefs.has(id))gamePrefs.set(id,{});
 return gamePrefs.get(id)
}
function displayName(id){return gamePrefs.get(id)?.title||names[id]}
function allGames(){
 const ids=names.map((_,i)=>i).filter(i=>!gamePrefs.get(i)?.removed);
 const sortName=i=>gamePrefs.get(i)?.sort||displayName(i);
 if(ids.some(i=>gamePrefs.get(i)?.sort||gamePrefs.get(i)?.title))
  ids.sort((a,b)=>sortName(a).localeCompare(sortName(b),'en',{numeric:true,sensitivity:'base'}));
 return ids
}
function gameTitle(id){
 const parts=bannerLines(id);
 return parts.length===3?parts.slice(0,2).join(' '):parts[0]
}
function gameChoice(field,title,opts,help,base){
 const r=row(title,'nds',help,null,opts);
 r.field=field;r.base=base;
 r.at=Math.max(0,opts.indexOf(gameData()[field]));
 return r
}
function setGameText(field,title,help){
 const p=gameData();
 const r=row(title,'book',help,()=>editEntry(title,p[field],value=>{
  p[field]=value;labels.delete(game);loadGameOptions()
 }));
 r.detail=p[field]||'Default';return r
}
function editEntry(title,initial,accept){
 openKeys(title,accept);
 state().typing.allowEmpty=true;
 typed=(initial||'').slice(0,26);paint()
}
function gameLink(name,label,help){
 return link(label,'nds',help,name)
}
function confirmAction(title,description,ok){
 data.Confirm=[row('Cancel','tools',description,()=>back()),row(title,'tools',description,()=>{back('confirm');ok();paint()})];
 openPage('Confirm')
}
function openGuide(){
 const lines=localArt.get(game)?.guide||'Select a .txt or .md file with the same name as your game under Try your games & artwork.';
 const pages=[];let rows=[];
 font(U,14);
 for(const para of lines.split(/\r?\n/)){
  let line='';
  for(const word of para.split(/\s+/)){
   if(U.measureText(line+' '+word).width>230&&line){rows.push(line);line=''}
   line+=(line?' ':'')+word
  }
  rows.push(line)
 }
 while(rows.length)pages.push(rows.splice(0,9));
 data.Guide=pages.map((lines,i)=>({...row('Page '+(i+1),'book','Use the arrows to read.',()=>osKey('right')),lines}));
 openPage('Guide')
}
function loadGameOptions(){
 const p=gameData(),locked=localArt.get(game)?.dsiOnly,banana=emulatorFor(game)==='BananaDS';
 const system=k=>current(byKey[k]);
 const override=(key,title,options,help,base)=>gameChoice(key,title,[inherit,...options],help,base);
 const emu=locked?row('Emulator','nds','This DSi-only game requires BananaDS.',null,['BananaDS']):
  override('emulator','Emulator',byKey.nds_emulator.opts,'Choose an emulator for this game only.',system('nds_emulator'));
 if(locked)emu.kind=3;
 const shaderKey=banana?'kms.shader':'DSFLIP_SHADER';
 const mic=banana?(system('mic.source')==='Off'?'Off':system('mic.threshold')):system('DSHOOK_MIC_THRESH');
 const favorite=gameChoice('favorite','Favorite',['Off','On'],'Show this cartridge in Favorites.');
 favorite.at=Number(starred.has(game));
 data['This game']=[
  emu,
  override('shader','Shader',[...byKey[shaderKey].opts,...Array.from(cardShaders).sort()],'Change the picture during this game only.',system(shaderKey)),
  override('scale','3D resolution',byKey['render.scale'].opts,'SuperDrastic draws up to 2x. Higher scales are experimental on BananaDS.',system(banana?'render.scale':'hires_3d')),
  override('mic','Microphone',['Low','Medium','High','Off'],'High hears quieter sounds. Off disables input.',mic),
  gameLink('Performance','Performance',banana?'Timing and emulated DS CPU speed.':'Threaded 3D for SuperDrastic.'),
  favorite,
  setGameText('title','Name','Edit the displayed title. Clear it to restore.'),
  setGameText('sort','Sort title','Sort by another name in All games.'),
  gameChoice('top','Box art, top',artSources,'Use a matching local cover for the cartridge.'),
  gameChoice('bottom','Box art, bottom',artSources,'Choose the image on the game details panel.'),
  row('Find box art','search','Match a local image by name. Offline only.',findArt),
  row('Guide','book','Read a matching text or Markdown guide.',openGuide),
  override('companion','Companion',['On','Off'],'Tap the top-right icon during play. The game keeps running.',system('nds_companion')),
  gameLink('Achievements','Achievements','Preview the achievement list for this game.'),
  gameLink('Save actions','Save Manager','Manage sample copies for this game.'),
  gameChoice('sync','Save sync',['On','Off'],'RomM demo only. Off keeps progress local.'),
  row('Reset overrides','tools','Keep your art and saves.',()=>confirmAction('Reset settings','Clear emulator and gameplay overrides for this title?',()=>{
   for(const field of tuning)delete p[field];loadGameOptions();bindSampleGame(emulatorFor(game))
  })),
  gameLink('Remove game','Delete game','Preview removal only. No files are touched.')
 ];
 data.Performance=banana?[
  override('timing','Timing',['Accurate','Fast','Fast, DSi CPU'],'Try Accurate if a game freezes or loses graphics.',system('core.slice')),
  override('speed','DS CPU speed',byKey['core.arm9_mhz'].opts,'Emulated speed only. Higher speeds can break games.',system('core.arm9_mhz'))
 ]:[override('threads','Threaded 3D',['On','Off'],'Off can help games with rendering errors.',system('threaded_3d'))];
 data.Achievements=game>=scenes.length?[row('No cached list','star','This offline demo has no account connection.')]:
  ['First steps','Halfway there','Final challenge'].map((n,i)=>row(n,'star',(i===0?'Unlocked':'Locked')+' in the sample list. No account is connected.'));
 data['Remove game']=['Keep saves and art','Include saves and art'].map((s,i)=>row(s,'tools','Simulated only. Files on disk are untouched.',()=>{
  if(allGames().length===1)return toast('Keep one card in the preview.');
  confirmAction('Remove preview card',s+'? Only this demo changes.',()=>{
   p.removed=true;starred.delete(game);recents=recents.filter(id=>id!==game);
   if(!recents.length)recents=[allGames()[0]];
   if(i){localArt.delete(game);labels.delete(game);clearSampleSlots(game)}
   refreshGameSearch();openShelf(0)
  })
 }));
 refreshGameSearch()
}
function refreshGameSearch(){
 const ids=allGames();
 data.Search=[row('Type a title','search','Search the DS library.',()=>openKeys('Search',q=>{
  const id=ids.find(i=>[displayName(i),names[i],gameTitle(i)].some(t=>normalize(t).includes(normalize(q))));
  if(id===undefined)return toast('No results');openShelf(0,id)
 })),...ids.map(id=>row(displayName(id),'nds','Show this game.',()=>openShelf(0,id)))]
}
function storeGameOptions(item){
 const p=gameData(),k=item.field;
 if(!k)return;
 if(k==='favorite'){if(item.at)starred.add(game);else starred.delete(game)}
 else if(item.at)p[k]=current(item);else delete p[k];
 if(k==='emulator')bindSampleGame(emulatorFor(game));
 if(k==='top')labels.delete(game);
 loadGameOptions()
}
function applyGameChoice(p,item){
 item.at=p.choice;delete p.choice;storeGameOptions(item);cue('confirm');paint()
}
function confirmGameChoice(p,item){
 if(item.field==='scale'&&p.choice===4&&item.at!==4){
  const choice=p.choice;delete p.choice;
  confirmAction('Use 4x','4x is experimental. It can increase heat and slow games.',()=>{
   p.choice=choice;applyGameChoice(p,item)
  })
 }else applyGameChoice(p,item)
}
// Keep the sample catalogue local. A provider suffix matches that screen's
// preferences, e.g. Example.igdb.png, alongside a generic Example.png.
const coverFiles=new Map();
function coverFor(id,which){
 const entry=localArt.get(id),choice=gamePrefs.get(id)?.[which];
 return entry?.covers?.[choice]||entry?.picture
}
function findArt(){
 const id=game;
 openKeys('Find local artwork',q=>{
  const hit=[...coverFiles].find(([key])=>normalize(key).includes(normalize(q)));
  if(!hit)return toast('No matching local artwork.');
  localArt.set(id,{...localArt.get(id),picture:hit[1]});labels.delete(id);
  toast('Matched '+hit[0])
 })
}
function headerBand(title,detail){
 grid(U,true);fill(U,0,0,256,17,accent());fill(U,0,0,256,16,ramp(U,0,16,'#fff7','#fff0'));
 fill(U,0,16,256,1,'#424242');
 text(U,title,6,8,120,14,'white','left');text(U,detail,250,8,116,14,'white','right')
}
function shaderSample(name){
 // A small visual comparison only, never a global canvas or emulator filter.
 const img=coverFor(game,'top')||localArt.get(game)?.icon||scenes[game]||scenes[0];
 for(let i=0;i<2;i++){
  const x=8+123*i;
  plate(U,x,28,117,86);
  U.save();U.beginPath();U.rect(x+3,31,111,80);U.clip();
  U.imageSmoothingEnabled=!i||/smooth|FXAA|bilinear|Quilez/i.test(name);
  if(i&&/colours|retro|CRT/i.test(name))U.filter='saturate(75%) contrast(94%)';
  U.drawImage(img,x+3,31,111,80);U.restore();
  if(i){
   const pitch=/2x/.test(name)?4:/3x/.test(name)?2:3;
   if(/LCD|grid|dot|tiles|bevel/i.test(name))
    for(let j=0;j<111;j+=pitch)fill(U,x+3+j,31,.5,80,'#17213260');
   if(/LCD|grid|dot|tiles|bevel|scanlines|CRT/i.test(name))
    for(let j=0;j<80;j+=pitch)fill(U,x+3,31+j,111,.5,'#17213272')
  }
  text(U,i?'Approximation':'Original',x+58,126,111,13)
 }
 osHelpStrip(name,'Game display only. The menus stay unchanged.','picture')
}
function drawGameTop(p,item,help){
 if(p.name==='Guide'){
  headerBand('Guide',(p.idx+1)+' / '+items().length);
  fill(U,5,21,246,166,'white');
  item.lines.forEach((s,i)=>text(U,s,12,32+i*17,232,14,'#222','left'));return
 }
 headerBand('Nintendo DS',p.name==='This game'?'Game options':p.name);
 const editing=p.choice!==undefined;
 const val=editing?item.opts[p.choice]:current(item);
 const effective=val===inherit?item.base:val;
 if(item.field==='shader'&&editing&&!p.info&&!cardShaders.has(effective))return shaderSample(effective);
 plate(U,10,29,236,103);U.drawImage(cardFace(game),18,39,76,82);
 wrap(U,gameTitle(game),169,55,133,2,16,'#222','center');
 fill(U,102,77,134,1,'#aaa');fill(U,102,78,134,1,'white');
 const emu=emulatorFor(game);
 const showValue=item.field&&item.field!=='emulator';
 text(U,showValue?item.label:'Current emulator',169,90,129,13,'#494949');
 let shown=showValue?effective:emu;
 if(item.field==='scale'&&emu==='SuperDrastic'&&parseInt(effective)>2)shown='2x on SuperDrastic';
 text(U,shown,169,109,129,shown.length>16?13:16,'#203c5f');
 if(editing||p.info)help=item.help;
 if(item.field==='shader'&&cardShaders.has(effective))help='Custom shader name only. Preview does not run shader files.';
 if(item.field==='emulator'&&editing)help=!p.choice?'Follow the default, even when it changes.':'Use '+val+' only for this game. States stay separate.';
 if(item.field==='scale'&&editing&&parseInt(effective)>2)help='Experimental. Can run hot. SuperDrastic uses 2x.';
 if(item.field==='speed'&&editing&&parseInt(effective)>67)help='Above DS speed. Revert if the game freezes.';
 if(item.field==='timing'&&editing&&val.startsWith('Fast'))help='Fast timing can cause missing graphics.';
 if((item.field==='top'||item.field==='bottom')&&editing&&artSources.indexOf(val)>1&&!localArt.get(game)?.covers?.[val])help='No matching local cover. Using available art.';
 osHelpStrip(editing?val:item.label,help,item.field==='shader'?'picture':'chip')
}
