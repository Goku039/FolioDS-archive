"""Check Classic English button labels on disposable media at both display sizes."""
import argparse
import os
from pathlib import Path
import subprocess as sp
import tempfile

from PIL import Image


def routes():
    yield 'home nds;press start;wait 700;shot settings;press r;wait 700;shot tab'
    for i in range(8):
        yield ('home nds;press start;wait 700;'+('press r;wait 700;' if i>=4 else '')
               +'press right;wait 250;'*(i%4)+f'press a;wait 700;shot group{i}')
    yield ('home nds;press start;row Recovery folio_diagnose;frame;shot diag;press right;shot recovery;'
           'row Nintendo DS nds_emulator;frame;shot nds;row System language;frame;shot lang')
    yield ('row Network network;press a;wait 350;shot wifi;press b;press b;press b;row Recovery folio_check;shot device;'
           'press r;shot power;press l;row System folio_files;shot system')
    yield ('setupat name;shot keyboard;'
           'setupat color;shot color;setupat date;shot date;setupat time;shot time;setupat birthday;shot birthday')
    yield ('lib nds 0;wait 800;shot library;press x;wait 1;wait 500;shot open;press right;wait 1;wait 350;shot chip;'
           'press down;wait 1;wait 300;shot u1;press a;wait 250;shot options')
    yield 'wait 650;frame;touch 1 180 230;frame;shot chat'
    second='wait 650;frame;touch 1 600 450;frame;'
    third=second+'touch 1 590 230;frame;'
    yield second+'press a;shot play;press b;frame;touch 1 180 230;frame;shot tracker'
    yield second+'touch 1 420 230;frame;shot calendar'
    yield second+'touch 1 300 350;frame;shot puzzle;touch 1 530 30;frame;shot tutorial'
    yield second+'press a;frame;press x;frame;shot switcher'
    yield third+'press a;wait 500;shot review;press b;frame;press down;press a;frame;shot music;press b;frame;press right;press a;frame;shot studio'
    yield third+'press down;press down;press a;frame;shot hall'


def run(binary,theme,root,width):
    repo = Path(__file__).resolve().parents[2]
    for path in ('roms/nds','data','run'):
        (root/path).mkdir(parents=True,exist_ok=True)
    (root/'roms/nds/Alpine.nds').write_bytes(bytes(512))
    for script in routes():
        sp.run([binary,'--headless',str(root/f'{width}-'),'--size',f'{width}x{width*3//4}',
                '--assets',repo/'ui/assets/rnds','--banana',repo/'ui/assets/banana',
                '--systems',repo/'system/rootfs/etc/banana/systems.conf',
                '--roms',root/'roms','--data',root/'data','--theme',theme,'--script',script],
               env=dict(os.environ,BANANA_BOARD='rgds-plus',BANANA_RUN=str(root/'run'),
                        BANANA_ROOT=str(root),BANANA_DS_ROOT=str(root),BANANA_WIFI='/bin/false',FOLIO_TF2=str(root)),
               check=True, timeout=60, stdout=sp.DEVNULL)


# Each entry describes the y centre and horizontal ink windows for a
# button and its label in 640x480 layout units. Exclude panel borders.
back = [(124, 156, 161, 235), (409, 442, 446, 510)]
home = [(134, 168, 171, 225), back[1]]
confirm = [back[0], (402, 435, 439, 519)]
checks = {
    'settings': [(30, [(546,579,486,542)]), (450, home)],
    'wifi': [(29.5, [(480,514,518,600)]), (450.5, [(62,96,99,175)])],
    'tab': [(30, [(63,98,100,131)]), (450, home)],
    'keyboard': [(452.5, [(133,166,170,226), (415,448,452,504)])],
    'chat': [(452.5, [(141,175,178,220), (421,455,458,500)])],
    'group3': [(452.5, [(127,160,164,232), confirm[1]])],
    'options': [(448.5, [(66,99,103,152), (480,514,517,580)])],
    'library': [(450, [(40,72,78,121), (200,233,239,280), (348,381,387,452), (521,555,560,600)])],
    'music': [(450, [(49,81,88,134), (224,256,263,306), (417,449,455,573)])],
    'studio': [(450, [(36,68,74,118), (184,216,222,264), (332,364,371,440), (511,543,549,600)])],
    'hall': [(450, [(122,154,161,207), (427,459,466,525)])],
}
for i in (0,1,2,4,5,6,7):
    checks[f'group{i}'] = [(450, back)]
for name in ('color','date','time','birthday'):
    checks[name] = [(452.5, confirm)]
for name in ('diag','recovery','nds','lang','system','device','power'):
    checks[name] = [(452.5, back)]

def check(root, width):
    scale = width / 640
    results = []
    def center(y, left, right, white=False):
        rect = tuple(round(v*scale) for v in (left, y-17, right, y+17))
        patch = im.crop(rect)
        bounds = patch.point(lambda v: 255 if (v>220 if white else v<85) else 0).getbbox()
        if not bounds or bounds[3]-bounds[1] < 7*scale:
            raise AssertionError(f'{name} missing ink in {rect} at {width}')
        return rect[1]+(bounds[1]+bounds[3])/2

    for name, rows in checks.items():
        im = Image.open(root/f'{width}-{name}-bot.png').convert('L')
        for y, pairs in rows:
            for a,b,c,d in pairs:
                key = center(y,a,b)
                label = center(y,c,d)
                results.append((name, a, label-key, key-y*scale))
    # The cartridge legend has light captions beside dark keys on the upper panel.
    for name in ('open','chip','u1'):
        im = Image.open(root/f'{width}-{name}-top.png').convert('L')
        for x in (418,540):
            key = center(461,x-16,x+16)
            label = center(461,x+18,x+90,True)
            results.append((name,x,label-key,key-461*scale))
    # Plain text buttons have no disk. Check against their own panel centre.
    for name in ('play','tracker','calendar','review'):
        im = Image.open(root/f'{width}-{name}-bot.png').convert('L')
        cy = 444 if name == 'review' else 450
        for a,b in ([(26,145),(180,415),(452,615)] if name=='review' else [(23,135),(182,297),(344,454),(511,615)]):
            results.append((name,a,center(cy,a,b)-cy*scale,0))
    for name, y, windows in (
            ('puzzle', 30, [(452,615)]), ('puzzle', 444, [(22,150),(182,360),(392,618)]),
            ('tutorial', 444, [(158,482)]), ('switcher', 444, [(22,150)]),
            ('switcher', 27, [(290,426)]), ('play', 27, [(253,444)]),
            ('review', 110, [(40,145),(496,598)]), ('review', 240, [(25,74),(566,615)])):
        im = Image.open(root/f'{width}-{name}-bot.png').convert('L')
        for a,b in windows:
            results.append((name,a,center(y,a,b)-y*scale,0))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('theme', type=Path, help='Regenerated Classic folio-blue.json')
    args = parser.parse_args()
    failures = []
    for width in (640, 1024):
        with tempfile.TemporaryDirectory(prefix='folio-alignment-') as tmp:
            root = Path(tmp)
            run(args.binary.resolve(), args.theme.resolve(), root, width)
            results = check(root, width)
        for name, x, delta, offset in results:
            # Device pixels, even at 1.6x. Independently rounded edges can differ by one.
            if abs(delta) > 1 or abs(offset) > 1:
                failures.append(f'{width} {name} x={x} label error {delta:g}px, key error {offset:g}px')
        print(f'{width}x{width*3//4} checked {len(results)} labels across {len(set(r[0] for r in results))} views')
    if failures:
        raise SystemExit('\n'.join(failures))


if __name__ == '__main__':
    main()
