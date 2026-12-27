"""Cross-emulator checks on disposable cards. Optional argument is a staged libexec/banana."""
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

helpers = (Path(sys.argv[1]) if len(sys.argv) > 1 else
           Path(__file__).resolve().parents[2] / 'system/rootfs/usr/libexec/banana').resolve()
original = bytes(range(256)) * 32
changed = original[::-1]
game = "QA trainer's test (1)"


def footer(data, length):
    return data + bytes(length - 36) + struct.pack('<I', len(data)) + bytes(16) + b'|-DESMUME SAVE-|'


def check(ext, label, data, expected, *, payload=None, bare=False):
    with TemporaryDirectory() as tmp:
        root, run = Path(tmp) / 'tf1', Path(tmp) / 'run'
        run.mkdir()
        rom = Path(tmp) / 'tf2/roms/nds' / (game + '.nds')
        rom.parent.mkdir(parents=True)
        rom.write_bytes(b'test only')
        files = {'dsv': root / 'drastic/backup' / (game + '.dsv'),
                 'sav': root / 'saves/nds' / (game + '.sav')}
        states = {'dsv': root / 'drastic/savestates' / (game + '.resume.dss'),
                  'sav': root / 'states/nds' / (game + '.resume.mst')}
        for path in [*files.values(), *states.values()]:
            path.parent.mkdir(parents=True)
        env = dict(os.environ, BANANA_ROOT=str(root), BANANA_RUN=str(run), FOLIO_TEST_CARD='1')

        def call(code, *args):
            result = subprocess.run(['sh', helpers / 'nds-saves', rom, *args], env=env,
                                    capture_output=True, timeout=60)
            assert result.returncode == code, (ext, label, args, result)

        peer = 'sav' if ext == 'dsv' else 'dsv'
        files[peer].write_bytes(original)
        call(0, '--prefer', ext)
        assert all(f.read_bytes() == original for f in files.values())
        call(0, '--played')
        files[ext].write_bytes(data)
        records = root / 'banana/nds-saves'
        if label == 'both':
            files[peer].write_bytes(b'peer' * 2048)
        elif label == 'no record':
            (records / (game + '.md5')).unlink()
        elif label == 'bad record':
            (records / (game + '.md5')).write_bytes(b'partial')
        for k, path in states.items():
            path.write_bytes(k.encode() + b' resume')

        def live():
            return {p: p.read_bytes() for p in [*files.values(), *states.values(), *records.iterdir()]
                    if p.is_file()}

        before = live()
        call(expected, *([] if bare else ['--prefer', ext]))
        if expected:
            assert live() == before, (ext, label, 'refused sync changed live data')
        else:
            assert files[peer].read_bytes() == (data if payload is None else payload)
            assert files[ext].read_bytes() == data
            assert not states[ext].exists() and not states[peer].exists()
        assert any(p.read_bytes() == original for p in (root / 'banana/folio-backups').rglob('*')
                   if p.is_file())
        assert list((Path(tmp) / 'tf2').rglob('*.*')) == [rom] and rom.read_bytes() == b'test only'
        print('PASS', ext, label, flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    for ext in ('dsv', 'sav'):
        check(ext, 'zero', bytes(8192), 3)
        check(ext, 'erased', b'\xff' * 8192, 3)
        check(ext, 'half', changed[:4096], 3)
        check(ext, 'malformed', changed[:700], 5 if ext == 'dsv' else 6)
        check(ext, 'both', changed, 3)
        check(ext, 'no record', changed, 3)
        check(ext, 'bad record', changed, 3)
        check(ext, 'background', bytes(8192), 3, bare=True)
        check(ext, 'normal', changed, 0)
        check(ext, 'growth', changed * 2, 0)
        check(ext, 'mixed', b'\x00\xff' * 4096, 0)
    for length in (40, 122):
        check('dsv', 'blank footer ' + str(length), footer(bytes(8192), length), 3)
        check('dsv', 'valid footer ' + str(length), footer(changed, length), 0, payload=changed)
