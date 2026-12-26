"""Build the signed TAR in the exact order consumed by unpack.c."""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
import tarfile, argparse, re
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

def digest(path):
    h = sha256()
    with path.open('rb') as stream:
        for buf in iter(lambda: stream.read(1024*1024), b''):
            h.update(buf)
    return h

def pack(src, keyfile, dest):
    key = load_pem_private_key(keyfile.read_bytes(), None)
    assert isinstance(key, Ed25519PrivateKey)
    version = (src/'VERSION').read_text().strip()
    if not re.fullmatch(r'0\.9\.0-folio\.[1-9][0-9]{0,6}', version):
        raise ValueError('Invalid Folio version')
    if (src/'board').read_text().strip() != 'rgds-plus' or (src/'boot-confirm').read_text().strip() != '1':
        raise ValueError('Require RG DS Plus and boot confirmation')
    name = f'banana-rgds-plus-{version}.update.tar'
    out = dest/name
    with tarfile.open(out, 'w', format=tarfile.USTAR_FORMAT) as t:
        def add(name, data):
            info=tarfile.TarInfo(name)
            info.size=len(data)
            t.addfile(info, BytesIO(data))
        manifest=''
        for file in ('board','VERSION','boot-confirm','rk3568-anbernic-rg-ds-plus.dtb','Image','rootfs.squashfs'):
            p=src/file
            manifest+=digest(p).hexdigest()+'  '+file+'\n'
            info=tarfile.TarInfo(file)
            info.size=p.stat().st_size
            with p.open('rb') as stream:
                t.addfile(info,stream)
        add('sha256sums', manifest.encode())
        t.fileobj.flush()
        add('folio.sig', key.sign(digest(out).digest()))
    (dest/'SHA256SUMS-rgds-plus.txt').write_text(f'{digest(out).hexdigest()}  {name}\n')
    return out

if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    for arg in ('src','keyfile','dest'):
        parser.add_argument(arg,type=Path)
    print(pack(**vars(parser.parse_args())))
