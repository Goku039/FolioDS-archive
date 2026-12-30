"""Seed or inspect a disposable qcow2 child without a host mount or network."""
import os
from pathlib import Path
import select
import shlex
import subprocess
import sys
import time

seed = r'''
test -s banana/setup-done
test -f banana/README.txt
grep -qx 'folio_color = 2' banana/settings.conf
mkdir -p roms/nds banana/ssh
cp /run/fixtures/key.pub banana/ssh/authorized_keys
sed -i '/^ssh *=/d' banana/settings.conf
echo 'ssh = on' >> banana/settings.conf
'''
drastic = r'''
head -c 65536 /dev/zero >"roms/nds/Boot Test.nds"
'''
banana = r'''
cp /run/fixtures/test.nds "roms/nds/BananaDS Test.nds"
sed -i '/^nds_emulator/d; /^quick_resume/d' banana/settings.conf
printf 'nds_emulator = bananads\nquick_resume = on\n' >> banana/settings.conf
echo BANANADS_KMS_STATS=30 > banana/bananads.env
'''
check = r'''
grep -q '\[kms\] .* top, .* bottom' banana/logs/bananads/bananads.log
grep -q '\[kms\] .* frames shown in' banana/logs/bananads/bananads.log
test -s "states/nds/BananaDS Test.resume.mst"
sha256sum "states/nds/BananaDS Test.resume.mst"
'''


# SDHCI enumeration order varies under load. Only the disposable system
# image has a partition table. The second drive is a bare FAT filesystem.
devices = r"""
for attempt in $(seq 1 20); do
    set -- /dev/mmcblk*p4
    [ "$#" = 1 ] || exit 1
    if [ -b "$1" ] && [ -b /dev/mmcblk0 ] && [ -b /dev/mmcblk1 ]; then
        break
    fi
    sleep 1
done
[ -b "$1" ] || { echo 'Missing data partition'; exit 1; }
case "$1" in
    /dev/mmcblk0p4) fixtures=/dev/mmcblk1 ;;
    /dev/mmcblk1p4) fixtures=/dev/mmcblk0 ;;
    *) exit 1 ;;
esac
mount -t exfat "$1" /data
mount -t vfat -o ro "$fixtures" /run/fixtures
"""


def exchange(proc, text, marker):
    if text:
        proc.stdin.write((text+'\n').encode())
        proc.stdin.flush()
    data = b''
    deadline = time.monotonic()+120
    while time.monotonic() < deadline:
        if not select.select([proc.stdout], [], [], 1)[0]:
            continue
        buf = os.read(proc.stdout.fileno(), 4096)
        if not buf:
            break
        data = (data+buf)[-4096:]
        if b'FOLIO_FIXTURE_FAILED' in data:
            raise RuntimeError('Guest assertion failed: '+repr(data[-1200:]))
        if marker in data:
            print(data.decode(errors='replace')[-240:], flush=True)
            return
    raise RuntimeError('Guest did not confirm '+str(marker)+': '+repr(data[-400:]))


def main(mode, root):
    action = {'drastic':seed+drastic, 'bananads':seed+banana, 'check':check}[mode]
    if root != 'root=PARTLABEL=banana-root-a':
        raise SystemExit('Development fixtures expect a clean slot A image')
    if not Path('session.qcow2').is_file():
        raise SystemExit('Missing disposable child')
    proc = subprocess.Popen(['qemu-system-aarch64','-M','virt','-cpu','cortex-a55','-smp','2',
        '-m','512','-kernel','Image','-append',root+' rootfstype=squashfs ro rootwait quiet console=ttyAMA0 init=/bin/sh',
        '-device','sdhci-pci','-drive','if=none,id=sd,file=session.qcow2,format=qcow2',
        '-device','sd-card,drive=sd','-device','sdhci-pci','-drive','if=none,id=fd,file=fixtures,format=raw',
        '-device','sd-card,drive=fd','-nic','none','-no-reboot','-serial','stdio','-display','none'],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        exchange(proc,'',b'# ')
        exchange(proc,'stty -echo',b'# ')
        commands = '''set -ex
export PATH=/bin:/sbin:/usr/bin:/usr/sbin
mount -t proc proc /proc
mount -t sysfs sys /sys
mount -t tmpfs tmpfs /run
mkdir /run/fixtures
'''+devices+'''
cd /data
'''+action+'''
cd /
sync
umount /data
umount /run/fixtures
set +x
echo FOLIO_FIXTURE_OK'''
        # Interactive ash can continue after a failing command. Run a separate
        # non-interactive shell so no marker is emitted if any assertion fails.
        exchange(proc,'sh -c '+shlex.quote(commands)+' || echo FOLIO_FIXTURE_FAILED',b'FOLIO_FIXTURE_OK')
        proc.stdin.write(b'poweroff -f\n')
        proc.stdin.flush()
        if proc.wait(timeout=30):
            raise RuntimeError('Fixture VM failed')
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()


if __name__ == '__main__':
    main(*sys.argv[1:])
