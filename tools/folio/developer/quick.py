"""Build a private Plus development image, verify it and run two isolated game VMs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

here = Path(__file__).resolve().parent
repo = here.parents[2]
pinned = ['buildroot','system','VERSION','ui/assets','ui/Makefile','tools/folio-theme.py',
          'tools/folio/preview','store/apps']
package_files = [here.parent/name for name in ('classic-image.py','package.py','preflight.html','developer/folio-dev')]
harness = [repo/'tools/qemu-lib.sh', here.parent/'qemu-backend.sh', here.parent/'setup-vm.sh', here.parent/'qemu-snapshot.sh',
           here.parent/'emulator-vm.sh', here/'guest.py', here/'parallel-vm.sh', repo/'tools/test-roms/ds2dtest.nds']


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def digest(path, opener=open):
    with opener(path,'rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()


def fingerprint(values):
    return hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()


def git(*args):
    return subprocess.check_output(['git',*args],cwd=repo,text=True).strip()


def validate_kit(kit):
    parent = (kit/'parent').read_text().strip()
    require(len(parent)==40 and all(c in '0123456789abcdef' for c in parent) and git('rev-parse','--verify',parent+'^{commit}')==parent,
            'Expected the full reviewed foundation commit')
    subprocess.run(['git','diff','--exit-code','--quiet',parent,'--',*pinned],cwd=repo,check=True)
    require(not git('ls-files','--others','--',*pinned), 'Extra foundation files, rebuild the kit')
    tree = kit/'immutable'
    expected = {name:h for h,name in (s.split('  ',1) for s in (kit/'immutable.sha256').read_text().splitlines())}
    files = list(tree.rglob('*'))
    require(not any(p.is_symlink() for p in files), 'Unexpected kit link')
    require(expected and expected=={str(p.relative_to(kit)):digest(p) for p in files if p.is_file()},
            'Changed, missing or additional foundation files')
    return fingerprint([parent,expected,digest(kit/'build')])


def build(kit, mode, dest):
    subprocess.run([kit/'build',mode],cwd=repo,check=True,timeout=1200)
    root = kit/'cache'/mode
    with (root/'build.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_SH)
        state = json.loads((root/'ready.json').read_text())
        require(state['mode']==mode and set(state['outputs'])=={'banana-ui','banana-scrape'},'Wrong build mode')
        for name,sha in state['inputs'].items():
            require(digest(repo/'ui'/name)==sha,'Source changed during compilation')
        for name,sha in state['outputs'].items():
            shutil.copy2(root/'ui'/name,dest/name)
            require(digest(dest/name)==sha,'Stale binary')
        return state['outputs']


def host(kit, reference, result, tmp):
    with (result/'host.log').open('w') as log:
        binary = tmp/'banana-ui'
        build(kit,'host',tmp)
        def run(*args):
            subprocess.run([sys.executable,*args],cwd=repo,check=True,stdout=log,stderr=subprocess.STDOUT,timeout=600)
        run(here/'visual.py','capture',binary,kit/'immutable/themes/folio-blue.json',tmp/'screens')
        run(here/'visual.py','compare',reference,tmp/'screens',result/'diff')
        run(here.parent/'test-home-return.py',binary)
        run(here.parent/'test-play-log.py',binary,kit/'immutable/themes/folio-blue.json')
        run(here.parent/'test-stress.py',binary,'normal')
        run(here.parent/'test-stress.py',binary,'smoke')


def hashes(img):
    return {'compressed':digest(img),'raw':digest(img,gzip.open)}


def verify(folder, key):
    info = json.loads((folder/'manifest.json').read_text())
    img = folder/'dist/FolioDS-Developer-RG-DS-Plus.img.gz'
    require(info['inputs']==key and hashes(img)==info['hashes'],'Cached image changed')
    require((img.parent/(img.name+'.sha256')).read_text().split()==[info['hashes']['compressed'],img.name],
            'Incorrect checksum file')
    require(info['checker']==digest(img.parent/'Check-Folio.html'),'Changed download checker')
    return img,info['hashes']


def package(args, kit_id, tmp):
    work=tmp/'work'
    shutil.copytree(args.kit/'immutable/bin',work/'bin')
    (work/'themes').symlink_to(args.kit/'immutable/themes')
    outputs=build(args.kit,'arm64',work/'bin')
    key=fingerprint([kit_id,outputs,digest(args.base/'alpha.img'),[digest(p) for p in package_files]])
    folder=args.cache/key
    if not folder.exists():
        print('Assembling private development image',flush=True)
        with tempfile.TemporaryDirectory(dir=args.cache) as stage:
            path=Path(stage)
            with (args.out/'pack.log').open('w') as log:
                subprocess.run([sys.executable,package_files[0],args.base,work,path/'dist','--developer'],
                               cwd=repo,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=600)
            img=path/'dist/FolioDS-Developer-RG-DS-Plus.img.gz'
            meta=dict(inputs=key,hashes=hashes(img),checker=digest(path/'dist/Check-Folio.html'))
            (path/'manifest.json').write_text(json.dumps(meta))
            require(validate_kit(args.kit)==kit_id,'Foundation changed during packaging')
            path.rename(folder)
    else:
        print('Rechecking cached image',flush=True)
    return verify(folder,key)


def run(args):
    start=time.monotonic()
    args.out.mkdir(mode=0o700)
    args.cache.mkdir(parents=True,exist_ok=True,mode=0o700)
    kit_id=validate_kit(args.kit)
    head=git('rev-parse','HEAD')
    require(not git('status','--porcelain'), 'Use a clean, reviewed development checkout')
    with (args.cache/'lock').open('a') as lock, tempfile.TemporaryDirectory() as temp:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        tmp=Path(temp)
        with ThreadPoolExecutor(max_workers=1) as executor:
            checks=executor.submit(host,args.kit,args.reference,args.out,tmp)
            img,sha=package(args,kit_id,tmp)
            vmkey=fingerprint([sha,[digest(p) for p in harness],subprocess.check_output(
                ['qemu-system-aarch64','--version'],text=True)])
            snapshot=args.cache/('setup-'+vmkey)
            subprocess.run([here/'parallel-vm.sh',img,args.out/'vm',snapshot],check=True)
            checks.result()
        require(validate_kit(args.kit)==kit_id and git('rev-parse','HEAD')==head and not git('status','--porcelain'),
                'Inputs moved during tests')
        require(hashes(img)==sha,'Changed image')
        report=dict(result='development only',release=False,head=head,image=str(img),sha256=sha,
                    seconds=round(time.monotonic()-start,2))
        (args.out/'development.json').write_text(json.dumps(report,indent=2)+'\n')
        print('PASS development checks in',report['seconds'],'s. Release checks still required.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('kit','base','reference','cache','out'):
        parser.add_argument(name,type=lambda p:Path(p).resolve())
    os.umask(0o077)
    os.environ.update(FOLIO_DEVELOPER='1',PYTHONOPTIMIZE='0',PYTHONDONTWRITEBYTECODE='1')
    os.environ.pop('FOLIO_SOURCE',None)
    run(parser.parse_args())
