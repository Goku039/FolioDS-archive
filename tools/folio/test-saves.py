"""Isolated data partition and TF2 fixtures. No emulator or personal saves."""
from pathlib import Path
import os, subprocess, tempfile, hashlib
tools=Path(__file__).resolve().parents[2]/'system/rootfs/usr/libexec/banana'
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    data=t/'tf1'
    runtime=t/'run'
    name="Folio's Test (EU) [2]"
    rom=t/'tf2/roms/nds'/(name+'.nds')
    dsv=data/'drastic/backup'/(name+'.dsv')
    sav=data/'saves/nds'/(name+'.sav')
    snaps=data/'banana/folio-backups'/dsv.name
    for d in (runtime,rom.parent,dsv.parent,sav.parent,t/'bin'):d.mkdir(parents=True)
    rom.write_bytes(b'rom-test')
    env=dict(os.environ, BANANA_ROOT=str(data),BANANA_RUN=str(runtime), FOLIO_TEST_CARD='1', PATH=str(t/'bin')+':'+os.environ['PATH'])
    def call(*args,expect=0):
        p=subprocess.run(['sh',tools/'nds-saves',rom,*args],env=env,capture_output=True)
        assert p.returncode==expect,(args,p.stdout,p.stderr,p.returncode)
    def snapshots():
        files=sorted(snaps.glob('*.dsv'))
        for f in files:assert hashlib.sha256(f.read_bytes()).hexdigest()==f.name.split('.')[1]
        return [f.read_bytes()[0] for f in files]
    call('--prefer','dsv')
    for i in range(1,8):
        dsv.write_bytes(bytes([i])*512)
        call('--played')
    assert snapshots()==[3,4,5,6,7]
    call('--prefer','sav')
    assert snapshots()==[3,4,5,6,7] and sav.read_bytes()==dsv.read_bytes()
    call('--played')
    sav.write_bytes(b'z'*512)
    call('--played')
    call('--prefer','dsv')
    assert dsv.read_bytes()==sav.read_bytes()==b'z'*512
    assert len(list((snaps.parent/sav.name).glob('*.sav')))==2
    call('--played')
    assert snapshots()==[4,5,6,7,122]
    (runtime/'data-failed').touch()
    call('--prefer','sav',expect=6)
    (runtime/'data-failed').unlink()
    def stub(name,cmd):
        path=t/'bin'/name
        path.write_text('#!/bin/sh\n'+cmd+'\n')
        path.chmod(0o755)
        return path
    stub('df','echo "card 10000 9900 100 99% /data"')
    call('--prefer','dsv',expect=6)
    (t/'bin/df').unlink()
    dsv.write_bytes(b'Q'*512)
    stub('cp','echo short > "$2"')
    call('--prefer','dsv',expect=6)
    assert snapshots()==[4,5,6,7,122] and sav.read_bytes()==b'z'*512
    (t/'bin/cp').unlink()
    call('--prefer','dsv')
    assert snapshots()==[5,6,7,122,81] and sav.read_bytes()==b'Q'*512
    dsv.write_bytes(b'x'*700)
    call('--prefer','sav',expect=5)
    assert sav.read_bytes()==b'Q'*512
    assert list(rom.parent.iterdir())==[rom] and rom.read_bytes()==b'rom-test'
    print('PASS rotation, duplicate, DSV/SAV sharing, low space, transient data, short write, recovery, corrupt DSV and TF2')
