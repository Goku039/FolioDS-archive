"""Stage the same verified proxy dependency as Buildroot for private images and tests."""
from hashlib import sha256
from pathlib import Path
import os
import subprocess
import sys
import tarfile
import tempfile

repo = Path(__file__).resolve().parents[2]
package = repo/'buildroot/package/raofflineproxy'


def stage(archive):
    hashes = {row[2]: row[1] for row in (line.split() for line in
              (package/'raofflineproxy.hash').read_text().splitlines()) if row and row[0]=='sha256'}
    if sha256(archive.read_bytes()).hexdigest() != hashes['raofflineproxy-3.3.0-alpha1.tar.gz']:
        raise ValueError('Unexpected RAOfflineProxy source archive')
    with tempfile.TemporaryDirectory() as tmp, tarfile.open(archive, 'r:gz') as tar:
        root = Path(tmp)
        for member in tar:
            name = Path(*Path(member.name).parts[1:])
            if not member.isfile() or '..' in name.parts or name.is_absolute():
                continue
            if name == Path('LICENSE') or (name.is_relative_to('linux/raofflineproxy') and name.suffix == '.py'):
                (root/name).parent.mkdir(parents=True,exist_ok=True)
                (root/name).write_bytes(tar.extractfile(member).read())
        license_text = (root/'LICENSE').read_bytes()
        if sha256(license_text).hexdigest() != hashes['LICENSE']:
            raise ValueError('Unexpected proxy license')
        for patch in sorted(package.glob('*.patch')):
            subprocess.run(['patch','--batch','--fuzz=0','-p1','-i',patch],cwd=root,check=True)
        files = {'LICENSE':license_text,'hall.py':(package/'hall.py').read_bytes()}
        for path in (root/'linux').rglob('*.py'):
            files[path.relative_to(root/'linux').as_posix()] = path.read_bytes()
        return files


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        for name, body in stage(Path(sys.argv[1])).items():
            dest = Path(tmp)/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(body)
        subprocess.run([sys.executable,'-B',repo/'tools/folio/test-hall-cache.py',*sys.argv[2:]],
                       env=dict(os.environ,PYTHONPATH=tmp),check=True)
