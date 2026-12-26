"""Run against regular files only, including synthetic mountinfo and sysfs."""
from pathlib import Path
import os, subprocess, tempfile
repo=Path(__file__).resolve().parents[2]
base=repo/'system/rootfs'
lib=base/'usr/libexec/banana'
rc=(base/'etc/init.d/rcS').read_text()
functions=rc[rc.index('root_disk() {'):rc.index('SLOT=a;')]
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    sys=root/'sys'
    run=root/'run/banana'
    mounts=root/'mountinfo'
    run.mkdir(parents=True)
    (sys/'dev/block').mkdir(parents=True)
    for disk in [0,1]:
        for p,slot in [(2,'a'),(3,'b')]:
            name=f'mmcblk{disk}p{p}'
            obj=sys/f'block/mmcblk{disk}'/name
            obj.mkdir(parents=True)
            (obj/'uevent').write_text(f'DEVNAME={name}\nPARTNAME=banana-root-{slot}\n')
            (sys/f'dev/block/179:{disk*32+p}').symlink_to(obj)
    def source(part,slot,expect):
        mounts.write_text(f'1 0 179:{part} / / ro - squashfs /dev/root ro\n')
        p=subprocess.run(['sh','-c',functions+'boot_source "$1" "$2" "$3"','test',mounts,sys,slot],capture_output=True,text=True)
        assert p.stdout.strip()==expect and (p.returncode==0)==bool(expect),p
    source(34,'a','/dev/mmcblk1')
    source(3,'b','/dev/mmcblk0')
    source(2,'b','')
    source(51,'a','')
    (sys/'dev/block/179:2/uevent').write_text('DEVNAME=mmcblk0p2\nPARTNAME=wrong\n')
    source(2,'a','')
    print('PASS active root detection, duplicate labels, missing disk, conflicting slot and wrong label')
    # Execute only the launch decision with a stand-in for the menu.
    script=(base/'usr/bin/banana-ui-session').read_text()
    script=script[script.index('R=/run/banana'):].replace('/run/banana',str(run)).replace('/usr/bin/banana-ui','sh '+str(root/'fake')).replace('sleep 2',':')
    (root/'fake').write_text('echo "${FOLIO_RECOVERY:-normal} $*"')
    log=root/'log'
    (run/'data-ready').touch()
    for want in ['normal','normal','1 --theme /usr/share/banana/themes/folio-blue.json','normal']:
        if want=='normal' and (run/'folio-attempts').exists() and (run/'folio-attempts').read_text().strip()=='2':
            (run/'folio-attempts').unlink()
        subprocess.run(['sh','-c',script],env=dict(os.environ,LOG=str(log)),check=True)
        assert log.read_text().splitlines()[-1].strip()==want
    (run/'data-failed').touch()
    subprocess.run(['sh','-c',script],env=dict(os.environ,LOG=str(log)),check=True)
    assert '1 --theme' in log.read_text().splitlines()[-1]
    print('PASS consecutive startup failure recovery, normal startup reset and storage recovery')
    # A live PID alone cannot confirm the new slot. Each trial uses a synthetic boot tree.
    boot=root/'boot'
    (boot/'extlinux').mkdir(parents=True)
    (run/'slot').write_text('b\n')
    for slot in 'ab':
        (boot/slot).mkdir()
        for f in ('Image','device.dtb'):(boot/slot/f).write_bytes(b'123')
    initial='DEFAULT b\n'+''.join(f'LABEL {s}\n  LINUX /{s}/Image\n  FDT /{s}/device.dtb\n  APPEND root=PARTLABEL=banana-root-{s} ro\n' for s in 'ab')
    for reason in ['bad-storage','dead-process','too-brief']:
        (boot/'trial').write_text('b a 1\n')
        cfg=boot/'extlinux/extlinux.conf'
        cfg.write_text(initial)
        if reason!='bad-storage':(run/'data-failed').unlink(missing_ok=True)
        (run/'boot-ok').write_text('99999999' if reason=='dead-process' else str(os.getpid()))
        env=dict(os.environ,BOOTGUARD_ROOT=str(root),BOOTGUARD_WAIT='1',BOOTGUARD_REBOOT='/bin/true')
        subprocess.run(['sh',lib/'boot-guard','wait','b','a'],env=env,check=True)
        assert cfg.read_text().startswith('DEFAULT a\n') and not (boot/'trial').exists(),reason
    print('PASS trial refusal on unusable storage, dead launcher and brief startup')
