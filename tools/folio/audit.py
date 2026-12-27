"""Capture the native launcher against exported Classic panels using disposable data."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from PIL import Image, ImageDraw

repo = Path(__file__).resolve().parents[2]
ui = repo/'ui'
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=False)
frames = out/'frames'
frames.mkdir()
here = Path(__file__).resolve().parent
launcher = ui/'banana-ui'


def public_theme(tmp):
    # Generate the same panels used in production. No user pack, saves, ROMs or keys.
    font = next((ui/'assets/rnds').rglob('*proportional*zh*hans*.ttf'), None)
    if font is None:
        font = next((ui/'assets').rglob('*.ttf'))
    print('Audit font', font)
    subprocess.run([sys.executable, here/'preview/alpha13/export.py', font, tmp/'art'], check=True)
    base = json.loads((repo/'system/rootfs/usr/share/banana/themes/folio-ds.json').read_text())
    top = [{} for _ in range(69)]
    top[13] = {'src':'clock/s-0.png'}
    bottom = [{} for _ in range(19)]
    bottom[2] = {'src':'bottom-home-panels-overlay.png'}
    variables = ('dMonth dDay calendarYear monthName monthShort weekdayBaseYear weekdayIndex '
                 'weekdayShort firstWeekday daysThisMonth calendarRowsVisible')
    template = dict(fonts={'nds':'audit.ttf'}, vars=dict.fromkeys(variables.split(), 0),
                    screens=dict(home=dict(top=top, bottom=bottom), launch=dict(bottom=[{}])),
                    behavior=dict(launchMs=720, cues=[]))
    with ZipFile(tmp/'test.zip','w') as z:
        z.writestr('DS Blue Hardware.json', json.dumps(template))
    subprocess.run([sys.executable, here.parent/'folio-theme.py', tmp/'test.zip',
                    tmp/'classic.zip', '--classic-art', tmp/'art'], check=True)
    with ZipFile(tmp/'classic.zip') as z:
        z.extractall(tmp/'pack')
    pack = tmp/'pack'
    (pack/'audit.ttf').symlink_to(font)
    path = pack/'folio-blue.json'
    t = json.loads(path.read_text())
    t['components']['paper'] = base['components']['paper']
    t['screens']['home']['top'] = base['screens']['home']['top'] + t['screens']['home']['top'][-1:]
    t['vars'].update(base['vars'])
    path.write_text(json.dumps(t))
    (out/'README.txt').write_text(
        'Native Linux host, synthetic titles, default clock and paper, substitute font '+font.name+
        '. Classic panels exported from this commit. No hardware pack, audio or device validation.\n'
        'Commands are recorded in routes.txt. Setup uses 640x480. Other captures use 1024x768.\n')
    return path


def sheets():
    files = sorted(frames.glob('*-bot.png'), key=lambda p:p.stat().st_mtime_ns)
    for start in range(0, len(files), 4):
        sheet = Image.new('RGB',(4*264,416),'#18232d')
        draw = ImageDraw.Draw(sheet)
        for i, f in enumerate(files[start:start+4]):
            name = f.name[:-8]
            draw.text((264*i+4,3),name)
            for j,side in enumerate(['top','bot']):
                with Image.open(frames/(name+'-'+side+'.png')) as im:
                    assert im.size in ((640,480),(1024,768)), im.size
                    sheet.paste(im.convert('RGB').resize((256,192)),(264*i+4,22+195*j))
        path = out/f'sheet-{start//4:02d}.png'
        sheet.save(path)
        if os.environ.get('FOLIO_LOG_THUMBNAILS') == '1':
            data = base64.b64encode(path.read_bytes()).decode()
            for i in range(0,len(data),4096):
                print('AUDIT',start//4,data[i:i+4096])
    print(len(files),'screen pairs')


with tempfile.TemporaryDirectory(prefix='folio-audit-') as tmp:
    root = Path(tmp)
    theme = public_theme(root)
    for d in ('roms/nds','data','ds','run','usr/share'):
        (root/d).mkdir(parents=True)
    (root/'usr/share/banana').symlink_to(ui/'assets',target_is_directory=True)
    (root/'etc').symlink_to(repo/'system/rootfs/etc',target_is_directory=True)
    for name in ('Alpine','Breeze','Castle'):
        (root/'roms/nds'/(name+'.nds')).write_bytes(bytes(4096))
    env = dict(os.environ, BANANA_BOARD='rgds-plus', BANANA_FAKE_NOW='1767225600',
               BANANA_ROOT=tmp, BANANA_DS_ROOT=str(root/'ds'), BANANA_RUN=str(root/'run'),
               BANANA_WIFI='/bin/false')

    def capture(script):
        with (out/'routes.txt').open('a') as f:
            print(script,file=f)
        p = subprocess.run([launcher, '--headless', str(frames/'ui-'), '--size', '1024x768',
            '--assets', ui/'assets/rnds','--banana',ui/'assets/banana',
            '--systems',root/'etc/banana/systems.conf','--roms',root/'roms','--data',root/'data',
            '--theme',theme,'--script','wait 500; '+script], env=env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90)
        print(p.stdout)
        p.check_returncode()

    try:
        capture(';'.join(f'splash start{n} {n}' for n in (0,260,520,740,980,1300,1800,2400)))
        capture(';'.join(f'outro off{n} {n}' for n in (0,180,450,820,1050,1260,1380,1440)))
        subprocess.run([sys.executable,here/'test-first-run.py',launcher,root,theme,frames],
                       check=True,env=env,timeout=120)
        capture('shot home; press start; shot settings; press r; shot system; press l; press b; shot back')
        for i,name in enumerate(('options','clock','user','touch','games','device','wifi','tools')):
            capture('press start; '+('press r; ' if i>=4 else '')+'press right; '*(i%4)+
                    f'shot {name}; press a; shot {name}Open; press b; shot {name}Back')
        capture('press start; press a; press a; shot lang; press b; press right; press a; shot screens')
        capture('press start; press right; press right; press a; press a; shot nickname')
        capture('touch 1 164 230; shot rooms; press a; shot clean; touchdown 1 88 155; '
                'touchmove 1 443 285; touchup 1 450 301; shot ink; press a; shot sent')
        capture('touch 1 468 238; shot update; press b; shot return')
        capture('touch 1 320 350; wait 400; shot library; press y; shot star; press r; '
                'wait 400; shot favorites; press x; shot gameOptions')
        capture('row Recovery folio_check; shot recovery; row System folio_files; shot files; '
                'press a; shot cards; press a; shot directory')
    finally:
        sheets()
