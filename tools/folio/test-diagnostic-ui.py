"""Headless Recovery tests with the supplied Classic theme and isolated storage."""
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
        for path in ('roms/nds', 'data', 'run'):
            (root/path).mkdir(parents=True)
        report = root/'data/logs/folio-report.txt'
        def run(action):
            subprocess.run([binary, '--headless', root/'v-', '--size', f'{width}x{width*3//4}',
                '--assets', repo/'ui/assets/rnds', '--banana', repo/'ui/assets/banana',
                '--systems', repo/'system/rootfs/etc/banana/systems.conf',
                '--roms', root/'roms', '--data', root/'data', '--theme', theme, '--script',
                'home nds;press start;row Recovery folio_diagnose;frame;shot row;'+action],
                env=dict(os.environ, BANANA_BOARD='rgds-plus', BANANA_RUN=str(root/'run'),
                         BANANA_ROOT=tmp, BANANA_DS_ROOT=tmp, BANANA_WIFI='/bin/false'),
                check=True, capture_output=True, timeout=30)
        def shot(name, side='top'):
            return (root/f'v-{name}-{side}.png').read_bytes()
        run('press y;shot help;press b;press a;shot result;press b;press right;shot log;press b;shot back')
        assert 'launcher_draws=' in report.read_text()
        assert shot('result') != shot('help')
        assert len({shot(name,'bot') for name in ('row','log','back')}) == 3
        report.unlink()
        run('frame;touch 1 452 450;frame;shot tapped')
        assert report.exists(),width
        assert shot('tapped') == shot('result'),width
        assert not (root/'data/logs/folio-battery.csv').exists()
        print('PASS Recovery diagnostics, D-pad, B, touch and default off',width)
