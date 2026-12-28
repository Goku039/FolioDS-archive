"""Headless RG DS Plus. Disposable TF2, colour fixtures, no network or games."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parents[2]
ui = repo / 'ui'
binary = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ui / 'banana-ui'


def swatch(path, colour):
    subprocess.run(['convert', '-size', '160x172', 'xc:#' + colour, 'PNG24:' + str(path)], check=True)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    data, games = root/'data', root/'two/nds'
    cache, media = data/'cache/nds-cards', games/'media'
    for folder in (root/'roms/nds', root/'sd2', cache, media/'box', media/'cart'):
        folder.mkdir(parents=True)
    (root/'sd2/roms').write_text(str(games.parent) + '\n')
    rom = games/'Trial.nds'
    rom.write_bytes(bytes(12) + b'YKWE' + bytes(496))
    swatch(media/'box/Trial.png', 'cc2200')
    swatch(root/'board.png', '125544')
    card = dict(x=168, y=87, w=304, h=330, children=[
        dict(x=0, y=0, w=304, h=330, fill='#333333'),
        dict(x=0, y=0, w=304, h=330, src='=either(game.cart,game.box)', fit='fill')])
    theme = dict(name='Picker', base='light', folioDS=True, icons={'classic-board':'board.png'},
                 screens=dict(library=dict(top=[card], bottom=[])))
    (root/'test.json').write_text(json.dumps(theme))
    env = dict(os.environ, BANANA_BOARD='rgds-plus', BANANA_RUN=tmp,
               BANANA_ROOT=tmp, BANANA_DS_ROOT=tmp, BANANA_WIFI='/bin/false')

    def run(script, width=640):
        proc = subprocess.run([binary, '--headless', root/'v-', '--size', f'{width}x{width*3//4}',
            '--assets', ui/'assets/rnds', '--banana', ui/'assets/banana',
            '--systems', repo/'system/rootfs/etc/banana/systems.conf', '--roms', root/'roms',
            '--data', data, '--theme', root/'test.json', '--script', 'lib nds 0; wait 750; '+script],
            env=env, check=True, capture_output=True, text=True, timeout=45)
        return proc.stdout + proc.stderr

    def pixel(shot, width=640, y=240):
        rgb = subprocess.check_output(['convert', root/f'v-{shot}-top.png',
            '-crop', f'1x1+{width//2}+{round(y*width/640)}', '-depth', '8', 'rgb:-'])
        return rgb.hex()

    run('shot auto')
    assert pixel('auto') == '333333', pixel('auto')
    style = data/'nds-card-styles.tsv'
    style.write_text('1\tnds/@sd2/Trial.nds\n')
    run('shot cover')
    assert pixel('cover') == 'cc2200'
    style.unlink()
    swatch(media/'cart/Trial.png', '885500')
    swatch(cache/'YKWE.png', '0055cc')
    (cache/'index.tsv').write_text(f'YKWE\t512:{int(rom.stat().st_mtime)}:@sd2/Trial.nds\n')
    for w in (640, 1024):
        log = run('shot shelf; press x; wait 1; shot first; wait 440; shot open; '
                  'press right; wait 1; wait 210; press down; wait 1; wait 210; '
                  'press a; wait 220; shot options; press b; wait 1; wait 220; '
                  'press b; wait 1; wait 350; shot back', w)
        assert pixel('shelf', w) == pixel('back', w) == '0055cc'
        assert pixel('shelf', w, 83) != '0055cc' and pixel('first', w, 83) == '0055cc'
        assert pixel('open', w) != '0055cc'
        assert (root/'v-open-bot.png').read_bytes() != (root/'v-options-bot.png').read_bytes()
        assert 'board cue boardLift' in log and 'board cue boardSeat' in log
        assert not (data/'nds-per-game.conf').exists()
        print('PASS TF2 scan priority, explicit cover, immediate lid, U1 and cancel', w)
    run('press x; wait 1; wait 440; press right; press a; wait 1; wait 350')
    assert 'Trial.nds = bananads' in (data/'nds-per-game.conf').read_text()

    # A snap draws one frame after servicing only the previous frame's
    # requests. The next game must be ready before a settled second render.
    theme['input'] = dict(library=dict(left='prev',right='next'))
    theme['screens']['library']['top'] = [
        dict(x=0,y=0,w=640,h=480,fill='#ffffff'),
        dict(x=168,y=87,w=304,h=330,src='=game.cart',fit='fill',folioFront=True)]
    (root/'test.json').write_text(json.dumps(theme))
    colours = []
    with (cache/'index.tsv').open('a') as index:
        for i in range(18):
            code = f'T{i:03d}'
            title = f'Card{i:02d}'
            rom = games/(title+'.nds')
            rom.write_bytes(bytes(12)+code.encode()+bytes(496))
            colours.append(f'{30+10*i:02x}22dd')
            swatch(cache/(code+'.png'),colours[-1])
            index.write(f'{code}\t512:{int(rom.stat().st_mtime)}:@sd2/{rom.name}\n')
    for w in (640,1024):
        positions = list(range(1,17)) + [14,12,10,8,6,4,2,0]
        script = ['shot cold']
        prev = 0
        for j, i in enumerate(positions):
            script += ['press right' if i>prev else 'press left']*abs(i-prev)
            script += ['wait 20',f'snap rail{j}']
            prev = i
        log = run(';'.join(script),w)
        for j, i in enumerate(positions):
            assert pixel(f'rail{j}',w)==colours[i], (w,j,i,pixel(f'rail{j}',w),log)
        print('PASS rapid forward, reversal and cache eviction', w)
