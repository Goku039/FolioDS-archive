"""Use the real Classic controls on a disposable library and a local MP3 noise fixture."""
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
        tracks = root/'Folio/Sound Studio'
        games = root/'roms/nds'
        for path in (data, tracks, games):
            path.mkdir(parents=True)
        for title in ('.Hidden', 'Alpine', 'Bright', 'Circuit'):
            (games/(title+'.nds')).write_bytes(bytes(512))

        def run(commands):
            p = subprocess.run([binary, '--headless', root/'view-', '--size', f'{width}x{width*3//4}',
                '--assets', repo/'ui/assets/rnds', '--banana', repo/'ui/assets/banana',
                '--systems', repo/'system/rootfs/etc/banana/systems.conf', '--roms', root/'roms',
                '--data', data, '--theme', theme, '--script', 'frame;'+commands],
                env=dict(os.environ, BANANA_ROOT=tmp, BANANA_RUN=tmp, BANANA_DS_ROOT=tmp, FOLIO_TF2=tmp,
                         BANANA_BOARD='rgds-plus', BANANA_WIFI='/bin/false'),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30)
            assert p.returncode==0 and 'view 2' not in p.stdout, p.stdout
            return p.stdout

        def shot(name):
            return (root/f'view-{name}-bot.png').read_bytes()

        home='touch 1 600 450;frame;touch 1 590 230;frame;'
        music=home+'press down;press a;frame;'
        studio=home+'press down;press right;press a;frame;'
        run(music+'shot empty;press l;press r;touch 1 320 368;shot stillEmpty;'
            'touch 1 90 448;shot back;touch 1 180 230;shot again')
        assert shot('empty')==shot('stillEmpty')
        assert shot('empty')==shot('again')!=shot('back')
        subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-f','lavfi','-i',
                        'anoisesrc=d=1:r=48000:a=0.02',tracks/'A.mp3'],check=True)
        (tracks/'B.mp3').write_bytes((tracks/'A.mp3').read_bytes())
        run(music+'shot ready;press a;shot playing;press a;shot paused;press x;shot stopped;'
            'touch 1 320 368;touch 1 490 452;shot repeat;press y;shot order;touch 1 246 448;shot stopTap;'
            'touch 1 320 368;shot playTap;touch 1 522 365;shot nextTap;touch 1 110 368;shot prevTap;'
            'press r;shot nextKey;touch 1 320 368;shot pausedB;press l;shot pausedA;'
            'touch 1 320 368;shot resume;press down;frame;touch 1 320 368;shot pauseCurrent;'
            'press up;shot pauseAfterBrowse;press b;shot musicBack;press right;shot studioFocus;'
            'press a;shot start;touch 1 328 26;shot shutdown;touch 1 505 26;shot background;'
            'press r;shot startAgain;touch 1 70 448;shot studioBack;touch 1 433 236;shot studioTap;'
            'touch 1 250 154;shot preview')
        assert len({shot(n) for n in ('ready','playing','paused','empty')})==4
        assert shot('ready')==shot('stopped')==shot('stopTap')
        assert shot('playing')==shot('order')!=shot('repeat')
        assert shot('playTap')==shot('playing')==shot('prevTap')==shot('resume')
        assert shot('nextTap')==shot('nextKey')!=shot('playing')
        assert shot('paused')==shot('pausedA')==shot('pauseAfterBrowse')!=shot('pausedB')
        assert shot('back')==shot('musicBack')!=shot('studioFocus')==shot('studioBack')
        assert shot('start')==shot('startAgain')==shot('studioTap')!=shot('preview')
        assert len({shot(n) for n in ('start','shutdown','background','ready')})==4
        assert not list(data.glob('*.sound'))
        for key in 'CDE':
            (tracks/(key+'.mp3')).write_bytes((tracks/'A.mp3').read_bytes())
        run(music+'press a;shot first;press l;shot last;press r;shot wrapped;'
            'touch 1 582 24;shot page2;touch 1 350 24;shot page1')
        assert shot('first')==shot('wrapped')==shot('page1')!=shot('last')!=shot('page2')
        (tracks/'B.mp3').write_text('invalid')
        run(studio+'press down;press a;press down;press a;press r;press down;press a;'
            'press r;frame;touch 1 250 154;frame;touch 1 555 448;press b')
        for event in ['start','stop','menu']:
            result=(data/f'folio-{event}.sound').read_bytes()
            assert result.startswith(b'A.mp3\n') and (len(result)==6)==(event=='menu')
        run(studio+'press a;press r;press a;press r;press a;press b')
        assert all(f.read_bytes()==b'\n' for f in data.glob('*.sound'))

        shelf='lib nds 0;shot library;touch 1 450 25;frame;'
        groups=data/'folio-collections.tsv'
        run(shelf+'shot lists;press a;frame;press a;press b;press b;shot cancel')
        assert shot('lists')!=shot('library') and not groups.exists()
        run(shelf+'press a;frame;touch 1 593 106;frame;touch 1 531 106;frame;touch 1 470 199;frame;'
            'touch 1 593 280;frame;touch 1 410 280;frame;touch 1 531 106;frame;touch 1 353 280;'
            'frame;touch 1 540 448;frame;press a;press down;press a;press b')
        content='C\tPokémon\nG\tAlpine.nds\nG\tBright.nds\n'
        assert groups.read_text()==content,groups.read_text()
        out=run('lib nds 0;press l;press a;press down;press a')
        assert 'press a: used, view 1' in out and 'game 1' in out, out
        run(shelf+'press a;press y;press a;press b;press b')
        assert groups.read_text()==content
        (games/'Alpine.nds').unlink()
        run(shelf+'press a;press x;press a;press b;press b')
        assert groups.read_text()=='C\tPokémon\nG\tAlpine.nds\n'
        run(shelf+'press a;press y;press down;press a;press b')
        assert groups.read_bytes()==b'' and (games/'Bright.nds').is_file()
        assert not (data/'favorites.txt').exists() or not (data/'favorites.txt').read_text().strip()
        print('PASS player transport, paused navigation, wrap, Sound Studio tile and tabs, defaults, preview, bad file, three assignments, collection edit, missing title and delete',width)
