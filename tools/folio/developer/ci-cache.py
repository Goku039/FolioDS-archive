"""A disposable Plus dependency tree. Reject partial or changed cache restores."""
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys

OUT = Path('output/rgds-plus')
MARK = '.folio-deps'
# Rebuild the whole launcher every time. Some sources also feed SuperDrastic.
SHARED = {f'ui/src/{name}.{ext}' for name in ('bcomp', 'bovl') for ext in ('c', 'h')}


# These host tests run outside Buildroot. Keep the build scripts, external
# tree, workflow, image tools and all shared emulator inputs in the key.
TEST_ONLY = {'tools/qemu-boot.sh', 'tools/qemu-lib.sh', 'tools/folio/pad-worker.sh',
             'tools/folio/superdrastic-pad.sh', 'tools/folio/test-ds-pad.c',
             'tools/folio/setup-vm.sh', 'tools/folio/emulator-vm.sh', 'tools/folio/qemu-backend.sh',
             'tools/folio/developer/boot-run.sh', 'tools/folio/developer/boot-host.sh',
             'tools/folio/developer/README.md', 'tools/folio/developer/test-ci-build.py',
             'tools/folio/test-ci.py'}


def key(records, image):
    h = hashlib.sha256(('plus-deps-v1\0'+image+'\0').encode())
    for record in records.split(b'\0'):
        if not record:
            continue
        path = os.fsdecode(record.split(b'\t', 1)[1])
        if path in TEST_ONLY or path == 'VERSION' or (path.startswith(('ui/src/', 'ui/rnds/')) and path not in SHARED):
            continue
        h.update(record+b'\0')
    return h.hexdigest()


def tree(root, inputs):
    if root.is_symlink() or not root.is_dir():
        raise ValueError('missing output or unexpected link')
    for name in ('.config','Makefile','images/Image'):
        if not (root/name).is_file():
            raise ValueError('incomplete dependency tree')
    for name in ('target/usr/bin/banana-ui','images/rootfs.squashfs','images/banana-rgds-plus.img.gz'):
        if os.path.lexists(root/name):
            raise ValueError('finalized tree')
    h = hashlib.sha256(inputs.encode())
    def visit(folder):
        for path in sorted(folder.iterdir()):
            if path == root/MARK:
                continue
            mode = path.lstat().st_mode
            h.update(os.fsencode(path.relative_to(root))+b'\0'+str(mode).encode()+b'\0')
            if stat.S_ISDIR(mode):
                visit(path)
            elif stat.S_ISLNK(mode):
                h.update(os.fsencode(os.readlink(path))+b'\0')
            elif stat.S_ISREG(mode):
                with path.open('rb') as src:
                    h.update(hashlib.file_digest(src,'sha256').digest())
            else:
                raise ValueError('unexpected special file')
    visit(root)
    return h.hexdigest()


def valid(root, inputs):
    marker = root/MARK
    try:
        return (not root.is_symlink() and not marker.is_symlink() and marker.is_file()
                and marker.read_bytes() == tree(root,inputs).encode())
    except (OSError, ValueError) as error:
        print('Dependency cache rejected:', error, file=sys.stderr)
        return False


if __name__ == '__main__':
    mode, inputs = sys.argv[1:]
    if mode == 'key':
        records = subprocess.check_output(['git','ls-tree','-rz','HEAD'])
        print(key(records, inputs))
    elif mode == 'seal':
        value = tree(OUT, inputs)
        with (OUT/MARK).open('x') as out:
            out.write(value)
    elif mode == 'verify':
        sys.exit(0 if valid(OUT,inputs) else 1)
    else:
        sys.exit('Unknown cache operation')
