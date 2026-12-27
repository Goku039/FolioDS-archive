// Folio mirrors the optional wizard in ui/src/settings.cpp. The DS profile
// already supplied the language and nickname. Simulate all remote services.
let deviceSetup=null;
const wizardPages=[
 ['Wi-Fi','wifi',2,'Choose a sample network or continue offline.'],
 ['Time zone','sun',1,'Select your region. L and R turn pages.'],
 ['RetroAchievements','shield',0,'Try a sample account with your nickname.'],
 ['Box art','picture',1,'Fetch covers for the sample DS library.'],
 ['Review','save',3,'Review your choices before the preview restarts.']
];
function showSetup(index){
 if(!deviceSetup||!deviceSetup.inProgress){
  deviceSetup={inProgress:true,network:'',zone:byKey.timezone.at,account:false,art:false}
 }
 step=5;
 Object.assign(deviceSetup,{index,slot:index===1?deviceSetup.zone:0,stage:'',started:0});
 enter('deviceSetup')
}
function setupLabel(){
 const s=deviceSetup;return wizardPages[s.index][0]+'   '+(setupRows()[s.slot]||'')
}
function setupRows(){
 const s=deviceSetup;
 switch(s.index){
 case 0:
  if(s.stage==='networks')return data['Wi-Fi networks'].map(r=>r.label);
  return s.network?['Next','Test again','Change network','Skip for now']:['Choose a network','Skip for now'];
 case 1:return byKey.timezone.opts;
 case 2:return s.account?['Next','Check again','Skip for now']:['Use demo account','Skip for now'];
 case 3:return s.art?['Next','Fetch again','Skip for now']:['Fetch box art','Skip for now'];
 default:return ['Finish','Review again']
 }
}
function review(){
 const {network,zone,account,art}=deviceSetup;
 const date=now();
 return [['Language',langs[prefs.language]],['DS name',player],['Color',''],['Date',two(date.getMonth()+1)+'/'+two(date.getDate())+'/'+date.getFullYear()],
  ['Time',two(date.getHours())+':'+two(date.getMinutes())],['Birthday',prefs.birthday.map(two).join('/')],['Wi-Fi',network||'Skipped'],
  ['Time zone',byKey.timezone.opts[zone]],['Achievements',account?player:'Skipped'],
  ['Box art',art?names.length+' covers':'Skipped']]
}
function setupBoxes(){
 const rows=setupRows(),zone=deviceSetup.index===1;
 const start=zone?4*Math.floor(deviceSetup.slot/4):0;
 const count=Math.min(4,rows.length-start);
 const base=zone?96:deviceSetup.index===4?119:110;
 const h=zone?29:count===4?25:30;
 return rows.slice(start,start+count).map((label,i)=>({
  label,idx:start+i,x:zone?16:34,w:zone?224:188,h,y:Math.round(base+(i-(count-1)/2)*(h+5)-h/2)
 }))
}
function drawDeviceSetup(){
 const s=deviceSetup,[label,icon,tint,copy]=wizardPages[s.index],zone=s.index===1;
 grid(U,true);grid(D,true);bars();
 const final=s.index===4;
 if(final){
  review().forEach(([n,v],i)=>{
   const y=9+i*18;
   fill(U,6,y-8,244,17,'#ffffffdd');text(U,n,10,y,83,13,'#555','left');
   if(n==='Color')fill(U,229,y-6,14,12,accent());else text(U,v,245,y,146,14,'#222','right')
  })
 }else{
  for(let i=0;i<5;i++){
   const x=16+48*i;
   if(i<s.index)U.globalAlpha=.38;
   osIcon(U,wizardPages[i][1],wizardPages[i][2],x,92,32);U.globalAlpha=1;
   if(i===s.index)bracket(x,92,32,32,2,U);
   if(i!==4)text(U,'>',x+40,108,12,16)
  }
  const status=s.index===0?s.network:s.index===1?byKey.timezone.opts[s.slot]:s.index===2?s.account?player+'   /   Demo account':'':s.art?names.length+' sample covers':'';
  if(s.index===0&&s.network&&s.stage!=='networks'){
   const elapsed=performance.now()-s.started;
   ['Wireless link','Internet','Clock sync'].forEach((v,i)=>{
    const y=28+i*18;
    fill(U,30,y-8,196,17,'#ffffffe6');
    text(U,v,36,y,103,14,'#222','left');text(U,elapsed>200*(i+1)?'OK   (demo)':'...',220,y,80,13,'#147053','right')
   });
   if(elapsed<730)frameID=requestAnimationFrame(paint)
  }else{
   osIcon(U,icon,tint,104,9);
   text(U,status||label,128,71,240,15)
  }
 }
 if(!final){
 osIcon(U,icon,tint,0,144);
 fill(U,48,144,208,16,ramp(U,144,16,'white','#bbb'));
 text(U,label,52,152,197,14,'#222','left');
 fill(U,48,160,208,32,'#292929');
 wrap(U,copy,52,176,200);
 }
 text(D,'Folio DS',8,12,92,14,'#fff','left');
 if(zone){
  plate(D,102,3,30,18);text(D,'<',117,12,20,15);
  text(D,(Math.floor(s.slot/4)+1)+' / '+Math.ceil(setupRows().length/4),160,12,52,14,'white');
  plate(D,188,3,30,18);text(D,'>',203,12,20,15);
 }else text(D,(s.index+1)+' / 5',245,12,60,13,'white','right');
 if(!zone){
  const prompt=[s.stage==='networks'?'Sample networks':s.network||'Connect to Wi-Fi',null,
   s.account?'Demo account verified':'Use '+player+' for achievements?',s.art?'Sample covers ready':'Add artwork for your games?','Ready to finish setup?'][s.index];
  text(D,prompt,128,final?51:42,224,15);
  if(final)text(D,'Your choices are shown above.',128,68,212,13,'#555')
 }
 for(const {label,idx,x,y,w,h} of setupBoxes()){
  plate(D,x,y,w,h);text(D,label,x+w/2,y+h/2,w-10,15);
  if(idx===s.slot)bracket(x,y,w,h,2)
 }
 footer('Go back',zone?'Confirm':'Select');
 if(!final){plate(D,114,172,28,18);text(D,'Skip',128,181,25,12)}
}
function skipSetup(){
 const s=deviceSetup;
 if(s.index===0)s.network='';
 if(s.index===1)s.zone=byKey.timezone.at;
 if(s.index===2)s.account=false;
 if(s.index===3)s.art=false;
 cue('continue');showSetup(s.index+1)
}
function selectSetup(){
 const s=deviceSetup,choice=setupRows()[s.slot];
 if(choice==='Skip for now')return skipSetup();
 cue('confirm');
 if(choice==='Next')return showSetup(s.index+1);
 if(s.index===0){
  if(s.stage==='networks'){s.network=choice;s.stage='';s.started=performance.now()}
  else if(choice==='Test again')s.started=performance.now();
  else s.stage='networks'
 }else if(s.index===1){s.zone=s.slot;return showSetup(2)}
 else if(s.index===2)s.account=true;
 else if(s.index===3)s.art=true;
 else if(s.slot===0)return finish();
 else return showSetup(0);
 s.slot=0;paint()
}
function setupKey(k){
 const s=deviceSetup;
 if(k==='b'){
  cue('back');
  if(s.stage==='networks'){s.stage='';s.slot=0;return paint()}
  if(s.index)return showSetup(s.index-1);
  step=4;return openEditor('Birthday')
 }
 if(k==='start'&&s.index<4)return skipSetup();
 if(k==='a'||k==='start')return selectSetup();
 const delta={left:-1,right:1,up:-1,down:1,l:-4,r:4}[k];
 if(delta===undefined)return;
 s.slot=Math.max(0,Math.min(setupRows().length-1,s.slot+delta));cue('scroll');paint()
}
function setupTap(x,y){
 if(y>=168){if(x>=114&&x<142&&deviceSetup.index<4)return setupKey('start');return setupKey(x<128?'b':'a')}
 if(deviceSetup.index===1&&y<24&&x>=100)return setupKey(x<160?'l':'r');
 const box=setupBoxes().find(b=>x>=b.x&&x<b.x+b.w&&y>=b.y&&y<b.y+b.h);
 if(!box)return;
 deviceSetup.slot=box.idx;selectSetup()
}
function applySetup(){
 const s=deviceSetup;
 s.inProgress=false;
 setRegion(s.zone);
 prefs.covers=!!s.art;
 if(s.network)byKey.wifi.at=byKey.wifi.opts.indexOf('On');
 const language=byKey.language.opts.indexOf(langs[prefs.language]);
 if(language>=0)byKey.language.at=language;
 byKey.ra_account.help=s.account?'Demo account for '+player+'. No account was contacted.':original.System.find(r=>r.k==='ra_account').help;
 byKey.scrape.help=s.art?'Sample covers are ready for '+names.length+' DS games.':original['Scrape artworks'].find(r=>r.k==='scrape').help;
 update()
}

// Representative cities in the same order as ZONES in ui/src/settings.cpp.
// Preserve any time manually entered on the DS page when changing region.
const zoneCities=[
 'UTC','Atlantic/Reykjavik','Europe/London','Africa/Lagos','Europe/Berlin','Africa/Johannesburg',
 'Europe/Athens','Africa/Cairo','Europe/Istanbul','Europe/Moscow','Asia/Tehran','Asia/Dubai',
 'Asia/Kabul','Asia/Karachi','Asia/Kolkata','Asia/Kathmandu','Asia/Dhaka','Asia/Yangon',
 'Asia/Bangkok','Asia/Shanghai','Asia/Tokyo','Australia/Darwin','Australia/Adelaide',
 'Australia/Brisbane','Australia/Sydney','Pacific/Noumea','Pacific/Fiji','Pacific/Auckland',
 'Pacific/Tongatapu','Pacific/Pago_Pago','Pacific/Honolulu','America/Anchorage','America/Los_Angeles',
 'America/Phoenix','America/Denver','America/Mexico_City','America/Chicago','America/Bogota',
 'America/Havana','America/New_York','America/Caracas','America/Puerto_Rico','America/Halifax',
 'America/Santiago','America/St_Johns','America/Argentina/Buenos_Aires','America/Noronha',
 'Atlantic/Azores','Atlantic/Cape_Verde'
];
function localTimeAt(at,d){
 const timeZone=zoneCities[at]||'UTC';
 const fields=new Intl.DateTimeFormat('en-GB',{timeZone,hourCycle:'h23',year:'numeric',
  month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit'}).formatToParts(d);
 const v=Object.fromEntries(fields.map(part=>[part.type,Number(part.value)]));
 return Date.UTC(v.year,v.month-1,v.day,v.hour,v.minute)
}
function setRegion(at){
 const d=now(),old=byKey.timezone.at;
 prefs.offset+=localTimeAt(at,d)-localTimeAt(old,d);
 byKey.timezone.at=at
}
