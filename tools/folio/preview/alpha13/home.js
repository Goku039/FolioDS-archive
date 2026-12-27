// Use integer coordinates on the 256 by 192 DS grid. No captured frames
// are involved in the home tiles or in the settings lift animation.
function miniDS(x,y,ink='#242424'){
 const b=(a,t,w,h,col=ink)=>fill(D,x+a,y+t,w,h,col);
 b(1,0,16,9);b(2,1,14,7,'#f8f8f8');b(5,2,8,5);
 b(0,9,18,9);b(1,10,16,7,'#f8f8f8');b(5,11,8,5);
 b(1,13,3,1);b(2,12,1,3);b(14,14,1,1);b(15,12,1,1)
}
function smallWireless(x,y){
 fill(D,x,y,16,16,'#222');
 for(const [i,start] of [2,4,6].entries()){
  const top=y+3+i*3,w=16-2*start;
  fill(D,x+start,top,w,1,'white');fill(D,x+start-1,top+1,2,1,'white');
  fill(D,x+15-start,top+1,2,1,'white')
 }
 fill(D,x+7,y+12,2,2,'white');
 for(let i of [1,12])fill(D,x+i,y+13,3,2,'white')
}
function pictoLabel(x,y){
 // The thin, square lettering needs consistent one-pixel strokes even at 1x.
 const b=(l,t,w=1,h=1)=>fill(D,x+l,y+t,w,h,'#1d1d1d');
 const box=(l,w)=>{b(l,0,w);b(l,8,w);b(l,0,1,9);b(l+w-1,0,1,9)};
 const C=l=>{b(l,0,8);b(l,8,8);b(l,0,1,9)};
 const T=l=>{b(l,0,9);b(l+4,0,1,9)};
 b(0,0,1,9);b(0,0,8);b(0,5,8);b(7,0,1,6);b(10,0,1,9);
 C(13);T(22);box(33,9);b(35,2);b(39,2);b(35,5);b(39,5);b(36,6,3);
 C(44);b(54,0,1,9);b(61,0,1,9);b(54,4,8);
 b(64,0,1,9);b(71,0,1,9);b(64,0,8);b(64,5,8);T(73)
}
function originalTile(i,x,y,w,h){
 plate(D,x+1,y+1,w-2,h-2);
 if(i===1){
  pictoLabel(x+7,y+16);smallWireless(x+78,y+30)
 }else if(i===2){
  fill(D,x+3,y+3,w-6,13,'#fff');fill(D,x+3,y+16,w-6,1,'#aaa');
  text(D,'DS Download Play',x+48,y+9,87,14);
  miniDS(x+18,y+22);miniDS(x+52,y+22);
  for(let j=0;j<3;j++)fill(D,x+39+j*4,y+30-3*j,1,2+j*6,'#222');
  smallWireless(x+78,y+30)

 }
}
function footerIcon(i,x,y){
 if(i===5){
  fill(D,x+2,y+1,20,20,'#777');fill(D,x+3,y+2,18,18,'white');
  miniDS(x+3,y+2,'#474747');return
 }
 if(i===4){
  const gold='#c3870a';
  fill(D,x+9,y+8,6,6,gold);fill(D,x+10,y+9,4,4,'#ffdc4e');
  for(let j=-1;j<=1;j++)for(let k=-1;k<=1;k++)if(j||k)fill(D,x+11+j*(k?4:6),y+10+k*(j?4:6),2,2,gold);
  return
 }
 const ink=prefs.ring?accent():'#444';
 for(let j=0;j<12;j++){
  const width=[6,8,10,10,12,12,12,12,10,10,8,6][j];
  fill(D,x+12-width/2,y+6+j,width,1,ink);
  if(j&&j<11)fill(D,x+13-width/2,y+6+j,width-2,1,'#fff')
 }
 fill(D,x+11,y+8,1,5,ink);fill(D,x+11,y+12,4,1,ink);
 for(let a of [5,16]){fill(D,x+a,y+5,3,2,ink);fill(D,x+a+1,y+7,1,1,ink);fill(D,x+a+1,y+17,1,2,ink)}
}
