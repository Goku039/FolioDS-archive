"""One temporary UI trial over a trusted, key-authenticated SSH connection."""
import argparse
import hashlib
from pathlib import Path
import re
import shlex
import subprocess

repo = Path(__file__).resolve().parents[3]
receiver = '/usr/libexec/banana/folio-dev'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('host', help='Known SSH config alias, hostname or IPv4 address')
    parser.add_argument('action', choices=['status','enable','off','push'])
    parser.add_argument('binary', nargs='?', type=Path)
    parser.add_argument('--rsync', action='store_true', help='Requires rsync at both ends')
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', args.host):
        parser.error('Use a plain SSH host name or alias')
    if (args.action == 'push') != bool(args.binary) or (args.rsync and not args.binary):
        parser.error('Only push requires a binary and supports --rsync')
    transport = ['ssh','-T','-oBatchMode=yes','-oStrictHostKeyChecking=yes',
                 '-oForwardAgent=no','-oClearAllForwardings=yes','-oConnectTimeout=8']
    host = 'root@' + args.host
    ssh = [*transport, host, receiver]
    if args.action != 'push':
        subprocess.run([*ssh, args.action], check=True, timeout=90)
        return
    version = (repo/'VERSION').read_text().strip()
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+-folio\.[0-9]+', version):
        parser.error('Unsupported Folio version')
    if not args.binary.is_file() or args.binary.stat().st_size > 32 * 1024**2:
        parser.error('Expected a regular launcher file up to 32 MiB')
    data = args.binary.read_bytes()
    if (data[:6] != b'\x7fELF\x02\x01' or data[18:20] != b'\xb7\0' or
            b'Folio developer v1:' not in data):
        parser.error('Requires an ARM64 Folio developer launcher')
    digest = hashlib.sha256(data).hexdigest()
    if args.rsync:
        # The receiver verifies the exact bytes again before activating.
        subprocess.run(['rsync','-e',shlex.join(transport),'--checksum','--chmod=F600',
                        '--', str(args.binary.resolve()), host+':/run/banana/dev/incoming'],
                       check=True, timeout=100)
    subprocess.run([*ssh, 'apply' if args.rsync else 'put', version, digest],
                   input=b'' if args.rsync else data, timeout=175, check=True)


if __name__ == '__main__':
    main()
