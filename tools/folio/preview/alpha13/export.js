// Alpha masks and panels only. The launcher supplies time, selection and game data.
function emit(){
 const out={};
 function bake(name,w,h,draw,x=0,y=0){
  const cv=document.createElement('canvas');cv.width=w*4;cv.height=h*4;
  D=U=cv.getContext('2d');set(D);D.translate(-x,-y);draw(D);
  out[name]=cv.toDataURL().split(',')[1]
 }
 bake('word',120,17,c=>wordmark(c,'word'),24,63);
 bake('ds',72,34,c=>wordmark(c,'ds'),164,62);
 bake('seal',126,34,c=>wordmark(c,'seal'),65,133);
 bake('outline',18,15,c=>screenOutline(c,9,7.5,18,15,'#fff'));
 bake('warning',256,164,c=>safety(c,false));
 bake('prompt',256,28,c=>safety(c,true),0,164);
 bake('language',256,192,languageIntro);
 bake('language-ok',256,24,()=>footer('','OK'),0,168);
 bake('language-focus',104,40,()=>bracket(4,4,96,32,3));
 bake('grid',256,192,c=>{grid(c);bars()});
 bake('focus',50,50,()=>bracket(1,1,48,48));
 bake('plate',96,32,c=>plate(c,0,0,96,32));
 for(let i=0;i<2;i++){
  bake('shoulder-'+i,256,24,()=>shoulder(Boolean(i)));
  bake('foot-'+i,256,24,()=>footer(i?'Go back':'Home','Select'),0,168)
 }
 bake('help',256,48,()=>help('Settings'),0,144);
 for(const [i,name] of categories.entries()){
  bake('badge-'+i,48,48,c=>badge(c,name,0,0));
  if(i===3)continue;
  bake('help-'+i,256,64,()=>help(name,['Settings'],['Change other settings.','Change date, time, and alarm settings.','Enter user information.'][i]),0,128);
  for(const [j,[label]] of pages[i].entries())
   bake('child-'+i+'-'+j,48,48,c=>badge(c,label,0,0))
 }
 // Network scanning is handled in the native Network page.
 for(const [i,[label,symbol,copy,rows]] of osGroups.entries()){
  bake('badge-'+(4+i),48,48,c=>osIcon(c,symbol,i,0,0));
  bake('root-'+i,256,64,()=>osHelp(i,symbol,'Settings   /   Folio',label,copy),0,128);
  for(const [j,[name,key,description]] of rows.filter(row=>row[0]!=='Wi-Fi networks').entries()){
   const id=(i+4)+'-'+j;
   bake('child-'+id,48,48,c=>osIcon(c,key,i,0,0));
   bake('help-'+id,256,64,()=>osHelp(i,key,'Folio   /   '+label,name,description.replace('sample ','')),0,128)
  }
 }
 for(const extra of [false,true])bake(extra?'home-extra':'home',256,192,c=>{
  grid(c);
  for(const y of [25,121]){plate(c,33,y,190,46);fill(c,78,y+2,1,42,'#aaa')}
  for(const i of [1,2])originalTile(extra?0:i,32+(i-1)*96,72,96,48);
  footerIcon(5,116,169)
 });
 return out
}
