"""Seeded RG DS Plus renderer stress. Only disposable cartridge and card data."""
import json
from stress_plan import NAVIGATION, BATCHES, REPLAY_WORKERS, WIDTHS, replay_range

if not __debug__:
    raise RuntimeError('Stress tests require assertions')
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


def launcher(root, width, commands):
    cmd = [binary, '--headless', root/'v-', '--size', f'{width}x{width*3//4}',
           '--assets', ui/'assets/rnds', '--banana', ui/'assets/banana',
           '--systems', repo/'system/rootfs/etc/banana/systems.conf', '--roms', root/'roms',
           '--data', root/'data', '--theme', root/'test.json', '--script', commands]
    env = dict(os.environ, BANANA_BOARD='rgds-plus', BANANA_RUN=str(root),
               BANANA_ROOT=str(root), BANANA_DS_ROOT=str(root), BANANA_WIFI='/bin/false',
               BANANA_FAKE_NOW='1767225600')
    return cmd,env


def run(root, width, script):
    # A missing frame must fail even when the previous run used the same name.
    for old in root.glob('v-*.png'):
        old.unlink()
    cmd,env=launcher(root,width,';'.join(script))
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
        if proc.returncode != 0:
            print(text[-12000:], file=sys.stderr)
            raise RuntimeError(f'Launcher exited {proc.returncode} at {width}, seed {seed}')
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


def render_benchmark(root,width):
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


def extended(root, width, batches, selected=None):
    if selected is None:
        selected = range(batches)
    from PIL import Image
    # Tap inside the two 50x90 arrow hit boxes of the Classic library.
    rng = random.Random(seed+width)
    for batch in range(batches):
        script=['home 0','shot ref','lib nds 0','wait 750','shot shelf']
        expected=[]
        positions=[]
        pos=0
        for i in range(50):
            for j in range(24):
                step=rng.choice([-1,1])
                if j%6==5:
                    x=rng.randrange(10,60)+(570 if step==1 else 0)
                    script.extend([f'touch 1 {x} {rng.randrange(193,283)}','frame'])
                else:
                    script.append('press right' if step==1 else 'press left')
                pos=(pos+step)%count
                if j%6!=5:
                    expected.append(pos)
                if rng.randrange(4)==0:
                    script.append('wait '+str(rng.choice([1,9,17,40,70])))
            positions.append(pos)
            script+=['wait 160', f'shot card{i}','press b',f'snap home{i}','wait 400',f'lib nds {pos}','wait 700','frame']
        # Consume exactly the original RNG stream. Each batch starts fresh
        # launcher processes. Do not restart the seed at the split point.
        if batch not in selected:
            continue
        text,_=run(root,width,script)
        actual=[int(x) for x in re.findall(r'press (?:left|right): used, view 1 sys \d+ game (\d+)',text)]
        assert actual==expected,(width,batch,len(actual),[(i,a,b) for i,(a,b) in enumerate(zip(actual,expected)) if a!=b][:4],text[-400:])
        assert len(re.findall(r'touch \d+ \d+: used',text))==200, text[-600:]
        assert text.count('press b: used, view 0 ')==50
        for side in ('top','bot'):
            ref=(root/f'v-ref-{side}.png').read_bytes()
            assert ref!=(root/f'v-shelf-{side}.png').read_bytes()
            for i in range(50):
                assert (root/f'v-home{i}-{side}.png').read_bytes()==ref,('Home',width,batch,i,side)
        for i,index in enumerate(positions):
            with Image.open(root/f'v-card{i}-top.png') as im:
                rgb=bytes(im.convert('RGB').getpixel((width//2,width*3//8))).hex()
                assert rgb==colours[index],('cart',width,batch,i,index,rgb)
            assert (root/f'v-card{i}-bot.png').read_bytes()==(root/'v-shelf-bot.png').read_bytes()
        # Exercise real per-game preference writes in the synthetic profile.
        conf=root/'data/nds-per-game.conf'
        if conf.exists():
            conf.unlink()
        script=['lib nds 0','wait 750','shot shelf']
        for i in range(20):
            script+=['press x','wait 1','wait 440',f'shot opened{i}']
            if i%2==0:
                script+=['press right','wait 1','wait 230','press a']
            else:
                script+=['press b']
            script+=['wait 1','wait 420',f'shot back{i}',f'lib nds {(i+1)//2}','wait 700']
        text,_=run(root,width,script)
        assert text.count('press x: game page for ')==20,text[-600:]
        settings=conf.read_text().splitlines()
        for i in range(10):
            assert f'Card{i:02}.nds = bananads' in settings,settings
        for i in range(20):
            for side in ('top','bot'):
                opened=(root/f'v-opened{i}-{side}.png').read_bytes()
                back=(root/f'v-back{i}-{side}.png').read_bytes()
                assert opened!=back,('lid',width,i,side)
                if side=='bot':
                    assert back==(root/'v-shelf-bot.png').read_bytes()
            with Image.open(root/f'v-back{i}-top.png') as im:
                assert bytes(im.convert('RGB').getpixel((width//2,width*3//8))).hex()==colours[i//2]
        conf.unlink()
        script=['home 0','shot ref']
        for i in range(10):
            script+=['press start',f'shot settings{i}','press b',f'snap back{i}']
        text,_=run(root,width,script)
        assert text.count('press start: settings open')==text.count('press b: settings closed')==10,text[-500:]
        for side in ('top','bot'):
            ref=(root/f'v-ref-{side}.png').read_bytes()
            for i in range(10):
                assert (root/f'v-settings{i}-{side}.png').read_bytes()!=ref
                assert (root/f'v-back{i}-{side}.png').read_bytes()==ref
        if (batch+1)%5==0:
            print('Progress',width,batch+1,'of',batches,flush=True)
    batches=len(selected)
    print('PASS',width,batches*1000,'random buttons,',batches*200,'taps,',batches*50,
          'Home returns and carts,',batches*20,'lids,',batches*10,'switches and Settings cycles',flush=True)


def settings_focus(root, width):
    # Compare both the upper description and the lower cursor with a fresh
    # visit. A redundant shoulder press must leave the fourth icon selected.
    script = ['home 0', 'press start', 'shot dsFirst', 'press r', 'shot folioFirst', 'press l']
    routes = [('keys', 'press r', 'press l'), ('tap', 'touch 1 530 30', 'touch 1 90 30')]
    for route, forward, back in routes:
        for tab, same, switch in [('ds', 'l', forward), ('folio', 'r', back)]:
            name = route + tab
            script += ['press right'] * 3 + ['shot '+name+'Last', 'press '+same,
                      'shot '+name+'Stay', switch, 'shot '+name+'Switched']
    script += ['press b']
    text, _ = run(root, width, script)
    assert 'press b: settings closed' in text, text
    for side in ('top', 'bot'):
        def frame(label):
            return (root/f'v-{label}-{side}.png').read_bytes()
        assert frame('dsFirst') != frame('folioFirst'), (width, side)
        for route, _, _ in routes:
            for tab, target in [('ds', 'folio'), ('folio', 'ds')]:
                name = route + tab
                assert frame(name+'Last') == frame(name+'Stay') != frame(tab+'First'), (width, side, name)
                assert frame(name+'Switched') == frame(target+'First'), (width, side, name)
    print('PASS Settings first icon and help after shoulder and touch switches', width)


def artwork_failures(root,width):
    path=root/'roms/nds/media/cart/Card01.png'
    original=path.read_bytes()
    try:
        for payload in (None,b'',b'not an image',original[:20]):
            if payload is None:
                path.unlink()
            else:
                path.write_bytes(payload)
            text,_=run(root,width,['lib nds 0','wait 750','shot ref','press right','wait 500',
                                   'shot bad','press left','wait 500','shot recovered'])
            assert 'game 1' in text and 'game 0' in text
            ref=(root/'v-ref-top.png').read_bytes()
            assert (root/'v-bad-top.png').read_bytes()!=ref
            for side in ('top','bot'):
                assert (root/f'v-ref-{side}.png').read_bytes()==(root/f'v-recovered-{side}.png').read_bytes()
    finally:
        path.write_bytes(original)
    print('PASS missing, empty, invalid and truncated artwork recovery',width,flush=True)


def lifecycle(root, width):
    # Repeatedly allocate and release the cartridge and Settings views in a
    # single instrumented launcher, then let LeakSanitizer inspect normal exit.
    cycles = 12
    script = ['home 0', 'shot ref']
    for i in range(cycles):
        script += [f'lib nds {i}', 'wait 750', 'press right', 'wait 160',
                   'press x', 'wait 1', 'wait 440', 'shot opened',
                   'press right', 'wait 1', 'wait 230', 'press a',
                   'wait 1', 'wait 420', 'press b', 'wait 400',
                   'press start', 'shot settings', 'press b', f'snap back{i}']
    text, _ = run(root, width, script)
    for event in ('press x: game page for ', 'press b: used, view 0 ', 'press start: settings open'):
        assert text.count(event) == cycles, (event, text[-1000:])
    conf = root/'data/nds-per-game.conf'
    settings = conf.read_text().splitlines()
    for i in range(cycles):
        assert f'Card{i+1:02}.nds = bananads' in settings, settings
        for side in ('top', 'bot'):
            assert (root/f'v-back{i}-{side}.png').read_bytes() == (root/f'v-ref-{side}.png').read_bytes()
    conf.unlink()
    print('PASS launcher lifecycle', width, cycles, 'chip switches, Home returns and Settings cycles')


def virtual_time(root,width):
    # These waits move only the launcher's synthetic frame clock. Compare
    # settled and post-idle frames, then require responsive controls.
    script=['home 0','wait 750','shot start','wait 7200000','shot idle',
            'lib nds 0','wait 750','shot shelf','press right','frame',
            'wait 86400000','shot after','press left','frame','wait 750',
            'shot back','press b','wait 750','shot home']
    text,_=run(root,width,script)
    def pair(name):
        return tuple((root/f'v-{name}-{side}.png').read_bytes() for side in ('top','bot'))
    assert pair('start')==pair('idle')==pair('home'), text[-500:]
    assert pair('shelf')==pair('back') and pair('after')[0]!=pair('shelf')[0]
    assert 'press b: used, view 0 ' in text
    print('PASS virtual clock',width,'two hours idle and one day during scroll')


def render_run(root,width,*,blocks):
    # Exercise every assigned block in one process, with a sample every 600 frames.
    assert len(blocks) >= 12
    import select
    cmd,env=launcher(root,width,'-')
    rss=[]
    start=time.monotonic()
    samples=[]
    with subprocess.Popen(cmd,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT) as proc:
        try:
            def send(command):
                proc.stdin.write(command.encode())
                proc.stdin.flush()
            # Replay workers use different starting cartridges.
            initial=blocks.start%count
            send(f'lib nds {initial};wait 750;shot warm;bench 600 2 right;')
            pending=b''
            finishing=False
            while True:
                ready,_,_=select.select([proc.stdout],[],[],60)
                assert ready, 'launcher stopped responding'
                data=os.read(proc.stdout.fileno(),65536)
                if not data:
                    break
                lines=(pending+data).split(b'\n')
                pending=lines.pop()
                for line in lines:
                    match=re.search(rb'bench: 600 frames, .*?average, ([\d.]+) ms p95',line)
                    if not match:
                        continue
                    samples.append(float(match[1]))
                    elapsed=time.monotonic()-start
                    status=Path(f'/proc/{proc.pid}/status').read_text()
                    rss.append(int(re.search(r'VmRSS:\s+(\d+)',status)[1])/1024)
                    assert rss[-1]<256 and samples[-1]<50,(elapsed,rss[-1],samples[-1])
                    if len(samples)%30==0:
                        print('Replay',len(samples),'of',len(blocks),'blocks, RSS',round(rss[-1],1),'MiB',flush=True)
                    if len(samples)==len(blocks):
                        send('shot final;')
                        proc.stdin.close()
                        finishing=True
                    else:
                        send('bench 600 2 '+('left;' if len(samples)%2 else 'right;'))
            assert finishing and proc.wait(timeout=5)==0
        finally:
            if proc.poll() is None:
                proc.kill()
        assert all((root/f'v-final-{side}.png').stat().st_size>0 for side in ('top','bot'))
        assert len(samples)==len(blocks)
        q=len(rss)//4
        assert q>=3 and median(rss[-q:])-median(rss[q:2*q])<24
        print('PASS frame replay, blocks',blocks.start,'to',blocks.stop-1,
              len(samples)*600,'frames, elapsed',round(time.monotonic()-start,2),
              's, peak RSS',round(max(rss),2),'MiB, worst batch p95',max(samples),'ms',flush=True)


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
    mode=sys.argv[2] if len(sys.argv)>2 else 'normal'
    assert len(sys.argv)<=3
    shard=NAVIGATION.get(mode)
    replay={f'replay-{i}':replay_range(i) for i in range(REPLAY_WORKERS)}
    replay['replay']=replay_range(0,1)
    assert mode in ('normal','extended','smoke','clock','lifecycle') or shard or mode in replay
    if mode in ('extended','smoke') or shard:
        for x,key in [(10,'left'),(580,'right')]:
            theme['screens']['library']['bottom'].append(dict(x=x,y=193,w=50,h=90,onTap=key))
    (root/'test.json').write_text(json.dumps(theme))
    for w in ([shard[0]] if shard else WIDTHS):
        if mode in ('normal', 'smoke'):
            settings_focus(root,w)
        if mode in ("clock","smoke"):
            virtual_time(root,w)
        if mode=='lifecycle':
            artwork_failures(root,w)
            lifecycle(root,w)
        if mode=='normal':
            exercise(root,w)
            motion(root,w)
            render_benchmark(root,w)
        if mode in ('extended','smoke') or shard:
            artwork_failures(root,w)
            extended(root,w,1 if mode=='smoke' else BATCHES,shard[1] if shard else None)
    if mode=='smoke':
        render_run(root,1024,blocks=range(12))
    if mode in replay:
        render_run(root,1024,blocks=replay[mode])
