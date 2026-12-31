"""Drive the real Achievement Hall on disposable TF2 data."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parents[2]
binary, theme = [Path(x).resolve() for x in sys.argv[1:]]
for width in (640, 1024):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        data = root/'data'
        hall = root/'hall'
        tf2 = root/'card/roms'
        for path in (data, hall, tf2/'nds', root/'roms/nds', root/'sd2'):
            path.mkdir(parents=True)
        (root/'sd2/roms').write_text(str(tf2)+'\n')

        def run(commands):
            p = subprocess.run([binary, '--headless', root/'view-', '--size', f'{width}x{width*3//4}',
                '--assets', repo/'ui/assets/rnds', '--banana', repo/'ui/assets/banana',
                '--systems', repo/'system/rootfs/etc/banana/systems.conf', '--roms', root/'roms',
                '--data', data, '--theme', theme, '--script',
                'frame;touch 1 600 450;frame;touch 1 590 230;frame;'+commands],
                env=dict(os.environ, BANANA_ROOT=tmp, BANANA_RUN=tmp, BANANA_DS_ROOT=tmp,
                         BANANA_BOARD='rgds-plus', BANANA_WIFI='/bin/false'),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30)
            assert p.returncode == 0 and 'view 2' not in p.stdout, p.stdout

        def shot(name, side="bot"):
            return (root/f'view-{name}-{side}.png').read_bytes()

        tile = 'press down;press down;shot tile;press a;'
        run(tile+'shot empty;press a;shot same;press b;shot back')
        assert shot('empty') == shot('same') != shot('back') == shot('tile')
        for title in ('.Hidden', 'Alpine', 'Bright', 'Circuit', 'Delta', 'Echo'):
            (tf2/'nds'/(title+'.nds')).write_bytes(bytes(512))
        digest = 'a'*32
        (hall/'index').write_text(f'Test\nOffline\n{digest} ready 2 5 10 25 1\t@sd2/Alpine.nds\n')
        (hall/digest).write_text(''.join(f'5 {s}\t\tBadge {i}\tTest description {i}\n'
            for i, s in enumerate(('Earned','Pending','Locked','Locked','Locked'))))
        run(tile+'shot out;press a;shot ignored')
        assert shot('out') == shot('ignored') != shot('empty')
        manifest = (hall/'library').read_text()
        assert len(manifest.splitlines())==5 and 'Hidden' not in manifest and '@sd2/Alpine.nds' in manifest
        (data/'accounts.conf').write_text('ra_user=Test\n')
        run(tile+'shot games;press right;shot more;press left;press a;shot all;press down;shot pending;'
            'press right;shot second;press x;shot earned;press x;shot locked;press x;shot reset;'
            'press b;shot games2;press b;shot back2')
        assert shot('games')==shot('games2')!=shot('more')
        assert shot('back2')==shot('tile')
        assert shot('all')==shot('reset')!=shot('games')!=shot('out')
        assert len({shot(k) for k in ('all','pending','second','earned','locked')})==5
        assert shot('pending','top')!=shot('all','top')
        run('touch 1 310 350;shot touchGames;touch 1 150 96;shot touchAll;touch 1 560 26;shot page;'
            'touch 1 460 446;shot touchEarned;touch 1 160 442;shot returned')
        assert shot('touchGames') == shot('games') == shot('returned')
        assert shot('touchAll') == shot('all') != shot('page')
        assert shot('touchEarned') == shot('earned')
        (data/'accounts.conf').write_text('ra_user=Other\n')
        run(tile+'press a;shot other')
        assert shot('other') == shot('out')
        print('PASS Hall TF2, hidden, empty, profile isolation, both screens, D-pad, touch, pages, filters, Back', width)
