// User-selected files only. Read the DS header and static icon region, never
// execute a ROM or request access to a folder, save file or external service.
let importEpoch=0;
const basename=n=>n.replace(/\.[^.]+$/,'').trim();
const normalize=n=>n.normalize('NFC').toLowerCase().trim();
async function readHeader(file){
 if(file.size<512)throw Error('Short header');
 const header=new DataView(await file.slice(0,512).arrayBuffer());
 const code=String.fromCharCode(...new Uint8Array(header.buffer,12,4)).replace(/[^A-Za-z0-9]/g,'');
 const meta={revision:header.getUint8(30),code:code.length===4?code:'NDS',dsiOnly:header.getUint8(0x12)===3};
 const offset=header.getUint32(0x68,true);
 if(offset<512||offset+0x240>file.size)return meta;
 const banner=new DataView(await file.slice(offset,offset+0x240).arrayBuffer());
 if(![1,2,3,259].includes(banner.getUint16(0,true)))return meta;
 // English title block in the DS banner. Keep the original lines together.
 if(offset+0x440<=file.size){
  const bytes=await file.slice(offset+0x340,offset+0x440).arrayBuffer();
  const title=new TextDecoder('utf-16le').decode(bytes).split('\0')[0];
  if(!/[\u0001-\u0008\u000b\u000c\u000e-\u001f\ufffd]/.test(title))
   meta.lines=title.split(/\r?\n/).map(s=>s.trim()).filter(Boolean).slice(0,3)
 }
 const c=surface(32),pixels=c.createImageData(32,32);
 let opaque=0;
 for(let i=0;i<1024;i++){
  const x=(i>>6&3)*8+(i&7),y=(i>>8)*8+(i>>3&7);
  const index=banner.getUint8(32+(i>>1))>>((i&1)*4)&15;
  if(!index)continue;
  const p=banner.getUint16(544+index*2,true);
  const rgb=[0,5,10].map(n=>Math.round((p>>n&31)*255/31));
  pixels.data.set([...rgb,255],(x+y*32)*4);opaque++
 }
 if(opaque){c.putImageData(pixels,0,0);meta.icon=c.canvas}
 return meta
}
async function pictureFor(file){
 if(file.size>16777216)throw Error('Image exceeds 16 MiB');
 const bitmap=await createImageBitmap(file);
 try{
  const s=Math.min(1,384/Math.max(bitmap.width,bitmap.height));
  const c=surface(Math.max(1,Math.round(s*bitmap.width)),Math.max(1,Math.round(s*bitmap.height)));
  c.drawImage(bitmap,0,0,c.canvas.width,c.canvas.height);return c.canvas
 }finally{bitmap.close()}
}
function installFiles(){
 importEpoch++;
 const chooser=$('#localFiles'),note=$('#fileNote');
 chooser.disabled=false;chooser.value='';
 chooser.onchange=async()=>{
  const epoch=++importEpoch;
  const files=Array.from(chooser.files);chooser.value='';chooser.disabled=true;
  let added=0,pictures=0,guides=0,shaders=0,skipped=0,first;
  const ids=new Map(names.map((n,i)=>[normalize(localArt.get(i)?.stem??n),i]));
  note.textContent='Reading local titles and artwork…';
  for(const file of files.sort((a,b)=>Number(/\.nds$/i.test(b.name))-Number(/\.nds$/i.test(a.name)))){
   if(epoch!==importEpoch)return;
   const title=basename(file.name);
   const suffix=/\.(libretro|igdb|twilightboxart)$/i.exec(title);
   const isPicture=/\.(png|jpe?g|webp)$/i.test(file.name);
   const source=isPicture&&suffix&&!ids.has(normalize(title))?artSources.find(x=>normalize(x)===normalize(suffix[1])):null;
   const key=normalize(source?title.slice(0,suffix.index):title);
   let id=ids.get(key);
   try{
    if(!key){skipped++;continue}
    if(/^[A-Za-z0-9._+-]+\.frag$/.test(file.name)){
     // Mirror the launcher's card list without reading or executing shader text.
     const label=title+' (card)';
     if(!cardShaders.has(label)){cardShaders.add(label);shaders++}
     continue
    }
    if(/\.nds$/i.test(file.name)){
     if(id!==undefined&&id>=scenes.length){skipped++;continue}
     const meta=await readHeader(file);
     if(epoch!==importEpoch)return;
     // Keep files separate from the five built-in cards and the Orchard save example.
     meta.stem=title;
     let display=title;
     for(let n=1;display==='Orchard'||names.includes(display);n++){
      display=title+(n===1?' (local)':' (local '+n+')')
     }
     id=names.length;names.push(display);ids.set(key,id);localArt.set(id,meta);added++;
     data.Search.push(row(display,'nds','Show this local card.',()=>openShelf(0,id)));
    }else if(id!==undefined&&/\.(txt|md)$/i.test(file.name)){
     const guide=await file.slice(0,131072).text();
     if(epoch!==importEpoch)return;
     localArt.set(id,{...localArt.get(id),guide});guides++
    }else if(isPicture){
     const img=await pictureFor(file);
     if(epoch!==importEpoch)return;
     coverFiles.set(title,img);
     if(id===undefined){skipped++;continue}
     const prev=localArt.get(id);
     localArt.set(id,source?{...prev,covers:{...prev?.covers,[source]:img},picture:prev?.picture||img}:{...prev,picture:img});
     labels.delete(id);pictures++
    }else{skipped++;continue}
    first??=id
   }catch{skipped++}
  }
  if(epoch!==importEpoch)return;
  chooser.disabled=false;chooser.blur();
  note.textContent=added+(added===1?' game added':' games added')+' · '+pictures+(pictures===1?' image matched':' images matched')+(shaders?' · '+shaders+' shader names':'')+(guides?' · '+guides+' guides':'')+(skipped?' · '+skipped+' skipped (duplicate, unreadable or unmatched)':'');
  if(first!==undefined){home=classicLayout?3:0;openShelf(0,first)}
 }
}
