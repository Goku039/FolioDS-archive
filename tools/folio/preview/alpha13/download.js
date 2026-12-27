// Offline interaction model of system/rootfs/usr/libexec/banana/update.
// No release request, signature operation, disk access or actual restart occurs.
let ota;
function resetUpdates(){
 ota={page:'menu',index:0,caller:null,staged:false,installed:false,ready:false,source:'Wi-Fi'}
}
function installUpdates(){
 data['Software update']=[
  row('Check for updates','phone','Walk through a wireless update.',()=>startDownload(true)),
  row('Packages on TF1','cart','Review a sample TF1 package.',()=>startDownload(true,'package'))
 ];
 data['Packages on TF1']=[row('RG DS Plus demo package','cart','Open the simulated installer.',()=>startDownload(true,'package'))]
}
function startDownload(nested=false,start='menu'){
 ota.caller=nested?{paths:paths.slice(),scene,returnMode}:null;
 if(start==='package')ota.source='TF1';
 cue('group');enter('download');setDownload(start)
}
function exitDownload(){
 const caller=ota.caller;ota.caller=null;stop();cue('back');
 if(!caller)return showHome();
 scene=caller.scene;returnMode=caller.returnMode;paths.push(...caller.paths);
 mode='list';selection=null;paint()
}
const jobs={
 check:['Checking for updates',950,'available'],
 fetch:['Downloading package',1900,'verify'],
 verify:['Checking signature and checksum',1200,'verified'],
 write:['Writing inactive slot B',2200,'readback'],
 readback:['Checking written files',1100,'restart']
};
function setDownload(name){
 stop();
 if(name==='available'){
  name=ota.installed?'current':ota.staged?'restart':ota.ready?'verified':name
 }
 if(name==='package'&&(ota.installed||ota.staged))name=ota.installed?'current':'restart';
 ota.page=name;ota.index=0;ota.since=performance.now();selection=null;
 if(name==='verified')ota.ready=true;
 if(name==='restart')ota.staged=true;
 const job=jobs[name];
 if(job){
  timers.push(setTimeout(()=>{
   if(scene!=='download'||mode!=='classic'||ota.page!==name)return;
   if(['available','verified','restart'].includes(job[2]))cue('confirm');
   setDownload(job[2])
  },job[1]))
 }
 paint()
}
function optionsForDownload(){
 switch(ota.page){
 case 'menu':return [ota.staged?'Restart preview':'Check for updates','Packages on TF1','Search for a game'];
 case 'offline':return ['Enable demo Wi-Fi','Go back'];
 case 'available':return ['Download sample','Later'];
 case 'package':return ['Verify sample','Go back'];
 case 'verified':return ['Review installation','Later'];
 case 'confirm':return ['Cancel','Install sample'];
 case 'restart':return ['Restart preview','Later'];
 case 'current':return ['Go back'];
 default:return []
 }
}
function downloadLabel(){
 return 'DS Download Play / '+(optionsForDownload()[ota.index]||jobs[ota.page]?.[0]||'Search for a game')
}
function downloadNotes(){
 const page=ota.page;
 if(page==='menu')return [
  ota.staged?'Restart to try the sample system on slot B.':'Look for a signed Folio DS update over Wi-Fi.',
  'Inspect a signed package stored on the system card.',
  'Look for a nearby DS game. Local demonstration only.'
 ][ota.index];
 return ({
  check:'Looking for a newer release for the RG DS Plus.',
  offline:'Wi-Fi is off. Enable the sample connection to continue.',
  available:'A newer test build is available for this model.',
  package:'A local test package is available on TF1.',
  fetch:'Downloading to TF1. No changes to your active system.',
  verify:'Check the signed package before enabling installation.',
  verified:'Sample signature and checksum passed. Review before installing.',
  confirm:'Keep power connected and the lid open. Slot A stays available.',
  write:'The sample update is being written to the unused slot.',
  readback:'Compare the written system with the verified download.',
  restart:'Sample slot B is ready. Try it on the next preview boot.',
  current:'Your preview has the latest sample release.',
  search:'No DS wireless connection is made in this preview.'
 })[page]
}
function downloadButtons(){
 const labels=optionsForDownload(),n=labels.length;
 return labels.map((label,i)=>({label,x:27,y:Math.round((n===3?105:115)+(i-(n-1)/2)*36-15),w:202,h:30}))
}
function drawDownload(){
 const page=ota.page,job=jobs[page],t=performance.now()-ota.since,search=page==='search';
 const busy=['write','readback'].includes(page);
 grid(U,true);grid(D,true);bars();
 fill(U,0,0,256,16,accent());
 text(U,search?'DS Download Play':'Folio DS',6,8,145,14,'#fff','left');
 text(U,'Offline demo',249,8,85,13,'white','right');
 plate(U,15,29,226,98);
 if(search){
  miniLink(U,128,65);text(U,'No local game found.',128,103,209,15)
 }else{
  osIcon(U,page==='offline'?'wifi':'update',2,24,39,38);
  text(U,'RG DS Plus',70,48,157,16,'#222','left');
  text(U,ota.installed?'Demo update active':'Folio DS Alpha 1.3.3',70,66,157,14,'#333','left');
  fill(U,24,82,207,1,'#999');
  const lines=[
   ['Active slot',ota.installed?'B   (demo)':'A   (demo)'],
   ['Wi-Fi',current(byKey.wifi)],
   ['Charge','76%']
  ];
  for(const [i,[title,status]] of lines.entries()){
   const x=[24,116,185][i];text(U,title,x,94,63,12,'#555','left');
   text(U,status,x,109,78,14,'#242424','left')
  }
 }
 osHelpStrip(search?'Game search':'System update',downloadNotes(),search?'ds':'wifi');
 text(D,'DS Download Play',128,12,236,16,'white');
 if(job||search){
  const pct=search?0:clamp(t/job[1]);
  miniLink(D,128,60);
  text(D,search?'Searching for a game...':job[0],128,103,230,15);
  if(!search){
   fill(D,30,118,196,13,'#555');fill(D,31,119,194,11,'white');
   for(let i=0;i<24;i++)fill(D,33+i*8,121,6,7,i<Math.floor(pct*24)?accent():'#ddd');
   text(D,Math.floor(pct*100)+'%',128,145,90,14)
  }else text(D,'Wireless simulation',128,126,194,13,'#555');
  if(!busy)footer('Cancel','');
  return
 }
 const caption={menu:'Folio DS updates',available:'Sample update available',offline:'Wi-Fi is off',verified:'Package verified',
 package:'Package on TF1',confirm:'Install to slot B?',restart:'Restart to try slot B',current:'Up to date'};
 text(D,caption[page],128,page==='menu'?39:44,224,16);
 if(page!=='menu'){
  const details={available:'RG DS Plus   /   Test release',offline:'No real network is used.',verified:ota.source+'   /   RG DS Plus',package:'RG DS Plus   /   Test release',confirm:'Simulation only. No files change.',restart:'Slot A is kept for recovery.',current:'Sample update installed.'};
  text(D,details[page],128,63,222,13,'#444')
 }
 for(const [i,{label,x,y,w,h}] of downloadButtons().entries()){
  plate(D,x,y,w,h);text(D,label,x+w/2,y+h/2,w-8,15);
  if(i===ota.index)cursor(x,y,w,h,2)
 }
 footer('Go back','Select');
}
function osHelpStrip(title,body,symbol){
 osIcon(U,symbol,2,0,144);
 fill(U,48,144,208,16,ramp(U,144,16,'white','#bbb'));text(U,title,52,152,198,14,'#222','left');
 fill(U,48,160,208,32,'#242424');wrap(U,body,52,176,199)
}
function miniLink(c,x,y){
 osIcon(c,'ds',3,x-58,y-18,36);
 osIcon(c,ota.page==='search'?'ds':'update',2,x+22,y-18,36);
 for(let i=0;i<4;i++)fill(c,x-13+i*8,y-(3+i*2),4,6+i*4,i<=Math.floor((performance.now()-ota.since)/190)%5?accent():'#bbb')
}
function downloadKey(k){
 const p=ota.page,labels=optionsForDownload();
 if(p==='write'||p==='readback')return;
 if(k==='b'){
  if(p==='menu')return exitDownload();
  cue('back');return setDownload(p==='confirm'?'verified':'menu')
 }
 if(!labels.length)return;
 if(['up','down','left','right'].includes(k)){
  ota.index=(ota.index+labels.length+(['up','left'].includes(k)?-1:1))%labels.length;
  cue('scroll');return paint()
 }
 if(k!=='a')return;
 const label=labels[ota.index];
 if(['Cancel','Go back','Later'].includes(label))return downloadKey('b');
 cue('group');
 if(label==='Restart preview'){
  ota.installed=true;ota.ready=false;ota.staged=false;ota.caller=null;return startBoot(false)
 }
 if(label==='Check for updates'||label==='Enable demo Wi-Fi'){
  if(label==='Enable demo Wi-Fi')byKey.wifi.at=byKey.wifi.opts.indexOf('On');
  ota.source='Wi-Fi';return setDownload(current(byKey.wifi)==='Off'?'offline':'check')
 }
 if(label==='Packages on TF1'){ota.source='TF1';return setDownload('package')}
 setDownload(({'Search for a game':'search','Download sample':'fetch','Verify sample':'verify',
  'Review installation':'confirm','Install sample':'write'})[label])
}
function downloadTap(x,y){
 if(y>=168)return downloadKey(x<128?'b':'a');
 const idx=downloadButtons().findIndex(b=>x>=b.x&&x<b.x+b.w&&y>=b.y&&y<b.y+b.h);
 if(idx>=0){ota.index=idx;downloadKey('a')}
}
