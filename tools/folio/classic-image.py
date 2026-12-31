"""Build an RG DS Plus test image from the pinned private Alpha 1.2.1 base.

Arguments: directory containing alpha.img, staging directory, output directory,
private signing key with optional --private to omit update packaging
(or --development / --developer for a local image without a signed update). Stage bin/{banana-ui,banana-scrape,folio-manager,folio-unpack,
bananads,libsuperdrastic.so,libsuperdrastic-vm.so} and the generated themes directory. See docs/FOLIO-NATIVE.md.
"""
import gzip
import json
import shutil
import struct
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path
from package import pack, digest
from hall_package import stage as stage_proxy

if not __debug__:
    raise RuntimeError("Image checks require assertions")
repo = Path(__file__).resolve().parents[2]
private = len(sys.argv)==6 and sys.argv[5]=='--private'
if len(sys.argv)!=5 and not private:
    raise ValueError('expected base work dst key [--private] or base work dst --developer/--development')
base, work, dst = (Path(x).resolve() for x in sys.argv[1:4])
developer = sys.argv[4] == '--developer'
development = developer or sys.argv[4] == '--development'
if private and development:
    raise ValueError('Choose private or development mode')
if (private or development) and (dst.exists() or (work/'payload').exists()):
    raise ValueError('Use fresh output and payload directories for private or development images')
old = base/'alpha.img'
assert digest(old).hexdigest() == '24ea5867de74174db2e09f5f255486393483ae0348e6a6f9ac07746ebb9f6bcd'
start, stop = 163840*512, 688128*512
with old.open('rb') as f:
    f.seek(1024+128+32)
    assert struct.unpack('<QQ',f.read(16)) == (163840,688127)
version = (repo/'VERSION').read_text().strip()
stage = 'Alpha 1.5 Test 14a'
stem = 'FolioDS-Alpha1.5-Test14a-RG-DS-Plus'
if private:
    import os
    os.umask(0o077)
    stem += '-Private'
elif developer:
    stage = 'Developer Mode (unverified)'
    stem = 'FolioDS-Developer-RG-DS-Plus'
elif development:
    stage = 'Development (unverified)'
    stem = 'FolioDS-Dev-RG-DS-Plus'
dst.mkdir(exist_ok=not (private or development))
payload = work/'payload'
meta = work/'meta'
for d in (payload, meta, work/'boot/a', work/'boot/extlinux'):
    d.mkdir(exist_ok=True,parents=True)
# Read the exact boot assets on the inherited FAT partition for the signed update.
for filename in ('extlinux/extlinux.conf','a/Image','a/boot-confirm','a/rk3568-anbernic-rg-ds-plus.dtb'):
    target = work/'boot'/filename
    sp.run(['mcopy','-o','-i',str(old)+'@@16777216','::/'+filename,target],check=True)
    if filename.startswith('a/'):
        shutil.copyfile(target,payload/target.name)
assert (work/'boot/extlinux/extlinux.conf').read_text().startswith('DEFAULT a\n')
(payload/'VERSION').write_text(version+'\n')
(payload/'board').write_text('rgds-plus\n')
(meta/'version').write_text(version+'\n')
(meta/'stage').write_text(stage+'\n')
(meta/'build').write_text('Folio DS '+stage+' (RG DS Plus)\n')
src = repo/'system/rootfs'
shutil.copyfile(src/'etc/banana/folio.pub',meta/'folio.pub')

def original(path):
    return sp.check_output(['unsquashfs','-o',str(start),'-cat',old,path])

assert original('etc/banana/folio.pub') == (meta/'folio.pub').read_bytes()
mods = {'etc/banana/'+p:(meta/p).read_bytes() for p in ('version','build','stage','folio.pub')}
mods['usr/lib/os-release'] = original('usr/lib/os-release').replace(b'0.9.0-folio.4',version.encode()).replace(b'Alpha 1.2.1',stage.encode())
assert stage.encode() in mods['usr/lib/os-release']
config = original('etc/banana/settings.conf')
assert b'theme = user:folio-blue' in config and b'nds_companion = off' in config
mods['etc/banana/settings.conf'] = config
helpers = 'boot-guard firstboot folio-save nds-saves run-nds run-bananads run-drastic share sftp-session sd2 update'.split()
for name, body in stage_proxy(work/'raofflineproxy-3.3.0-alpha1.tar.gz').items():
    mods['usr/lib/folio-ra/'+name] = body
# Only the nine Pokémon guides belong in the runtime image. The generic
# guide catalogue remains available to the archived Companion host tests.
pokemon = src/'usr/share/banana/companions/nds-pokemon'
guides = sorted(pokemon.glob('*.json'))
assert {g.stem for g in guides} == {
    'diamond', 'pearl', 'platinum', 'heartgold', 'soulsilver', 'black', 'white', 'black2', 'white2'
}
for guide in guides:
    assert guide.is_file() and not guide.is_symlink() and guide.stat().st_size > 0,guide
    mods[guide.relative_to(src).as_posix()] = guide.read_bytes()
for name in ['usr/share/banana/letter-lab-Copyright.txt','etc/init.d/rcS','usr/bin/banana-ui-session',
             *['usr/share/banana/slot-sfx/'+f for f in ('ds_insert.pcm','ds_eject.pcm','COPYING','NOTICE')],
             *['usr/libexec/banana/'+h for h in helpers]]:
    mods[name] = (src/name).read_bytes()
# The private baseline already contains the upstream runner. Apply the same
# change as Buildroot and reject any baseline with different runner bytes.
runner = 'usr/lib/superdrastic/superdrastic-run'
with tempfile.TemporaryDirectory(dir=work) as tmp:
    path = Path(tmp)/'superdrastic-run'
    path.write_bytes(original(runner))
    assert digest(path).hexdigest() == '03099ae99f6c5e5085a8ed4c5faf31bebf1e73c033d9feb0b89fd2c02337468f'
    patch = repo/'buildroot/package/superdrastic/0004-folio-display-failure.patch'
    sp.run(['patch','--batch','--forward','--fuzz=0',path,'-i',patch],check=True)
    mods[runner] = path.read_bytes()
for name in ('usr/libexec/banana/folio-unpack','usr/libexec/banana/folio-manager',
             'usr/lib/superdrastic/libsuperdrastic.so','usr/lib/superdrastic/libsuperdrastic-vm.so',
             'usr/bin/banana-ui','usr/bin/bananads','usr/bin/banana-scrape'):
    data = (work/'bin'/Path(name).name).read_bytes()
    assert data[:5] == b'\x7fELF\x02' and data[18:20] == b'\xb7\x00', name
    if name.startswith('usr/lib/superdrastic/') or name in ('usr/bin/banana-ui','usr/bin/bananads'):
        marker = b'--folio-ra-hash' if name=='usr/bin/banana-ui' else b'/run/banana/hall/ra.sock'
        if marker not in data:
            raise ValueError(f'Rebuild {name} with offline achievement support')
        if b'FOLIO_SWITCH_RESULT' not in data:
            raise ValueError(f'Rebuild {name} with Game Switcher support')
    if name.startswith('usr/lib/superdrastic/'):
        # A private build may stage old binaries even with a current patch tree.
        # Reject old shortcut-enabled builds while requiring slot and swap controls.
        if any(marker in data for marker in (b'resume_hotkey_state\0', b'F + R\0', b'F + L\0')):
            raise ValueError(f'{name} still has quick-state shortcuts')
        for marker in (b'resume_menu_save\0', b'resume_menu_load\0', b'DSFLIP_SWAP_BUTTONS\0'):
            if marker not in data:
                raise ValueError(f'Rebuild {name} with slot and screen controls (missing {marker!r})')
    mods[name] = data
if developer:
    # No extra network service. This helper exists only in private preview images.
    assert b'Folio developer v1:' in mods['usr/bin/banana-ui']
    mods['usr/libexec/banana/folio-dev'] = (Path(__file__).parent/'developer/folio-dev').read_bytes()
    session = 'usr/bin/banana-ui-session'
    normal = b'exec /usr/bin/banana-ui >> "$LOG" 2>&1'
    assert mods[session].count(normal) == 1
    hook = b'if [ -f "$R/dev/approved" ]; then exec /usr/libexec/banana/folio-dev start >> "$LOG" 2>&1; fi\n'
    mods[session] = mods[session].replace(normal, hook + normal)
else:
    assert b'Folio developer v1:' not in mods['usr/bin/banana-ui'], 'Use a normal launcher for non-developer images'
themes = work/'themes'
assert (themes/'folio-blue.json').is_file()
for theme in themes.glob('folio-*.json'):
    theme_data = json.loads(theme.read_bytes())
    assert theme_data['input']['home'].get('switcher')=='deck:third',theme
    assert theme_data['input']['home'].get('hall')=='deck:3',theme
    assert theme_data['input']['home'].get('music')=='deck:1',theme
    assert theme_data['input']['library'].get('collections')=='shelf:collections',theme
    assert theme_data['input']['home'].get('studio')=='deck:2',theme
    tabs = [node['onTap'] for node in theme_data['screens']['library']['bottom']
            if node.get('onTap', '').startswith('do:shelf:')]
    assert tabs == ['do:shelf:nds', 'do:shelf:favorites', 'do:shelf:recently-played','do:shelf:collections'], theme
    for view in ('library','launch'):
        nodes=theme_data['screens'][view]['top']
        rail=next(node for node in nodes if node.get('source')=='games')
        assert any(child.get('src')=='=item.cart' and child.get('folioFront')
                   for child in rail['item']['children']), (theme,view)
    icons = theme_data['icons']
    for symbol in ('classic-card','classic-board','classic-board-ir','classic-grid','classic-child-1-0','classic-child-2-3','classic-home'):
        assert (themes/icons[symbol]).is_file()
for path in sorted(themes.rglob('*')):
    if path.is_file():
        assert not path.is_symlink() and path.suffix.lower() in ('.png','.wav','.json','.ttf'),path
        mods['usr/share/banana/themes/'+str(path.relative_to(themes))] = path.read_bytes()
print('Staging',len(mods),'files',flush=True)
root = payload/'rootfs.squashfs'
stamp = int(time.time())
with tempfile.TemporaryDirectory() as temp:
    scratch = Path(temp)
    source = scratch/'base.pf'
    pf = scratch/'overlay.pf'
    sp.run(['unsquashfs','-no-progress','-o',str(start),'-pf',source,old],check=True)
    with source.open('rb') as f,pf.open('wb') as out:
        modes = {}
        for line in f:
            if line==b'# START OF DATA - DO NOT MODIFY\n':
                assert f.readline()==b'#\n'
                break
            if line.startswith(b'#'):
                continue
            parts=line.split(b' ')
            name=parts[0].decode()
            if name == 'usr/share/banana/companions/nds' or name.startswith('usr/share/banana/companions/nds/'):
                continue
            modes[name]=parts[3].decode()
            if name not in mods:
                out.write(line)
        else:
            raise ValueError('Missing pseudo-file data')
        dirs={str(p) for n in mods for p in Path(n).parents if str(p)!='.' and str(p) not in modes}
        for name in sorted(dirs):
            out.write(f'{name} D {stamp} 755 0 0\n'.encode())
        offset=source.stat().st_size-f.tell()
        for name,data in mods.items():
            assert not any(c.isspace() for c in name)
            mode=modes.get(name,'755' if name == 'usr/libexec/banana/folio-dev' else '644')
            if name.startswith(('usr/bin/','usr/libexec/','etc/init.d/')):
                assert mode=='755',name
            out.write(f'{name} R {stamp} {mode} 0 0 {len(data)} {offset} 0\n'.encode())
            offset+=len(data)
        out.write(b'# START OF DATA - DO NOT MODIFY\n#\n')
        shutil.copyfileobj(f,out,1024**2)
        for data in mods.values():
            out.write(data)
    source.unlink()
    empty = scratch/'empty'
    empty.mkdir()
    sp.run(['mksquashfs',empty,root,'-pf',pf,'-comp','zstd','-Xcompression-level','12',
            '-root-mode','755','-root-uid','0','-root-gid','0','-processors','3',
            '-noappend','-no-progress','-no-xattrs'],check=True)
    assert root.stat().st_size < stop-start
    check = scratch/'check'
    sp.run(['unsquashfs','-no-progress','-d',check,root,*mods.keys()],check=True)
    for n,data in mods.items():
        assert (check/n).read_bytes()==data,n
print('Verified all replacements and root size',root.stat().st_size,flush=True)
img = dst/(stem+'.img.gz')
# Stream into gzip to avoid another complete card image on the build host.
def image_chunks():
    with old.open('rb') as basefile,root.open('rb') as fs:
        for source,n in [(basefile,start),(fs,root.stat().st_size),(None,stop-start-root.stat().st_size),
                         (basefile,old.stat().st_size-stop)]:
            if source is basefile and basefile.tell():
                basefile.seek(stop)
            while n:
                size=min(n,1024**2)
                block=source.read(size) if source else bytes(size)
                assert len(block)==size
                yield block
                n-=size

with img.open('xb') as out, gzip.GzipFile(filename='',mode='wb',fileobj=out,compresslevel=3,mtime=0) as stream:
    for block in image_chunks():
        stream.write(block)
with gzip.open(img,'rb') as g,old.open('rb') as basefile,root.open('rb') as fs:
    for source,n in [(basefile,start),(fs,root.stat().st_size),(None,stop-start-root.stat().st_size),
                     (basefile,old.stat().st_size-stop)]:
        if source is basefile:
            source.seek(g.tell())
        while n:
            size=min(n,1024**2)
            expected=source.read(size) if source else bytes(size)
            assert len(expected)==size and g.read(size)==expected
            n-=size
    assert not g.read(1)
checksum=digest(img).hexdigest()
(dst/(img.name+'.sha256')).write_text(checksum+'  '+img.name+'\n')
checker=Path(__file__).with_name('preflight.html').read_text().replace('Alpha 1.2.1',stage)
checker=checker.replace('219949779',str(img.stat().st_size)).replace('be73d9ae18b2d51a7dc748b994d7777868f43bf112b246a6640e48150238a5fd',checksum)
assert checksum in checker and str(img.stat().st_size) in checker
(dst/'Check-Folio.html').write_text(checker)
print('Verified compressed image',checksum,flush=True)
if not (private or development):
    print(pack(payload, Path(sys.argv[4]).resolve(), dst))
