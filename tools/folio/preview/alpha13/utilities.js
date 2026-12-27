// Device pages in the offline preview use only disposable examples.
const wifiPage='Wi-Fi networks',filesPage='File manager';
const isTool=p=>p.name===wifiPage||p.name===filesPage;
const toolTip=p=>p.name===wifiPage?'Simulated Wi-Fi. Use a made-up password. X scans again.':'Sample cards only. Y marks an item. X opens file actions.';
const layers=[
 ['1234567890','qwertyuiop','asdfghjkl;','zxcvbnm,./'],
 ['!@#$%^&*()','QWERTYUIOP','ASDFGHJKL:','ZXCVBNM<>?'],
 ["~`'\"-_=+\\|",'[]{}<>()!?','@#$%^&*;:/',',.?!@#&*-_']
];
function inputHelp(p,join,secret,name){
 const nickname=name==='DS name';
 grid(U,true);osIcon(U,join?'wifi':nickname?'name':'share',join||!nickname?2:4,104,11);
 text(U,join?'Password for':nickname?"The DS's name":name,128,74,228,15);
 text(U,join?name:nickname?'10 characters at most':'',128,95,230,13,'#375778');
 fill(U,0,115,256,77,'#272727');plate(U,0,115,256,18);
 text(U,secret?'Private input':'Text input',128,124,218,13);
 wrap(U,secret?'Use a made-up value for this preview.':'X changes case. L shows symbols. Y inserts a space. START confirms.',9,148,238,3,12)
}
function toolHelp(net,title,cur,hint,open,actions,cards){
 grid(U,true);
 if(net){
  osIcon(U,'wifi',2,104,10);
  text(U,hint,128,70,236,15);
  text(U,cur.label,128,95,230,14,'#375778');
  text(U,open?'Open network':'Password protected',128,112,230,12);
  fill(U,0,128,256,64,'#272727');osIcon(U,'wifi',2,0,128);
  for(let i=0;i<2;i++){
   plate(U,48,128+i*16,208,16);
   text(U,i?title:'Connections',52,136+i*16,196,13,'#222','left')
  }
  text(U,'X searches again. A joins the selected network.',52,170,197,12,'#fff','left')
 }else{
  osIcon(U,'share',2,5,6,43);plate(U,50,6,200,20);
  text(U,cards?'Files':title,55,16,189,13,'#222','left');
  text(U,cur.label,55,35,190,14,'#243451','left');
  const detail=cards?(cur.label==='This card'?'18 GB free on 32 GB':'52 GB free on 64 GB'):actions?'':cur.children?'Folder    ·    '+cur.children.length+' items':cur.empty?'':'File';
  text(U,detail,128,63,235,13,'#375778');
  fill(U,0,78,256,114,'#272727');
  wrap(U,hint,10,98,236,5,12)
 }
}
function drawInput(p){
 const {name,secret,max}=p.typing,join=p.name===wifiPage;
 inputHelp(p,join,secret,name);
 grid(D,true);bars();
 fill(D,7,3,188,18,'#333');fill(D,8,4,186,16,'white');
 const value=secret?'*'.repeat(typed.length):typed;
 text(D,value.slice(-23)+'|',12,12,178,14,'#222','left');
 text(D,typed.length+' / '+max,221,12,48,12,'white');
 keys=[];
 function add(s,col,r,span=1){
  const x=7+24.16*col,y=32+26.4*r,w=24.16*span-2;
  const active=kbd===keys.length;keys.push({s,x,y,w});
  plate(D,x,y,w,23,active);text(D,s,x+w/2,y+11.5,w-2,14);
  if(active){D.strokeStyle='#c82044';D.lineWidth=1;D.strokeRect(x+.5,y+.5,w-1,22)}
 }
 layers[keyset].forEach((line,i)=>[...line].forEach((s,j)=>add(s,j,i)));
 add('Shift',0,4,2);add('#+=',2,4,2);add('Space',4,4,3);add('Del',7,4);add(join?'Join':'Done',8,4,2);
 keyControl('B',typed?'Delete':'Back',6,171,41,18,11);keyControl('X','Shift',49,171,39,18,11);
 keyControl('Y','Space',90,171,44,18,11);plate(D,198,171,52,18);text(D,join?'START Join':'START Done',224,180,48,11)
}
function inputKey(i){
 kbd=i;
 if(i===41){keyset=keyset===2?0:2;cue('key');return paint()}
 type(i<40?keys[i].s:['SHIFT','','SPACE','Erase','Confirm'][i-40])
}
function installTools(){
 data.System.splice(2,0,link(filesPage,'files','Browse files on either card.'));
 data[filesPage]=[row(filesPage,'files','Explore example folders and file actions.')];
 $('#jump').add(new Option(filesPage,filesPage));
}
function sampleCards(){
 return [{label:'This card',children:[{label:'nds',children:[{label:'Star Orchard.nds'},{label:'Star Orchard.txt'}]},
  {label:'Artwork',children:[{label:'Star Orchard.png'}]},{label:'Saves',children:[{label:'Star Orchard.sav'}]}]},
  {label:'Second SD card',children:[{label:'nds',children:[{label:'Breeze.nds'}]},{label:'Media',children:[]}]}]
}
function toolRows(p){
 if(p.name===wifiPage)return data[wifiPage];
 p.dirs??=[{label:filesPage,children:sampleCards()}];
 const list=p.dirs.at(-1).children;
 return p.actions|| (list.length?list:[{label:'Empty folder',empty:true}])
}
function drawTool(p){
 const net=p.name===wifiPage,list=toolRows(p),i=p.cursor||0,cur=list[i],actions=!!p.actions;
 const cards=!net&&p.dirs.length===1,title=net?wifiPage:actions?'Actions':p.dirs.at(-1).label;
 const hint=net?(p.forget?'Y again to forget. B cancels.':p.scanning?'Searching…':p.connected?'Connected to '+p.connected:'Not connected'):
  cards?'Select a card to browse.':actions?'Changes affect sample files only.':'A opens. Y marks. X shows actions. B goes back.';
 toolHelp(net,title,cur,hint,i===1,actions,cards);
 grid(D,true);bars();text(D,title,10,12,122,14,'white','left');
 text(D,(i+1)+' / '+list.length,145,12,48,13,'white');
 if(net)keyControl('X','Search',178,3,72,18,13);
 const first=Math.floor(i/5)*5;
 list.slice(first,first+5).forEach((v,j)=>{
  const y=32+26*j;
  plate(D,11,y,234,22);
  if(net){
   for(let n=0;n<4;n++)fill(D,29+3*n,y+15-2*n,2,2+2*n,n<4-j?'#234b70':'#aaa');
   if(j!==1){
    fill(D,46,y+10,5,5,'#303948');fill(D,47,y+7,3,4,'#303948');fill(D,48,y+8,1,2,'#fff')
   }
  }else if(!actions&&!v.empty){
   if(!cards){fill(D,16,y+5,11,11,'#555');fill(D,17,y+6,9,9,v.mark?'#387f9b':'white')}
   fill(D,31,y+8,10,7,'#303030');if(v.children)fill(D,31,y+6,5,2,'#303030')
  }
  const detail=net?(p.connected===v.label?'Connected':p.saved?.has(v.label)?'Saved':j===1?'Open':'Locked'):
   actions?'':cards?['18 GB free','52 GB free'][j]:v.children?'Folder':v.empty?'':'File';
  text(D,v.label,actions?17:net?56:46,y+11,actions?220:133,13,'#222','left');
  text(D,detail,240,y+11,59,12,'#375778','right');
  if(i===first+j)bracket(11,y,234,22,2)
 });
 keyControl('B','Back',7,171,52,18,12);
 if(net&&p.saved?.has(cur.label))keyControl('Y','Forget',93,171,70);
 if(!net&&!cards&&!actions){
  if(!cur.empty)keyControl('Y','Mark',62,171,48,18,12);
  keyControl('X','Actions',113,171,60,18,12)
 }
 if(!cur.empty)keyControl('A',net?'Join':actions?'Choose':cur.children?'Open':'Actions',184,171,65,18,12)
}
function fileActions(p,cur){
 const folder=p.dirs.at(-1).children,group=folder.filter(v=>v.mark);
 if(!group.length&&!cur.empty)group.push(cur);
 const close=()=>{delete p.actions;p.cursor=Math.max(0,Math.min(p.before,folder.length-1));paint()};
 const editName=(n,accept)=>openKeys(n,v=>{
  if(folder.some(f=>f.label===v))return toast('Name already in use.');
  accept(v);close()
 });
 const actions=[];
 const add=(label,run)=>actions.push({label,run});
 for(const verb of ['Copy','Move'])if(group.length)add(verb,()=>{
  p.clip={group,folder,move:verb==='Move'};close();toast('Choose a folder, then X and Paste.')
 });
 if(p.clip)add('Paste',()=>{
  const {group,folder:source,move}=p.clip;
  if(group.some(v=>p.dirs.some(d=>d.children===v.children)||folder.some(f=>f.label===v.label)))return toast('Choose a different folder.');
  for(const v of group){v.mark=false;folder.push(structuredClone(v));if(move)source.splice(source.indexOf(v),1)}
  delete p.clip;close()
 });
 if(!cur.empty)add('Rename',()=>editName('Rename',v=>{cur.label=v}));
 if(group.length)add('Delete',()=>ask('Delete '+group.length+' sample item(s)','Only the preview changes.',()=>{
  for(const v of group)folder.splice(folder.indexOf(v),1);
  delete p.clip;close()
 }));
 add('New folder',()=>editName('New folder',label=>folder.push({label,children:[]})));
 if(folder.length)add('Mark all',()=>{folder.forEach(v=>v.mark=true);close()});
 p.before=p.cursor||0;p.actions=actions;p.cursor=0;cue('select');paint()
}
function toolKey(p,k){
 const net=p.name===wifiPage,list=toolRows(p),i=p.cursor||0,cur=list[i];
 if(p.forget){
  const forget=p.forget;delete p.forget;
  if(k==='y'){
   p.saved.delete(forget);if(p.connected===forget)p.connected=null;cue('confirm');return paint()
  }
  if(k==='b'){cue('back');return paint()}
 }
 if(k==='b'){
  if(p.actions){delete p.actions;p.cursor=p.before}
  else if(!net&&p.dirs.length>1)p.cursor=Math.min(p.dirs.pop().index,p.dirs.at(-1).children.length-1);
  else return back();
  cue('back');return paint()
 }
 if(k==='m')return pauseMenu();
 if(k==='start')return showHome();
 const offset={left:-5,right:5,up:-1,down:1,l:-list.length,r:list.length}[k];
 if(offset){p.cursor=Math.min(list.length-1,Math.max(0,i+offset));cue('scroll');return paint()}
 if(net){
  const n=cur.label;
  if(k==='x'){
   p.scanning=true;cue('select');paint();
   timers.push(setTimeout(()=>{p.scanning=false;if(state()===p)paint()},750));return
  }
  if(k==='y'&&p.saved?.has(n)){p.forget=n;cue('select');return paint()}
  if(k!=='a'||p.scanning)return;
  const join=()=>{p.connected=n;p.saved??=new Set();p.saved.add(n);paint()};
  if(i!==1&&!p.saved?.has(n))return openKeys(n,join);
  cue('confirm');return join()
 }
 if(p.actions){if(k==='a')cur.run();return}
 if(p.dirs.length>1){
  if(k==='y'&&!cur.empty){cur.mark=!cur.mark;cue('select');return paint()}
  if(k==='x'||(k==='a'&&!cur.empty&&!cur.children))return fileActions(p,cur)
 }
 if(k==='a'&&cur.children){p.dirs.push({...cur,index:i});p.cursor=0;cue('select');paint()}
}
function toolTap(p,x,y,swipe){
 const net=p.name===wifiPage;
 if(Math.abs(swipe)>55)return toolKey(p,swipe<0?'right':'left');
 if(y<24&&net&&x>=178)return toolKey(p,'x');
 if(y>=168){
  if(x<60)return toolKey(p,'b');
  if(x>=184)return toolKey(p,'a');
  if(net&&x>=93&&x<=163)return toolKey(p,'y');
  if(!net&&x>=62&&x<=173)return toolKey(p,x<112?'y':'x');
  return
 }
 const j=Math.floor((y-32)/26),i=5*Math.floor((p.cursor||0)/5)+j;
 if(j>=0&&j<5&&y-32-26*j<22&&x>=11&&x<245&&i<toolRows(p).length){if((p.cursor||0)===i)toolKey(p,'a');else{p.cursor=i;delete p.forget;cue('scroll');paint()}}
}
