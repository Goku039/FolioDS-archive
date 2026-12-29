"""Render two-panel routes in isolation and reject even one changed pixel."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageChops

repo = Path(os.environ.get('FOLIO_SOURCE', Path(__file__).resolve().parents[3])).resolve()
ui = repo/'ui'
sizes = (640, 1024)
sides = ('top', 'bot')


def route():
    commands = ['wait 550', 'shot home', 'press start', 'shot settings', 'press r',
                'shot system', 'press b', 'home 0', 'touch 1 600 450', 'shot second',
                'press a', 'shot time', 'press b', 'home 0', 'lib nds 0', 'wait 750', 'shot shelf']
    for key, count in [('x', 26), ('right', 13), ('b', 21)]:
        commands.extend(['press '+key, 'wait 1', 'shot '+key+'00'])
        for i in range(1, count+1):
            commands.extend(['wait 17', f'shot {key}{i:02}'])
    commands.extend(['press right']*19 + ['wait 180', 'shot scroll', 'press b'])
    for i in range(4):
        commands.extend([f'snap return{i}', 'wait 17'])
    return commands


def expected():
    return {f'{w}-{item.split()[1]}-{side}.png' for w in sizes for side in sides
            for item in route() if item.startswith(('shot ', 'snap '))}


def capture(binary, theme, out):
    out.mkdir()
    for w in sizes:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for sub in ('roms/nds/media/cart', 'data', 'run'):
                (root/sub).mkdir(parents=True)
            for i in range(24):
                base = f'Card{i:02}'
                (root/f'roms/nds/{base}.nds').write_bytes(bytes(12)+f'T{i:03}'.encode()+bytes(496))
                Image.new('RGB', (160, 172), (24+i*7,34,221)).save(root/f'roms/nds/media/cart/{base}.png')
            env = dict(os.environ, TZ='UTC', BANANA_BOARD='rgds-plus', BANANA_FAKE_NOW='1767225600',
                       BANANA_RUN=str(root/'run'), BANANA_ROOT=tmp, BANANA_DS_ROOT=tmp, BANANA_WIFI='/bin/false')
            p = subprocess.run([binary.resolve(), '--headless', out/f'{w}-', '--size', f'{w}x{w*3//4}',
                                '--assets', ui/'assets/rnds', '--banana', ui/'assets/banana',
                                '--systems', repo/'system/rootfs/etc/banana/systems.conf', '--roms', root/'roms',
                                '--data', root/'data', '--theme', theme.resolve(), '--script', ';'.join(route())],
                               env=env, capture_output=True, text=True, timeout=120)
            log = p.stdout+p.stderr
            (out/f'{w}.log').write_text(log)
            if p.returncode or 'board cue boardLift' not in log or 'board cue boardSeat' not in log:
                raise RuntimeError(f'Check {out}/{w}.log for missing motion or a failed launch')
            def pair(name):
                return tuple((out/f'{w}-{name}-{side}.png').read_bytes() for side in sides)
            if (pair('home') == pair('second') or pair('time') == pair('second') or
                    pair('x00')[0] == pair('shelf')[0] or pair('shelf')[0] == pair('scroll')[0]):
                raise RuntimeError(f'Missing navigation, artwork or immediate X response at {w}')
            if any(pair(f'return{i}') != pair('home') for i in range(4)):
                raise RuntimeError(f'Incorrect Home return at {w}')
    if {p.name for p in out.glob('*.png')} != expected():
        raise RuntimeError('Incomplete screenshot set')
    print('Captured', len(expected()), 'panel frames in', out)


def compare(before, after, report):
    report.mkdir()
    names = expected()
    files = [{p.name for p in d.glob('*.png')} for d in (before, after)]
    errors = {}
    for name in sorted(names.union(*files)):
        if name not in names or not all(name in group for group in files):
            errors[name] = 'Unexpected or missing frame'
            continue
        w = int(name.split('-')[0])
        with Image.open(before/name) as a, Image.open(after/name) as b:
            if a.size != (w, w*3//4) or a.size != b.size:
                errors[name] = 'Wrong resolution'
                continue
            # Always decode. A damaged image must fail even if the files match.
            diff = ImageChops.difference(a.convert('RGB'), b.convert('RGB'))
            box = diff.getbbox()
            if box:
                r,g,blue = diff.split()
                mask = ImageChops.lighter(r, ImageChops.lighter(g,blue))
                errors[name] = dict(bounds=box, pixels=w*w*3//4-mask.histogram()[0])
                if len(errors) <= 12:
                    mask = mask.point(lambda x: 255 if x else 0)
                    Image.composite(Image.new('RGB',a.size,'#ff0055'), b.convert('RGB'), mask).save(report/name)
    (report/'results.json').write_text(json.dumps(dict(expected=len(names), differences=errors), indent=2)+'\n')
    print(len(errors), 'differences across', len(names), 'panel frames')
    return bool(errors)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='cmd', required=True)
    for name, params in [('capture','binary theme out'), ('compare','before after report')]:
        command = sub.add_parser(name)
        for param in params.split():
            command.add_argument(param, type=Path)
    args = vars(parser.parse_args())
    func = args.pop('cmd')
    raise SystemExit((capture if func == 'capture' else compare)(**args))
