"""On-demand, persistent Buildroot worker for a trusted, clean Plus checkout."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

repo = Path(__file__).resolve().parents[3]


def git(*args):
    return subprocess.check_output(['git', *args], cwd=repo, text=True).strip()


def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle,'sha256').hexdigest()


def identity():
    if git('status','--porcelain','--untracked-files=all') or git('ls-files','-oi','--exclude-standard','--','ui'):
        raise SystemExit('Use a clean dedicated checkout without ignored UI files')
    return dict(commit=git('rev-parse','HEAD'), checkout=str(repo))


def plan(state, revision, changed):
    if not state:
        return ['rgds-plus']
    if state['checkout'] != revision['checkout']:
        raise SystemExit('Checkout moved. Select an empty build directory.')
    if set(changed) & {'ui/src/bcomp.c','ui/src/bcomp.h','ui/src/bovl.c','ui/src/bovl.h'}:
        raise SystemExit('Shared SuperDrastic inputs changed. Use a fresh build directory.')
    if any(not re.fullmatch(r'ui/(src|rnds)/.+\.(cpp|c|h|hpp|inc)', path) for path in changed):
        raise SystemExit('Inputs outside UI sources changed. Use a fresh build directory.')
    return ['banana-ui-dirclean-rgds-plus', 'rgds-plus'] if changed else []


def run(root, commit, execute):
    if repo == root or repo in root.parents or not re.fullmatch(r'[a-zA-Z0-9./_-]+', str(root)):
        raise SystemExit('Use a dedicated absolute build path outside the checkout')
    revision = identity()
    if revision['commit'] != commit:
        raise SystemExit('Specify the reviewed full commit at HEAD')
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        marker = root/'folio.json'
        pending = root/'incomplete'
        image = root/'out/rgds-plus/images/banana-rgds-plus.img.gz'
        if pending.exists() or (not marker.exists() and any(root.iterdir())):
            raise SystemExit('Unrecognized or interrupted build. Use a fresh directory.')
        state = json.loads(marker.read_text()) if marker.exists() else None
        if state and (not image.is_file() or not (root/'out/rgds-plus/.config').is_file() or
                      digest(image) != state['image']):
            raise SystemExit('Cached image missing or changed. Use a fresh directory.')
        changed = git('diff','--name-only','--no-renames',state['commit'],commit).splitlines() if state else []
        targets = plan(state, revision, changed)
        print('Build plan', targets or 'verified cache hit', flush=True)
        if not execute or not targets:
            return
        pending.write_text(commit)
        env = {k:v for k,v in os.environ.items() if k in ('PATH','HOME','USER','LANG','LC_ALL','TERM','TMPDIR')}
        for target in targets:
            subprocess.run(['make','BANANA_BUILD_ROOT='+str(root),target], cwd=repo, env=env, check=True)
        if identity() != revision:
            raise SystemExit('Checkout changed during build')
        subprocess.run(['gzip','-t',image],check=True)
        revision['image'] = digest(image)
        pending.write_text(json.dumps(revision)+'\n')
        pending.replace(marker)
        print('Development image', image, revision['image'])
    finally:
        os.close(lock)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('reviewed_commit')
    parser.add_argument('--execute',action='store_true')
    args = parser.parse_args()
    run(args.directory.resolve(), args.reviewed_commit, args.execute)
