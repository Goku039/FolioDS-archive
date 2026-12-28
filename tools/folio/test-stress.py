"""Seeded RG DS Plus renderer stress. Only disposable cartridge and card data."""
import json
import os
from pathlib import Path
import random
import re
from statistics import median
import subprocess
import sys
import tempfile
import time

repo = Path(__file__).resolve().parents[2]
ui = repo / 'ui'
binary = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ui/'banana-ui'
seed = int(os.environ.get('FOLIO_STRESS_SEED', '12013'))
count = 32
colours = [f'{24+7*i:02x}22dd' for i in range(count)]


def swatch(path, colour):
    subprocess.run(['convert', '-size', '160x172', 'xc:#'+colour, 'PNG24:'+str(path)], check=True)


def run(root, width, script):
    # A missing frame must fail even when the previous run used the same name.
    for old in root.glob('v-*.png'):
        old.unlink()
    cmd = [binary, '--headless', root/'v-', '--size', f'{width}x{width*3//4}',
           '--assets', ui/'assets/rnds', '--banana', ui/'assets/banana',
           '--systems', repo/'system/rootfs/etc/banana/systems.conf', '--roms', root/'roms',
           '--data', root/'data', '--theme', root/'test.json', '--script', ';'.join(script)]
    env = dict(os.environ, BANANA_BOARD='rgds-plus', BANANA_RUN=str(root),
               BANANA_ROOT=str(root), BANANA_DS_ROOT=str(root), BANANA_WIFI='/bin/false',
               BANANA_FAKE_NOW='1767225600')
    rss = []
    with (root/'run.log').open('w+') as log:
        with subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT) as proc:
            deadline = time.monotonic()+180
            try:
                while proc.poll() is None:
                    if time.monotonic() > deadline:
                        raise TimeoutError(f'Launcher hung at {width}, seed {seed}')
                    try:
                        status = Path(f'/proc/{proc.pid}/status').read_text()
                    except (FileNotFoundError, ProcessLookupError):
                        break
                    match = re.search(r'VmRSS:\s+(\d+)', status)
                    if match:
                        rss.append(int(match[1])/1024)
                    time.sleep(.02)
            finally:
                if proc.poll() is None:
                    proc.kill()
        log.seek(0)
        text = log.read()
        assert proc.returncode == 0, (proc.returncode, text[-900:])
        return text, rss


def exercise(root, width):
    rng = random.Random(seed)
    script = ['home 0', 'shot reference', 'lib nds 0', 'wait 750', 'shot warm']
    expected, frames = [], {}
    pos = 0
    for batch in range(64):
        for _ in range(32):
            step = rng.choice([-1, 1])
            script.append('press right' if step>0 else 'press left')
            pos = (pos+step) % count
            expected.append(pos)
            if rng.randrange(4)==0:
                script.append(f'wait {rng.choice([1, 9, 17, 50, 80])}')
        frames[f'card{batch}'] = colours[pos]
        script += ['wait 120', f'shot card{batch}']
        if batch%4 == 3:
            script += ['press b', f'snap home{batch}', 'wait 400', f'lib nds {pos}', 'wait 700']
    text, _ = run(root, width, script)
    actual = [int(x) for x in re.findall(r'press (?:left|right): used, view 1 sys \d+ game (\d+)',text)]
    assert len(actual)==len(expected), (len(actual), text[-400:])
    for i,(got,want) in enumerate(zip(actual,expected)):
        assert got==want, (width, seed, i, got, want)
    assert text.count('press b: used, view 0 ')==16, text[-600:]
    for side in ('top','bot'):
        reference = (root/f'v-reference-{side}.png').read_bytes()
        assert reference!=(root/f'v-warm-{side}.png').read_bytes()
        for batch in range(3,64,4):
            assert (root/f'v-home{batch}-{side}.png').read_bytes()==reference, (side,batch)
    for name, colour in frames.items():
        rgb = subprocess.check_output(['convert', root/f'v-{name}-top.png', '-crop',
                                       f'1x1+{width//2}+{width*3//8}', '-depth','8','rgb:-'])
        assert rgb.hex()==colour, (width, seed, name, rgb.hex(), colour)
    print('PASS 2048 directional inputs, 16 Home returns, 64 cartridge samples', width)


def motion(root, width):
    script = ['lib nds 0', 'wait 750', 'shot shelf']
    phases = [('x',26), ('right',13), ('b',21)]
    for key,n in phases:
        script += ['press '+key, 'wait 1', f'shot {key}0']
        for i in range(1,n+1):
            script += ['wait 17', f'shot {key}{i}']
    text, _ = run(root,width,script)
    def image(name, panel='top'):
        return (root/f'v-{name}-{panel}.png').read_bytes()
    assert 'board cue boardLift' in text and 'board cue boardSeat' in text
    assert image('x0')!=image('shelf'), 'No immediate response to X'
    controls, shelf = image('x0','bot'), image('shelf','bot')
    assert controls!=shelf and image('b21','bot')==shelf
    for key,n in phases:
        frames = [image(f'{key}{i}') for i in range(n+1)]
        assert len(set(frames)) >= n*0.6, (key,len(set(frames)))
        assert frames[-1]==frames[-2], (key,'still moving')
        for i in range(2,n-2):
            assert len(set(frames[i-2:i+2]))>1, (key,i,'motion stalled')
        allowed = (controls,shelf) if key=='b' else (controls,)
        for i in range(n+1):
            assert image(f'{key}{i}','bot') in allowed, (key,i,'bottom changed')
    assert image('b21')==image('shelf'), 'closed cartridge differs from initial frame'
    print('PASS X, chip switch and close at 17 ms intervals, both panels', width)


def soak(root,width):
    script = ['lib nds 0','wait 750','shot warm']
    for i in range(12):
        script += ['bench 240 1 '+('left' if i%2 else 'right'), 'sleep 30']
    text,rss = run(root,width,script)
    times = [float(t) for t in re.findall(r'bench: 240 frames, .*?average, ([\d.]+) ms p95',text)]
    assert len(times)==12 and max(times)<50, (times,text[-400:])
    quarter = len(rss)//4
    assert quarter>=3, 'insufficient Linux RSS samples'
    growth = median(rss[-quarter:])-median(rss[quarter:2*quarter])
    assert max(rss)<256 and growth<24, (max(rss),growth)
    print(f'PASS {width} 2880 frames, worst batch p95 {max(times)} ms, '
          f'peak RSS {max(rss):.1f} MiB, late growth {growth:.1f} MiB')


print('FOLIO_STRESS_SEED',seed,flush=True)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    games = root/'roms/nds'
    (games/'media/cart').mkdir(parents=True)
    (root/'data').mkdir()
    for i,c in enumerate(colours):
        (games/f'Card{i:02}.nds').write_bytes(bytes(12)+f'T{i:03}'.encode()+bytes(496))
        swatch(games/f'media/cart/Card{i:02}.png', c)
    swatch(root/'board.png','125544')
    card = dict(x=168,y=87,w=304,h=330,src='=game.cart',fit='fill',folioFront=True)
    def panel(colour):
        return [dict(x=0,y=0,w=640,h=480,fill=colour)]
    theme = dict(name='Stress',base='light',folioDS=True,icons={'classic-board':'board.png'},
                 behavior=dict(scrollMs=65,wrap=True),
                 input=dict(library=dict(left='prev', right='next', b='back')),
                 screens=dict(library=dict(top=[card],bottom=panel('#784321')),
                              home=dict(top=panel('#5678ab'),bottom=panel('#2345cd'))))
    (root/'test.json').write_text(json.dumps(theme))
    for w in (640,1024):
        exercise(root,w)
        motion(root,w)
        soak(root,w)
