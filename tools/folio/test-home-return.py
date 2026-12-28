"""Exercise both panels before asynchronous Home images can be reloaded."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parents[2]
ui = repo / 'ui'
binary = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ui/'banana-ui'

with tempfile.TemporaryDirectory(prefix='folio-return-') as tmp:
    root = Path(tmp)
    for sub in ('roms/nds', 'data', 'run'):
        (root/sub).mkdir(parents=True)
    for i in range(20):
        (root/'roms/nds'/f'Trial{i:02}.nds').write_bytes(bytes(512))
    for name, color in [('clock','123456'),('tiles','ab23cd'),('game','4d952a')]:
        subprocess.run(['convert','-size','16x16','xc:#'+color,'PNG24:'+str(root/(name+'.png'))],check=True)
    def panel(name):
        return [dict(x=0,y=0,w=640,h=480,src=name+'.png',fit='fill')]
    # Different pictures at each cursor position exercise the real 160-entry
    # eviction threshold. No private theme files or game artwork are needed.
    cards=[]
    for i in range(20):
        group=[]
        for j in range(16):
            name=f'picture-{i}-{j}.png'
            (root/name).write_bytes((root/'game.png').read_bytes())
            group.append(dict(x=20*j,y=50,w=16,h=16,src=name,fit='fill'))
        cards.append(dict(x=0,y=0,w=640,h=480,visible=f'=cursor=={i}',children=group))
    theme=dict(name='Return', base='light',folioDS=True,
               input=dict(library=dict(b='back',left='prev',right='next')),
               screens=dict(home=dict(top=panel('clock'),bottom=panel('tiles')),
                            library=dict(top=cards,bottom=panel('game'))))
    (root/'test.json').write_text(json.dumps(theme))
    env=dict(os.environ,BANANA_BOARD='rgds-plus',BANANA_ROOT=tmp,BANANA_DS_ROOT=tmp,
             BANANA_RUN=str(root/'run'), BANANA_WIFI='/bin/false')
    def capture(name, side):
        return (root/f'v-{name}-{side}.png').read_bytes()
    for w in (640,1024):
        script=['home 0','shot ref']
        for i,seq in enumerate(['bench 15 1 right','bench 17 1 right;bench 4 1 left','bench 18 1 right']):
            script+=['lib nds 0',seq,f'snap library{i}','press b']
            for frame in range(4):
                script += [f'snap home{i}-{frame}', 'wait 17']
        result=subprocess.run([binary,'--headless',root/'v-','--size',f'{w}x{w*3//4}',
                '--assets',ui/'assets/rnds','--banana',ui/'assets/banana',
                '--systems',repo/'system/rootfs/etc/banana/systems.conf','--roms',root/'roms',
                '--data',root/'data','--theme',root/'test.json','--script',';'.join(script)],
                env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
        assert result.returncode==0,result.stdout
        # Guard against a false pass if the launcher stays on Home, or
        # bench stops moving the cursor and never creates cache pressure.
        for i, cursor in enumerate((15, 13, 18)):
            assert f'game {cursor}\n' in result.stdout, result.stdout
            rgb=subprocess.check_output(['convert',root/f'v-library{i}-bot.png','-crop','1x1+80+80','-depth','8','rgb:-'])
            assert rgb.hex()=='4d952a',(i,rgb.hex(),result.stdout)
        bad=[]
        for side,colour in [('top','123456'),('bot','ab23cd')]:
            rgb=subprocess.check_output(['convert',root/f'v-ref-{side}.png','-crop','1x1+80+80','-depth','8','rgb:-'])
            assert rgb.hex()==colour,(rgb.hex(),result.stdout)
            for i in range(3):
                for frame in range(4):
                    if capture(f'home{i}-{frame}',side)!=capture('ref',side):
                        bad.append((side,i,frame))
        assert not bad,(w,bad,result.stdout)
        print('PASS Home after scroll, reversal and eviction, 24 panel frames',w)
