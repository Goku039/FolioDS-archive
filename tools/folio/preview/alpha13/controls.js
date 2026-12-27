// Fixed-size pixel masks keep all controller glyphs independent of font bearings.
const glyphs={
 A:[14,17,17,31,17,17,17], B:[30,17,17,30,17,17,30],
 X:[17,17,10,4,10,17,17], Y:[17,17,10,4,4,4,4],
 L:[16,16,16,16,16,16,31], R:[30,17,17,30,20,18,17]
};
function keyBadge(c,key,x,y){
 c.fillStyle='#242424';c.beginPath();c.arc(x,y,6,0,Math.PI*2);c.fill();
 glyphs[key].forEach((mask,j)=>{
  for(let i=0;i<5;i++)if(mask&(16>>i))fill(c,x+i-2.5,y+j-3.5,1,1,'white')
 })
}
function keyControl(key,caption,x,y,w,h=18,size=14,after=false){
 plate(D,x,y,w,h);
 D.save();font(D,size);D.textAlign='left';D.textBaseline='alphabetic';
 const m=D.measureText(caption),ink=m.actualBoundingBoxRight+m.actualBoundingBoxLeft;
 const width=Math.min(ink,w-21),cy=y+h/2,left=x+(w-width-15)/2;
 keyBadge(D,key,Math.round((left+(after?width+9:6))*2)/2,cy);
 D.translate(left+(after?0:15),cy);D.scale(width/Math.max(ink,1),1);
 D.fillStyle='#222';
 D.fillText(caption,m.actualBoundingBoxLeft,(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2);
 D.restore()
}
function footer(b='Go back',a='Confirm'){
 if(b)keyControl('B',b,32,172,80);
 if(a)keyControl('A',a,144,172,80)
}
function shoulder(folio){
 if(folio)keyControl('L','DS',8,3,57);
 else keyControl('R','Folio',184,3,64,18,14,true);
 for(let i=0;i<2;i++){
  fill(D,121+9*i,9,5,5,'#0004');
  fill(D,122+9*i,10,3,3,Number(folio)===i?'#fff':'#fff4')
 }
}
// The legacy pause screen is a capture. Replace the embedded button hints, too.
const capturedTiles=tiles;
tiles=function(){
 capturedTiles();
 set(D);fill(D,0,166,256,26,'#f4f4f4');
 if(layout()[0]===3){
  keyControl('B','Back',6,170,67);
  keyControl('X','Hotkeys',84,170,88);
  keyControl('A','Select',183,170,67)
 }else footer('Back','Select')
};

let turn=null,folioIndex=0;
function capture(c){
 const image=document.createElement('canvas');
 image.width=c.canvas.width;image.height=c.canvas.height;
 image.getContext('2d').drawImage(c.canvas,0,0);return image
}
function changeSettingsPage(right){
 // The two selectors are peers. Leaving either one returns to Home.
 const outgoing=[capture(U),capture(D)];
 if(right){
  mode='list';paths.length=0;paths.push({name:'Folio',idx:folioIndex,start:0,born:performance.now()-500});
  returnMode='home';selection=null;paint()
 }else{
  folioIndex=state().idx;enter('main','still')
 }
 cue(right?'group':'collapse');
 if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 turn={right,outgoing,incoming:[capture(U),capture(D)],start:performance.now()};
 paint()
}
function drawTurn(){
 const {right,outgoing,incoming,start}=turn;
 const t=clamp((performance.now()-start)/275);
 if(t===1){turn=null;return false}
 const distance=Math.round(1024*t*t*(3-2*t)),offset=(right?-1:1)*distance;
 [U,D].forEach((c,i)=>{
  c.save();c.resetTransform();
  // Keep the clock and the common footer still. Move both pages in one frame.
  c.drawImage(outgoing[i],0,0);
  c.beginPath();c.rect(0,i?0:512,1024,i?672:256);c.clip();
  c.drawImage(outgoing[i],offset,0);c.drawImage(incoming[i],offset+(right?1024:-1024),0);
  c.restore()
 });
 frameID=requestAnimationFrame(paint);return true
}
function settle(){if(turn){turn=null;paint()}}
