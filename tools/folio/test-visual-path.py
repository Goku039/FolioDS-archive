"""Native headless checks using coloured shape fixtures. No private artwork needed."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

repo = Path(__file__).resolve().parents[2]
ui = repo / 'ui'


def tile(path, rgb):
    def chunk(name, content):
        return (struct.pack('>I', len(content)) + name + content +
                struct.pack('>I', zlib.crc32(name + content)))
    rows = (bytes([0]) + bytes(rgb)*16)*16
    path.write_bytes(bytes.fromhex('89504e470d0a1a0a') +
                     chunk(b'IHDR', struct.pack('>IIBBBBB', 16,16,8,2,0,0,0)) +
                     chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


with tempfile.TemporaryDirectory(prefix="folio-render-") as tmp:
    folder = Path(tmp)
    for sub in ('roms/nds', 'data', 'ds', 'run'):
        (folder/sub).mkdir(parents=True, exist_ok=True)
    for name in ('Alpha','Beta'):
        (folder/'roms/nds'/(name+'.nds')).write_bytes(bytes(4096))
    tile(folder/'ink.png', (35,35,35))
    tile(folder/'paper.png', (236,236,236))
    tile(folder/'badge.png', (196,20,104))
    icons = {'classic-'+k:'ink.png' for k in 'word ds outline seal prompt warning'.split()}
    icons['classic-grid']='paper.png'
    icons.update({'classic-badge-'+str(i):'badge.png' for i in range(8)})
    icons.update({'classic-child-0-'+str(i):'badge.png' for i in range(3)})
    controls = {d:'deck:'+d for d in ('up','down','left','right')}
    controls.update(a='deck:open', x='deck:resume', y='deck:favorite', l='deck:prev',r='deck:next')
    tiles = []
    for i,(x,y,w) in enumerate(((82,62,473),(82,182,233),(322,182,233),(82,302,473))):
        tiles.append(dict(x=x,y=y,w=w,h=113,fill='#eeeeee',onTap=f'do:deck:{i}'))
        tiles.append(dict(x=x,y=y,w=w,h=6,fill='#bc0050',visible=f'=folioFocus=={i}'))
    theme = dict(name='Folio fixture', folioDS=True, base='light', icons=icons,
                 input=dict(home=controls), screens=dict(home=dict(top=[],bottom=tiles)))
    (folder/'test.json').write_text(json.dumps(theme))
    env = dict(os.environ, BANANA_BOARD='rgds-plus', BANANA_FAKE_NOW='1767225600',
               BANANA_ROOT=tmp, BANANA_DS_ROOT=str(folder/'ds'), BANANA_RUN=str(folder/'run'),
               BANANA_WIFI='/bin/false')
    def run(script, size='1024x768'):
        p=subprocess.run([ui/'banana-ui', '--headless',str(folder/'v-'),'--size',size,
            '--assets',ui/'assets/rnds','--banana',ui/'assets/banana',
            '--systems',repo/'system/rootfs/etc/banana/systems.conf',
            '--roms',folder/'roms','--data',folder/'data','--theme',folder/'test.json',
            '--script',script],text=True,env=env,stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, timeout=60)
        if p.returncode:
            raise RuntimeError(p.stdout + ' return code ' + str(p.returncode))
        return p.stdout

    def shot(name, panel='bot'):
        return (folder/f'v-{name}-{panel}.png').read_bytes()

    for size in ('640x480','1024x768'):
        run('splash boot 2200; outro white 180; outro echo 450; outro mark 820; '
            'outro dissolving 1050; outro gray 1260; outro black 1440; outro late 2000',size)
        assert shot('boot','top')==shot('mark','top')
        assert shot('white','top')==shot('white')==shot('echo')==shot('mark')!=shot('boot')
        assert len({shot(n,'top') for n in ('white','echo','mark','dissolving','gray','black')})==6
        assert shot('gray','top')==shot('gray')
        assert shot('black')==shot('black','top')==shot('late','top')==shot('late')
        print('PASS boot and shutdown layers',size)

        out=run('wait 500; shot home; press x; touch 1 310 105; shot same; '
                'press right; shot right; press down; shot library; press up; shot remembered; '
                'press start; press a; shot language; press right; shot screens; press up; '
                'shot blocked; press left; press up; shot startup; press down; shot again',size)
        assert 'press x: unused' in out and 'touch 310 105: unused' in out, out
        assert shot('home')==shot('same') and shot('right')==shot('remembered')
        assert len({shot(n) for n in ('home','right','library')})==3
        assert shot('screens')==shot('blocked') and shot('language')==shot('again')
        assert len({shot(n) for n in ('language','screens','startup')})==3
        print('PASS empty card, split row and Options navigation',size)
    run('press y')
    assert (folder/'data/favorite-systems.txt').read_text().splitlines()==['nds']
    run('press y')
    assert not (folder/'data/favorite-systems.txt').read_text().strip()
    game=folder/'roms/nds/Beta.nds'
    run(f'launchpath {game}; gameend 4')
    assert 'press x: unused' in run('press x')
    run(f'launchpath {game}; gameend 15')
    for action in ('press x','touch 1 310 105'):
        out=run('shot init; '+action+'; wait 5000; shot launched')
        assert 'launch 1: '+str(game) in out, out
    game.unlink()
    assert 'press x: unused' in run('press x')
    print('PASS system star, last played and missing title')
    # Give the setup suite the real language files and fonts in a mock root.
    # Artwork is still synthetic. Visually checking the private pack is separate.
    root = folder/'root'
    share = root/'usr/share'
    share.mkdir(parents=True)
    (share/'banana').symlink_to(ui/'assets',target_is_directory=True)
    (root/'etc').symlink_to(repo/'system/rootfs/etc',target_is_directory=True)
    subprocess.run([sys.executable, repo/'tools/folio/test-first-run.py', ui/'banana-ui',
                    root, folder/'test.json', folder/'setup'], check=True, env=env, timeout=100)
