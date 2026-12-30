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
             'tools/folio/superdrastic-pad.sh', 'tools/folio/stress_plan.py',
             'tools/folio/setup-vm.sh', 'tools/folio/emulator-vm.sh', 'tools/folio/qemu-backend.sh',
             'tools/folio/developer/boot-run.sh', 'tools/folio/developer/boot-host.sh',
             'tools/folio/developer/README.md', 'tools/folio/developer/test-ci-build.py'}


def dependency_input(path):
    # Only the packages built by folio-ci-deps can be restored. Host tests
    # still run on this checkout and banana-ui is compiled after the restore.
    if path in TEST_ONLY or path == 'VERSION' or path.startswith(('docs/', 'ui/tests/')):
        return False
    if path.startswith(('ui/src/', 'ui/rnds/')):
        return path in SHARED
    parent, _, name = path.rpartition('/')
    if parent == 'tools/folio' and name.startswith('test-'):
        return not name.endswith(('.py', '.c', '.cpp', '.sh', '.mjs'))
    return True


def key(records, image):
    h = hashlib.sha256(('plus-deps-v1\0'+image+'\0').encode())
    for record in records.split(b'\0'):
        if not record:
            continue
        path = os.fsdecode(record.split(b'\t', 1)[1])
        if dependency_input(path):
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
    # Keep the exact depth-first manifest order and mode bits. Reuse a
    # buffer across the many small build files, including empty files.
    buf = memoryview(bytearray(256 * 1024))

    def visit(folder, prefix):
        with os.scandir(folder) as entries:
            children = sorted(entries, key=lambda e: e.name)
        for entry in children:
            name = prefix + os.fsencode(entry.name)
            if name == os.fsencode(MARK):
                continue
            mode = entry.stat(follow_symlinks=False).st_mode
            h.update(name + b'\0' + str(mode).encode() + b'\0')
            if stat.S_ISDIR(mode):
                visit(entry.path, name + b'/')
            elif stat.S_ISLNK(mode):
                h.update(os.fsencode(os.readlink(entry.path)) + b'\0')
            elif stat.S_ISREG(mode):
                digest = hashlib.sha256()
                with open(entry.path, 'rb', buffering=0) as src:
                    while size := src.readinto(buf):
                        digest.update(buf[:size])
                h.update(digest.digest())
            else:
                raise ValueError('unexpected special file')

    visit(root, b'')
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
