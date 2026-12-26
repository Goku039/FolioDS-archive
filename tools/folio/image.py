"""Overlay an existing private Test 1 pseudo-file dump and replace only root A."""
from pathlib import Path
import shutil, subprocess, time, sys, struct
from package import pack

repo=Path(__file__).resolve().parents[2]
base, work, dst, key=map(Path,sys.argv[1:])
payload=work/'payload'
payload.mkdir(exist_ok=True)
lib='usr/libexec/banana'
mods={f'{lib}/{f}':repo/'system/rootfs'/lib/f for f in
      ['boot-guard','firstboot','sd2','nds-saves','run-bananads','run-drastic','update','folio-save']}
mods.update({f'etc/banana/{name}':work/'meta'/name for name in ('build','stage','version','folio.pub')})
assert (work/'meta/folio.pub').read_bytes()==(repo/'system/rootfs/etc/banana/folio.pub').read_bytes()
assert (work/'meta/version').read_bytes()==(repo/'VERSION').read_bytes()
for f in ('etc/init.d/rcS','usr/bin/banana-ui-session'):
    mods[f]=repo/'system/rootfs'/f
mods['usr/lib/os-release']=work/'meta/os-release'
mods[lib+'/folio-manager']=work/'bin/folio-manager'
mods[lib+'/folio-unpack']=work/'bin/folio-unpack'
mods['usr/lib/superdrastic/libsuperdrastic.so']=work/'bin/libsuperdrastic.so'
mods['usr/bin/banana-ui']=base/'banana-ui'
import tempfile
scratch=tempfile.TemporaryDirectory(dir=work)
pf=Path(scratch.name)/'alpha.pf'
with (base/'folio.pf').open('rb') as f, pf.open('wb') as out:
    for line in f:
        if line==b'# START OF DATA - DO NOT MODIFY\n':
            assert f.readline()==b'#\n'
            break
        if line.split(b' ',1)[0].decode() not in mods:
            out.write(line)
    else:
        raise ValueError('Missing pseudo-file data')
    offset=(base/'folio.pf').stat().st_size-f.tell()
    for name,path in mods.items():
        mode='644' if name.startswith('etc/banana/') or name=='usr/lib/os-release' else '755'
        size=path.stat().st_size
        out.write(f'{name} R {int(time.time())} {mode} 0 0 {size} {offset} 0\n'.encode())
        offset+=size
    out.write(b'# START OF DATA - DO NOT MODIFY\n#\n')
    shutil.copyfileobj(f,out)
    for path in mods.values():out.write(path.read_bytes())
root=payload/'rootfs.squashfs'
empty=work/'empty'
empty.mkdir(exist_ok=True)
subprocess.run(['mksquashfs',str(empty),str(root),'-pf',str(pf),'-comp','zstd','-Xcompression-level','12',
                '-root-mode','755','-root-uid','0','-root-gid','0','-processors','4','-noappend','-no-progress','-no-xattrs'],check=True)
scratch.cleanup()
assert root.stat().st_size < 256*1024**2
for name,file in mods.items():
    assert subprocess.check_output(['unsquashfs','-cat',str(root),name])==file.read_bytes(),name
for f in (work/'boot/a').iterdir():shutil.copyfile(f,payload/f.name)
(payload/'board').write_text('rgds-plus\n')
shutil.copyfile(work/'meta/version',payload/'VERSION')
img=work/'alpha.img'
shutil.copyfile(base/'test.img',img)
with img.open('r+b') as f:
    f.seek(1024+128+32)
    assert struct.unpack('<QQ',f.read(16))==(163840,688127)
    f.seek(163840*512)
    with root.open('rb') as r:shutil.copyfileobj(r,f)
    f.write(bytes(256*1024**2-root.stat().st_size))
with (dst/'FolioDS-Alpha1.2.1-RG-DS-Plus.img.gz').open('wb') as gz:
    subprocess.run(['gzip','-n','-3','-c',str(img)],stdout=gz,check=True)
print(pack(payload,key,dst))
