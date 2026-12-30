// Compare the offline TF2 checker with the actual starter routes using only synthetic headers.
import {readFileSync} from 'node:fs';
import {strict as assert} from 'node:assert';
import {runInNewContext} from 'node:vm';

const html=readFileSync(new URL('companion-coverage.html',import.meta.url),'utf8');
const header=readFileSync(new URL('../../ui/src/nds/starter_guide.h',import.meta.url),'utf8');
const codes=[...header.matchAll(/\{"([A-Z0-9]{4})","([A-Z0-9]{4})",\{/g)].flatMap(m=>[m[1],m[2]]);
const rows=[], elements={};
const document={getElementById:id=>elements[id]??={
    replaceChildren:()=>{rows.length=0;},
    insertRow:()=>{const row=[]; rows.push(row); return {insertCell:()=>({set textContent(x){row.push(x);}})};}
}};
const context={document};
runInNewContext(html.split('<script>')[1].split('</script>')[0],context);
const files=[...codes,'ZZZZ','ARGE'].map(code=>{
    const data=new Uint8Array(512);
    data.set(Buffer.from(code),12);
    data[30]=3; // manual routes apply across revisions
    return {name:'Renamed.nds',size:data.length,slice:(a,b)=>new Blob([data.slice(a,b)])};
});
await context.scan(files);
assert.equal(rows.length,codes.length+1);
assert.equal(rows.filter(r=>r[3]==='Manual opening guide').length,46);
assert.equal(rows.filter(r=>r[4]==='Manual opening guide').length,codes.length-30);
assert.deepEqual(rows.find(r=>r[0]==='ARGE'),['ARGE',3,2,'Needs a reader','Manual opening guide']);
assert.deepEqual(rows.find(r=>r[0]==='ZZZZ'),['ZZZZ',3,1,'Needs a reader','Needs a reader']);
assert.equal(context.category('C2SE',0,false),'Location tips (experimental)');
assert.match(context.category('C2SE',0),/^Area tracking/);
assert.match(context.category('A2DE',1),/^Manual walkthrough/);
assert.match(context.category('A2DP',0),/^Manual walkthrough/);
assert.match(context.category('BKIP',1),/^Checkpoint tracking/);
assert.match(context.category('BKIE',1),/^Manual walkthrough/);
for (const code of ['AZEE','AZEP']) {
  assert.match(context.category(code,0),/^Saved inventory .*46 pages/);
  assert.match(context.category(code,1),/^Manual walkthrough/);
  assert.equal(context.category(code,0,false),'Manual opening guide');
}
for (const code of ['AMCE','AMCP']) {
  assert.match(context.category(code,0),/^Race and mission tracking/);
  assert.match(context.category(code,1),/^Manual walkthrough/);
}
for (const code of ['AMCJ','AMCK']) assert.match(context.category(code,0),/^Manual walkthrough/);
for (const code of ['ACVE','ACBE','YR9E']) {
  assert.match(context.category(code,0),/^Boss progress/);
  assert.match(context.category(code,1),/^Manual walkthrough/);
  assert.match(context.category(code.slice(0,3)+'P',0),/^Manual walkthrough/);
}
for (const code of ['YFTE','YFTP','YFYE','YFYP']) assert.match(context.category(code,0),/Manual walkthrough.*77 pages/);
for (const code of ['AYWE','AYWP']) {
  for (const rev of [0,1]) assert.match(context.category(code,rev),/^Stage scores .*54 pages/);
  assert.match(context.category(code,2),/^Manual walkthrough/);
}
for (const code of ['AY9E','AY9P']) {
  assert.match(context.category(code,0),/^File 1 stars .*53 pages/);
  assert.match(context.category(code,1),/^Manual walkthrough/);
}
for (const code of ['ASCE','ASCP','ASCJ']) {
  assert.match(context.category(code,0),/^Zone scores .*26 pages/);
  assert.match(context.category(code,1),/^Manual walkthrough/);
}
console.log('PASS offline comparison for',codes.length,'regional codes, duplicates and unknown titles');

for (const code of ['YLTE','C3JE','C3JP','BLFE','BLFP']) {
  assert.match(context.category(code,0),/^Puzzle index .*experimental/);
  assert.match(context.category(code,1),/^Manual walkthrough/);
}
for (const code of ['A5FE','A5FP','YLTP']) assert.match(context.category(code,0),/^Manual walkthrough/);

for(const code of ["TADE","TADP","ANWP","ASNP"]){
  assert.match(context.category(code,0),/experimental/);
  assert.match(context.category(code,1),/^Manual walkthrough/);
}
assert.match(context.category("AMHP",1),/^Room tracking/);
for(const code of ["AMHE","AMHP"]) assert.match(context.category(code,0),/^Manual walkthrough/);
for(const code of ["YMYE","YMYP","CS3E","CS3P"]) assert.match(context.category(code,0),/^Manual walkthrough/);
for (const code of ['ANOP','AP2P','AL8E','AL8P','YAAE']) {
  assert.match(context.category(code,0),/^Selection \(experimental\)/);
  assert.match(context.category(code,1),/^Manual walkthrough/);
}
for (const [code,count] of [['B46E',38],['B46P',38],['BCME',30],['BCMP',30],['BWBX',50],['BWBY',50],['ABUP',30],['AXPE',514],['AXPP',514],['ARYE',26],['ARYP',26],['AWAP',24],['AKUE',18],['AKUP',18],['YCSE',10],['YCSP',10],['AZKP',7],['YQUJ',994],['YQUE',994],['YQUP',994],['YVIE',926],['YVIP',926],['B6FE',21]]) {
  for (const revision of [0,1,255])
    assert.match(context.category(code,revision),new RegExp('^Manual walkthrough.*'+count+' pages'));
}
assert.match(context.category('AS2X',0),/^Chapter unlocks/);
assert.match(context.category('AS2X',1),/^Manual walkthrough/);
assert.match(context.category('YAAP',0),/^Manual walkthrough/);
for(const code of ['YLKE','YLKP']) {
  for(const rev of [0,1,255]) assert.match(context.category(code,rev),/^Manual walkthrough.*18 pages/);
}
