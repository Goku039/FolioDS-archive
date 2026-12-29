"""Incremental developer builds for a trusted checkout, isolated from firmware outputs."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

repo = Path(__file__).resolve().parents[2]
ui = repo / 'ui'
targets = ('banana-ui', 'banana-scrape')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def configuration(mode):
    args = ['ALSA=' + ('0' if mode == 'host' else '1')]
    if mode == 'arm64' and os.environ.get('FOLIO_DEVELOPER') == '1':
        args.append('CXXFLAGS=' + os.getenv('CXXFLAGS', '-O2') + ' -DFOLIO_DEVELOPER')
    if mode == 'arm64' and not os.getenv('FOLIO_SDK_ID'):
        raise SystemExit('Specify FOLIO_SDK_ID and the target compiler environment for ARM64.')
    for env, var in [('UI_INC', 'UI_COMMON_FLAGS'), ('UI_LIB', 'UI_LIBS')]:
        if env in os.environ:
            args.append(var + '=' + os.environ[env])
    if not any(a.startswith('CXXFLAGS=') for a in args) and 'CXXFLAGS' not in os.environ:
        args.append('CXXFLAGS=-O1' if mode == 'host' else 'CXXFLAGS=-O2')
    signature = [mode, *args, digest(ui/'Makefile'), digest(Path(__file__))]
    for key, default in [('CXX', 'g++'), ('CC', 'cc')]:
        exe = os.environ.get(key, default)
        path = Path(shutil.which(exe) or exe).resolve()
        signature.extend((str(path), digest(path), subprocess.check_output([exe, '-dumpmachine'], text=True),
                          subprocess.check_output([exe, '--version'], text=True)))
    for key in ('CFLAGS', 'CXXFLAGS', 'LDFLAGS', 'LDLIBS', 'FOLIO_SDK_ID', 'PKG_CONFIG',
                'PKG_CONFIG_PATH', 'PKG_CONFIG_LIBDIR', 'CPATH', 'CPLUS_INCLUDE_PATH', 'LIBRARY_PATH'):
        signature.append(os.environ.get(key, ''))
    if mode == 'host' and 'UI_INC' not in os.environ:
        signature.append(subprocess.check_output(
            [os.getenv('PKG_CONFIG', 'pkg-config'), '--modversion', 'freetype2', 'libdrm', 'zlib'], text=True))
    return args, hashlib.sha256(json.dumps(signature).encode()).hexdigest()


def sources():
    return {str(p.relative_to(ui)): digest(p) for d in ('src', 'rnds', 'third_party')
            for p in (ui/d).rglob('*') if p.is_file()}


def build(mode, cache, jobs):
    args, key = configuration(mode)
    folder = cache / mode
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if folder.is_symlink() or (folder/'ui').is_symlink():
        raise SystemExit('Refusing a symlink as a build directory.')
    # Never use previously compiled objects from the checkout, or mix host and ARM.
    with (folder/'build.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = folder/'ready.json'
        marker = folder/'.folio-dev'
        if (folder/'ui').exists() and not marker.is_file():
            raise SystemExit('Refusing an unrelated directory. Choose a new FOLIO_DEV_CACHE.')
        marker.touch()
        old = json.loads(state.read_text()) if state.exists() else {}
        inputs = sources()
        tree = folder/'ui'
        clean = old.get('key') != key or old.get('inputs', {}).keys() != inputs.keys()
        if not clean:
            clean = any(not (tree/n).is_file() or digest(tree/n) != old['outputs'].get(n)
                        for n in targets) or not (tree/'Makefile').is_file() or digest(tree/'Makefile') != digest(ui/'Makefile')
        state.unlink(missing_ok=True)  # interrupted builds require a clean retry
        if clean:
            if tree.exists():
                shutil.rmtree(tree)
            tree.mkdir()
            shutil.copyfile(ui/'Makefile', tree/'Makefile')
        changed = []
        for name, value in inputs.items():
            dst = tree/name
            if not clean and dst.is_file() and digest(dst) == value:
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ui/name, dst)
            changed.append(name)
        # Feed changed prerequisites directly to make even on coarse timestamp filesystems.
        if not clean:
            for name in changed:
                args.extend(('-W', name))
        started = time.monotonic()
        subprocess.run(['make', '-s', '-j', str(jobs), *args, *targets], cwd=tree, check=True)
        if sources() != inputs or configuration(mode)[1] != key:
            raise SystemExit('Inputs changed during build. Run again.')
        for name in targets:
            with (tree/name).open('rb') as f:
                header = f.read(20)
            if header[:4] != b'\x7fELF' or (mode == 'arm64' and header[4:6]+header[18:20] != b'\x02\x01\xb7\x00'):
                raise SystemExit('Wrong binary architecture for ' + name)
        data = dict(mode=mode, key=key, inputs=inputs, outputs={n: digest(tree/n) for n in targets})
        with tempfile.NamedTemporaryFile(dir=folder, mode='w', delete=False) as f:
            json.dump(data, f, sort_keys=True)
        os.replace(f.name, state)
        print(f'{mode}: {len(changed)} changed inputs, make took {time.monotonic()-started:.2f}s, {tree}', flush=True)
        return tree


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', nargs='?', default='host', choices=['host', 'arm64'])
    parser.add_argument('-j', type=int, default=min(os.cpu_count() or 1, 4))
    parser.add_argument('--smoke', action='store_true')
    options = parser.parse_args()
    if options.j < 1 or (options.mode != 'host' and options.smoke):
        parser.error('Use a positive job count and run smoke tests on the host.')
    default = Path.home()/'.cache/folio-ds'/hashlib.sha256(os.fsencode(repo)).hexdigest()[:16]
    root = Path(os.environ.get('FOLIO_DEV_CACHE', default)).expanduser().resolve()
    result = build(options.mode, root, options.j)
    if options.smoke:
        subprocess.run(['python3', str(repo/'tools/folio/test-stress.py'), str(result/'banana-ui'), 'smoke'],
                       check=True, cwd=repo, env=dict(os.environ, PYTHONOPTIMIZE='0'))
