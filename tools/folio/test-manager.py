"""Exercise the fixture-only manager with disposable games and both save formats."""
import fcntl
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import tempfile

here = Path(__file__).resolve().parent
lib = here.parents[1] / 'system/rootfs/usr/libexec/banana'
with tempfile.TemporaryDirectory() as folder:
    tmp = Path(folder)
    root, run, app = tmp/'tf1', tmp/'run', tmp/'manager'
    name = "Orchard's test (EU) [2]"
    rom = tmp/'tf2'/f'{name}.nds'
    dsv = root/'drastic/backup'/f'{name}.dsv'
    sav = root/'saves/nds'/f'{name}.sav'
    resume = root/'drastic/savestates'/f'{name}.resume.dss'
    resume2 = root/'states/nds'/f'{name}.resume.mst'
    slots = {resume.with_name(f'{name}_{n}.dss'): bytes([n])*128 for n in range(8)}
    def intact():
        return all(path.read_bytes()==blob for path,blob in slots.items())
    for path in (run, rom.parent, dsv.parent, sav.parent, resume.parent, resume2.parent):
        path.mkdir(parents=True,exist_ok=True)
    for path, blob in slots.items():
        path.write_bytes(blob)
    rom.write_bytes(b'test')
    env = dict(os.environ,BANANA_ROOT=str(root),BANANA_RUN=str(run),FOLIO_TEST_CARD='1')
    subprocess.run(['g++','-Wall','-Wextra','-Werror','-std=c++17','-DFOLIO_FIXTURE',
                    here/'manager.cpp','-lcrypto','-o',app],check=True)

    def cmd(*args,status=0):
        p = subprocess.run(args,capture_output=True,env=env,text=True)
        assert p.returncode==status,(args,p.stdout,p.stderr)
        return p.stdout
    def act(op,arg='all',status=0):
        return cmd(app,name,op,arg,status=status)
    def sync(*args,status=0):
        return cmd('sh',lib/'nds-saves',rom,*args,status=status)

    old = bytes(range(256))*2
    footer = bytes(86)+struct.pack('<I',512)+bytes(16)+b'|-DESMUME SAVE-|'
    dsv.write_bytes(old+footer)
    sav.write_bytes(b'b'*512)
    for state in (resume,resume2):
        state.write_bytes(b'state')
    assert 'differ' in act('check')
    sync('--prefer','dsv',status=3)
    assert dsv.read_bytes()==old+footer and sav.read_bytes()==b'b'*512
    act('protect')
    pin = hashlib.sha256(old+footer).hexdigest()+'.dsv'
    assert pin in cmd(app,'saves') and 'Protected' in cmd(app,'saves')
    act('resume')
    assert not resume.exists() and not resume2.exists() and intact()
    for state in (resume,resume2):state.write_bytes(b'state')
    act('choose','sav')
    assert dsv.read_bytes()==sav.read_bytes()==b'b'*512
    assert not resume.exists() and not resume2.exists() and intact()
    act('pinned',pin)
    assert dsv.read_bytes()==old+footer and sav.read_bytes()==old
    sync('--prefer','dsv')
    act('export','dsv')
    assert next((root/'banana/folio-exports').glob('*/*.dsv')).read_bytes()==old+footer
    print('PASS choose, protect, export, valid DSV footer, resume isolation, original conflict preserved')
    snap = next((root/'banana/folio-backups'/dsv.name).glob('*.dsv'))
    original = snap.read_bytes()
    snap.write_bytes(b'x'*len(original))
    assert 'checksum failed' in act('restore',snap.name,1)
    assert dsv.read_bytes()==old+footer
    snap.write_bytes(original)
    act('restore',snap.name)
    marker = root/'banana/folio-pending'/name
    marker.write_text('interrupted')
    sync('--prefer','sav',status=6)
    assert 'Interrupted' in cmd(app,'saves')
    act('pinned',pin)
    assert not marker.exists()
    with (run/'save.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        assert 'Sync' in act('protect',status=1)
    cmd(app,'../other','choose','sav',status=1)
    act('restore','../X.dsv',1)
    dsv.write_bytes(bytes(512))
    act('choose','dsv',1)
    dsv.write_bytes(old+bytes(106)+b'|-DESMUME SAVE-|')
    act('choose','dsv',1)
    assert sav.read_bytes()==old
    cmd(app,'report')
    assert 'TF1' in (root/'banana/logs/folio-health.txt').read_text()
    assert list(rom.parent.iterdir())==[rom] and rom.read_bytes()==b'test'
    (run/'data-failed').touch()
    sync('--played')  # the lifecycle record still needs to finish after a failed snapshot
    assert (run/'folio-warning').is_file()
    print('PASS corruption, interrupted restore, server lock, blank and malformed saves, TF2, backup warning')
    assert intact()
    print('PASS all eight manual slots preserved across save operations')
