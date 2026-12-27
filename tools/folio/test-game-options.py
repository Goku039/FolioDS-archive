"""Headless RG DS Plus game menu tests. All files are disposable fixtures."""
import os, sys, subprocess, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[2]
binary = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'ui/banana-ui'
with tempfile.TemporaryDirectory() as folder:
    test = Path(folder)
    data = test/'data'
    data.mkdir()
    game = test/'roms/nds/Trial.nds'
    game.parent.mkdir(parents=True)
    theme=test/'folio.json'
    theme.write_text('{"name":"Folio Test","folioDS":true,"base":"light","accent":"#58798f"}')
    def menu(keys,tiles=False):
        game.write_bytes(bytes(4096))
        subprocess.run([binary,'--headless',str(test/'run-'),'--size','1024x768','--assets',root/'ui/assets/rnds',
            '--systems',root/'system/rootfs/etc/banana/systems.conf','--roms',test/'roms','--data',data,
            *(['--theme',theme] if tiles else []),'--script','lib nds 0; press x; '+keys],env={**os.environ,'BANANA_BOARD':'rgds-plus'},check=True)
    def config(key):
        return data/('nds-per-game-'+key+'.conf')
    config('cpu').write_text('Trial.nds = future\nOther.nds = 133\n')
    menu('press down; '+'press right; '*6+'press b')
    assert config('shader').read_text()=='Trial.nds = ds-grid-color\n'
    kept=config('cpu').read_text()=='Trial.nds = future\nOther.nds = 133\n'
    print('Other per-game choices preserved:',kept)
    menu('press up; press a; touch 1 140 292; touch 1 140 356; press a')
    safe=game.exists()
    print('Changing focus by touch canceled deletion:',safe)
    menu('press up; press a; press start; press a')
    start=game.exists()
    print('Start canceled deletion:',start)
    menu('press down; press down; press left; press b')
    assert not config('res').exists()
    menu('press down; press down; press right; press down; press right; press down; press right; press down; press right; press down; press right; press b')
    for key,value in [('res','1'),('3d','1'),('mic','low'),('timing','accurate'),('cpu','67')]:
        assert 'Trial.nds = '+value+'\n' in config(key).read_text()
    assert 'Other.nds = 133\n' in config('cpu').read_text()
    assert safe and start and kept
    print('PASS game options, 4x cancel, independent writes and delete confirmation')

    # Open the Folio grid against the same ROM and the existing shader.
    menu('press right; press a; press right; press b; press b',True)
    assert config('shader').read_text()=='Trial.nds = ds-grid-color\n'
    menu('press right; press a; press l; press a; press b',True)
    assert not config('shader').exists()
    menu('touch 1 460 130; press r; press a; press b',True)
    assert config('shader').read_text()=='Trial.nds = ds-grid-color\n'
    menu('press down; press a; press r; press a; press b; press b',True)
    assert config('res').read_text()=='Trial.nds = 1\n'
    extras='press r; press r; '
    menu(extras+'press a; press right; press a; press b',True)
    assert config('companion').read_text()=='Trial.nds = all\n'
    menu(extras+'press a; press right; press a; press b',True)
    assert config('companion').read_text()=='Trial.nds = off\n'
    menu(extras+'press a; press up; press a; press b',True)
    assert not config('companion').exists()
    menu(extras+'press down; press a; press a; press b; press a; press b',True)
    assert game.exists()
    print('PASS Folio tile navigation, touch, shader cancel and commit, heat prompt, delete cancel and companion overrides')
    # Each engine uses its existing settings files. Check the actual values
    # after selecting the second option on the Folio grid.
    menu('press a; press down; press a; press b',True)
    assert (data/'nds-per-game.conf').read_text()=='Trial.nds = bananads\n'
    for move, option, expected in [
        ('down','res','2'),('down; press right','3d','0'),
        ('down; press down','mic','medium'),('down; press down; press right','timing','fast'),
        ('r','cpu','133')]:
        menu('press '+move+'; press a; press right; press a; press b',True)
        assert 'Trial.nds = '+expected+'\n' in config(option).read_text(), (option,config(option).read_text())
    (data/'shaders').mkdir(exist_ok=True)
    (data/'shaders/Travel.frag').write_text('// filename fixture')
    menu('press right; press a; '+'press r; '*5+'press a; press b',True)
    assert config('shader').read_text()=='Trial.nds = Travel\n'
    assert 'Other.nds = 133\n' in config('cpu').read_text()
    print('PASS native tile writes for both emulators and card shader')
