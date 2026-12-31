"""Capture the native launcher against exported Classic panels using disposable data."""
import base64
import json
import os
import shutil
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
launcher = Path(os.environ.get('FOLIO_TEST_UI',ui/'banana-ui')).resolve()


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
    clock = t['screens']['home']['top'][0]
    band = next(node for node in clock['children'] if 'children' in node)
    clock['children'] = base['screens']['home']['top']
    t['components']['status'] = base['components']['status']
    t['components']['status']['children'].insert(1,band)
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
    if sys.argv[2:] == ['--export-theme']:
        # Dereference the audit font here. The source tree is absent in QEMU.
        shutil.copytree(theme.parent, out/'themes')
        sys.exit(0)
    subprocess.run([sys.executable, here/"test-play-log.py", launcher, theme], check=True)
    subprocess.run([sys.executable, here/"test-media-ui.py", launcher, theme], check=True)
    subprocess.run([sys.executable, here/"test-hall.py", launcher, theme], check=True)
    subprocess.run([sys.executable, here/"test-diagnostic-ui.py", launcher, theme], check=True)
    for d in ('roms/nds','data','ds','run','usr/share'):
        (root/d).mkdir(parents=True)
    (root/'usr/share/banana').symlink_to(ui/'assets',target_is_directory=True)
    (root/'etc').symlink_to(repo/'system/rootfs/etc',target_is_directory=True)
    for name in ('Alpine','Breeze','Castle'):
        (root/'roms/nds'/(name+'.nds')).write_bytes(bytes(4096))
    # A full card, a box without a card, and a title screen alone. A DS
    # title screenshot is two stacked screens and never belongs on a card.
    media = root/'roms/nds/media'
    for kind in ('box', 'label', 'cart'):
        (media/kind).mkdir(parents=True)
    for name in ('Alpine','Breeze','Castle'):
        Image.new('RGB',(256,384),'#ff00ff').save(media/'label'/(name+'.png'))
    for name in ('Alpine','Breeze'):
        Image.new('RGB',(160,140),'#33bb55').save(media/'box'/(name+'.png'))
    Image.new('RGB',(192,208),'#167bbc').save(media/'cart/Alpine.png')
    env = dict(os.environ, BANANA_BOARD='rgds-plus', BANANA_FAKE_NOW='1767225600',
               BANANA_ROOT=tmp, BANANA_DS_ROOT=str(root/'ds'), BANANA_RUN=str(root/'run'),
               BANANA_WIFI='/bin/false')

    # Read-only responses from fixture helpers. No network or save operations.
    manager=root/'manager'
    manager.write_text("#!/bin/sh\n[ \"$1\" = saves ] || exit 1\n"+
        "printf 'ds\\tAlpine\\tTest save\\tinfo\\tReady\\n"+
        "ds\\tAlpine\\tProtect save\\tprotect\\t-\\n"+
        "ds\\tAlpine\\tRestore sav 2026-01-01\\trestore\\t1\\nend\\n'\n")
    manager.chmod(0o700)
    env['FOLIO_TEST_MANAGER']=str(manager)

    # Replay the stock branch's System navigation too. A passing Classic
    # menu does not exercise its cursor, the language prompt or save path.
    def stock_system(size):
        dest=root/size
        dest.mkdir()
        def drive(script):
            p=subprocess.run([launcher,'--headless',str(dest/'test-'),'--size',size,
                '--assets',ui/'assets/rnds','--banana',ui/'assets/banana','--splash',ui/'assets/splash',
                '--systems',root/'etc/banana/systems.conf','--roms',root/'roms','--data',dest,
                '--script','home nds; press start; '+script],text=True,env=env,
                stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30,check=True)
            return p.stdout
        enter='press r; '*5+'press a; '+'press down; '*4
        config=dest/'settings.conf'
        language=enter+'press right; '+'press down; '*3+'press a; '
        drive(language+'press a')
        assert not config.exists() or 'language = ' not in config.read_text(), size
        output=drive('press a; press down; press r; press b; '+enter+
                     'press down; press right; press b; press b')
        assert 'press b: settings closed' in output, output
        assert any(x.startswith('timezone = ') and not x.startswith('timezone = U')
                   for x in config.read_text().splitlines()), config.read_text()
        drive(language+'press down; press a')
        assert 'language = fi' in config.read_text().splitlines(), config.read_text()
        print('PASS System timezone, B exit and language No/Yes',size)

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
        return p.stdout

    try:
        capture(';'.join(f'splash start{n} {n}' for n in (0,260,520,740,980,1300,1800,2200,2400,2850,3350,4050)))
        capture('splash initial 2850 2')
        capture('shot beforeOff; '+';'.join(f'outro off{n} {n}' for n in (0,90,180,450,695,820,1050,1260,1380,1440)))
        subprocess.run([sys.executable,here/'test-first-run.py',launcher,root,theme,frames],
                       check=True,env=env,timeout=120)
        capture('shot home; press start; shot settings; press r; shot system; press l; press b; shot back')
        for i,name in enumerate(('options','clock','user','touch','games','device','wifi','tools')):
            capture('press start; '+('press r; ' if i>=4 else '')+'press right; '*(i%4)+
                    f'shot {name}; press a; shot {name}Open; press b; shot {name}Back')
        capture('press start; press a; press a; shot lang; press b; shot langBack; press right; press a; shot screens')
        capture('press start; press right; press right; press a; press a; shot nickname')
        capture('shot touchHome; touch 1 164 230; shot touchPicto')
        capture('press a; shot rooms; press a; shot clean; touchdown 1 88 155; '
                'touchmove 1 443 285; touchup 1 450 301; shot ink; press a; shot sent')
        capture('press right; press a; shot update; press b; shot return')
        capture('shot beforeCards; touch 1 320 350; wait 800; shot cardScan; '
                'press right; wait 800; shot cardAuto; press right; wait 800; shot cardIcon')
        styles=root/'data/nds-card-styles.tsv'
        styles.write_text('1\tnds/Breeze.nds\n')
        try:
            capture('lib nds 1; wait 800; shot cardCover')
        finally:
            styles.unlink()
        def card(name):
            with Image.open(frames/f'ui-card{name}-top.png') as im:
                return im.convert('RGB')
        scan, cover, icon = map(card, ('Scan','Cover','Icon'))
        for xy in ((512,364), (402,193), (590,620)):
            assert scan.getpixel(xy) == (22,123,188), 'Card scan was cropped or overlaid'
        auto=card('Auto')
        assert (51,187,85) not in set(auto.crop((330,175,690,630)).getdata()), 'Auto used the legacy cover'
        assert cover.getpixel((512,364)) == (51,187,85), 'Explicit Cover ignored'
        for im in (auto,cover,icon):
            assert min(im.getpixel((362,215))) > 215, 'Missing paper header'
            assert max(im.getpixel((288,368))) < 100, 'Missing card edge'
            assert (255,0,255) not in {rgb for count,rgb in im.getcolors(1024*768)}
        print('PASS cartridge scan, box art and icon priority')
        capture('press down; press a; wait 400; shot library; press y; shot star; press r; '
                'wait 400; shot favorites; press x; shot gameOptions')
        for name,directions in [('alarm',''),('date','press up;'),('time','press right;')]:
            capture('press start; press right; press a; '+directions+
                    'press a; shot edit'+name+'; press b; shot back'+name)
        profile='press start; press right; press right; press a; '
        capture(profile+'press right; press a; shot message; '+'press a; '*14+
                'shot line2; press start; shot msgBack')
        capture(profile+'press right; press a; shot reloaded; press select; shot cancelled')
        capture(profile+'press up; press a; press right; press right; shot red; '
                'touch 1 325 440; shot gap; press a; press b; press b; shot redHome')
        capture(profile+'press left; press a; shot editBirth')
        capture('row Recovery folio_check; shot recovery; row System folio_files; shot files; '
                'press a; shot cards; press a; shot directory')
        capture('press a; press down; press down; shot roomC; press a; shot padC')
        capture('press a; touch 1 235 285; shot tapC')
        capture('press start; press right; press a; press a; press x; shot alarmX; '
                'touch 1 460 34; shot alarmAgain; press b')
        capture('press start; '+'press right; '*3+'press a; shot target; '+
                ''.join(f'touch 1 {x} {y}; ' for x,y in
                    [(78,78),(558,398),(320,240),(45,140),(595,140),(45,355),(595,355)])+
                'shot tested; press x; shot retry')
        for key,section in [('folio_saves','System'),('folio_recovery','System'),
                            ('folio_files','System'),('timezone','System'),('quick_resume','Nintendo DS')]:
            capture(f'row {section} {key}; shot row_{key}; press a; shot open_{key}')
        save_log = capture('row System folio_saves; press a; wait 400; shot saves; press a; shot saveActions; '
                           'press right; press a; shot backups; press a; shot confirmRestore; '
                           'press b; shot cancelRestore; press b; shot backToActions; '
                           'press b; shot backToSaves')
        assert 'saves: the list read, 1 games' in save_log, save_log
        capture('lib nds 0; wait 800; shot shelf; press x; shot sliding; wait 450; shot engines; '
                'press right; shot swapStart; wait 90; shot hopping; wait 120; shot swapped; '
                'press down; shot u1Start; wait 90; shot u1Hop; wait 120; shot u1; press a; shot perGame; press r; shot perGame2; '
                'press r; shot perGame3; press b; press b; shot closing; wait 350; shot closed')
        def panel(name,side):
            return (frames/f'ui-{name}-{side}.png').read_bytes()
        assert len({panel(k,'bot') for k in ('engines','hopping','swapped','u1Hop','u1')})==1
        assert len({panel(k,'top') for k in ('engines','hopping','swapped','u1Hop','u1')})==5
        assert panel('perGame','bot') != panel('u1','bot')
        assert not (root/'data/nds-per-game.conf').exists(), 'Cancel saved the chip preview'
        print('PASS chip hopping, passive lower screen, U1 and cancel')
        for route,action in [('button','press a'), ('touch','touch 1 555 450')]:
            log=capture(f'lib nds 1; wait 1200; shot {route}Warm; wait 1000; shot {route}Idle; '
                        f'{action}; shot {route}Begin; wait 270; shot {route}Lip; press a; press right; '
                        f'wait 220; shot {route}Slide; wait 119; shot {route}Dark; wait 11; wait 1')
            assert log.count('launch 1:')==log.count('game starts:')==1, log
            assert log.index(f'shot {route}Dark') < log.index('launch 1:')
            for side in ('top','bot'):
                assert panel(route+'Idle',side)==panel(route+'Begin',side)
                assert (panel(route+'Idle',side)==panel(route+'Lip',side)) == (side=='bot')
                assert panel(route+'Slide',side)!=panel(route+'Lip',side)
                with Image.open(frames/f'ui-{route}Dark-{side}.png') as im:
                    assert not im.convert('RGB').getbbox()
        print('PASS Play by touch and A, coordinated panel fades and single launch')
        capture('row Recovery folio_check; shot recoveryPage; press r; shot recoveryMore')
        wifi=root/'wifi'
        wifi.write_text("#!/bin/sh\n[ \"$1\" = scan ] || exit 0\n"
                        "printf '02:00:00:00:00:01\\t2437\\t-39\\t[WPA2-PSK-CCMP][ESS]\\tTest Wi-Fi\\n'\n")
        wifi.chmod(0o700)
        env['BANANA_WIFI']=str(wifi)
        with (root/'data/settings.conf').open('a') as conf:
            conf.write('\nwifi = on\n')
        capture('row Network network; press a; wait 400; shot scan; press a; shot wifiEntry; '
                'press a; shot masked; press b; press b; shot scanBack')
        capture('press start; press a; press a; shot english; press left; press up; '
                'touch 1 332 440; shot edge; press right; shot german; press right; shot stillGerman')
        capture('setup; shot firstCell; press left; press up; shot firstEdge; press right; shot secondCell; '
                'press right; shot secondEdge')
        startMode='press start; press a; press up; shot startupTile; press a; '
        capture(startMode+'press up; shot manual; press down; shot auto; press b; shot startupBack')
        capture(startMode+'touch 1 260 120; shot tapManual; touch 1 280 290; shot tapAuto; '
                'touch 1 320 444; shot between; press b')
        for mode,prefix in [('right','press r;'),('left','press r; shot otherPage; press l;'),
                            ('expand','press a;'),('reveal','press a; press a;')]:
            times=(0,45,90,135,180,225)
            capture('press start; shot before'+mode+'; '+prefix+
                    ';'.join(f'transition {ms}; shot {mode}{ms}' for ms in times)+
                    '; transition -1; shot after'+mode)
        for mode,route in [('ask','setup; press a;'),('step','setupat color;')]:
            capture(route+';'.join(f'transition {ms}; shot {mode}{ms}' for ms in (0,45,90,135,180))+
                    '; transition -1; shot after'+mode)
        def same(a,b,side='bot'):
            with Image.open(frames/f'ui-{a}-{side}.png') as x, Image.open(frames/f'ui-{b}-{side}.png') as y:
                return x.tobytes()==y.tobytes()
        assert same('initial','start0') and same('initial','start2850','top')
        assert not same('initial','start2200'), 'Returning boot lost its health notice'
        assert same('start2200','start3350') and not same('start2850','start3350')
        assert same('start2850','start4050') and same('start2850','start3350','top')
        for panel in ('top','bot'):
            assert same('beforeOff','off0',panel), 'Shutdown lost the menu on '+panel
            assert not same('off0','off90',panel) and not same('off90','off180',panel)
        assert same('off820','start2850','top') and same('off820','initial')
        # The middle title strip must show the parent, not a second "Settings".
        def parent_strip(name):
            with Image.open(frames/f'ui-{name}-top.png') as x:
                return x.crop(tuple(round(i*x.width/640) for i in (125,322,350,356))).tobytes()
        assert parent_strip('nickname') == parent_strip('message')
        assert len({parent_strip(n) for n in ('nickname','alarmX','manual')}) == 3
        for mode in ('left','right','expand','reveal'):
            assert not same(mode+'45',mode+'135'), mode
            assert same(mode+'225','after'+mode), mode
        for mode,side in [('ask','bot'),('step','top')]:
            assert not same(mode+'45',mode+'135',side), mode
            assert same(mode+'180','after'+mode,side), mode
        assert same('english','edge') and same('german','stillGerman') and not same('english','german')
        assert same('firstCell','firstEdge') and same('secondCell','secondEdge') and not same('firstCell','secondCell')
        assert same('manual','tapManual') and same('auto','tapAuto') and not same('manual','auto')
        assert same('auto','between') and same('startupTile','startupBack')
        assert same('backups','cancelRestore') and not same('backups','confirmRestore','top')
        assert not same('saves','saveActions') and same('saves','backToSaves')
        assert not same('backups','backToActions') and not same('backups','saves')
        assert not same('scan','wifiEntry') and not same('wifiEntry','masked')
        assert not same('recoveryPage','recoveryMore')
        assert same('padC','tapC') and not same('padC','clean')
        assert same('target','retry') and not same('target','tested')
        assert not same('alarmX','alarmAgain')
        assert same('langBack','optionsOpen') and not same('screens','optionsOpen')
        assert same('backalarm','clockOpen') and same('cancelled','msgBack')
        assert same('red','gap'), 'Blank area confirmed the color'
        assert not same('home','redHome','top'), 'Home ignored the saved favorite color'
        assert not same('line2','message') and not same('message','reloaded')
        assert '1'*14 in (root/'data/folio-profile.conf').read_text()
        assert not same('home','library') and not same('home','update')
        assert not same('rooms','clean') and not same('clean','ink')
        assert not same('sent','clean','top')
        assert same('touchPicto','rooms'), 'Touch did not enter PictoChat'
        print('PASS native screen transitions and persisted profile')
        for size in ('640x480','1024x768'):
            stock_system(size)
    finally:
        sheets()
