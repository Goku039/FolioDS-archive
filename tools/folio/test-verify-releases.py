"""Synthetic coverage tests. The fixture below is not gameplay evidence."""
from pathlib import Path
import json
import sys
import tempfile

from verify_releases import verify


def record(folder,noise,fault=None):
    folder.mkdir(parents=True,exist_ok=True)
    data = dict(code='TEST',revision=0,mode='state',train={'a':[]},check={'b':[]},
                pages={'A':'First','B':'Last'})
    for i,label in enumerate(('A','B','A','B','B','A',None)):
        if label is None and fault=='absent':
            continue
        name = f'{i}.ram'
        with (folder/name).open('wb') as f:
            f.truncate(4<<20)
            f.write(bytes([i,noise]))
            f.seek(0x3ffe0c)
            f.write(b'TEST')
            f.seek(36)
            f.write(bytes([1 if label=='A' else 2 if label else int(fault=='menu')]))
        (data['check']['b'] if i>=4 else data['train']['a']).append([label,name])
    (folder/'samples.json').write_text(json.dumps(data))
    (folder/'samples.steps.json').write_text(json.dumps(
        {'A':{'next':'Go'},'B':{'next':'Wrong' if fault=='text' else 'Stop'}}))


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    pages = root/'TEST.walk'
    pages.write_text('# codes TEST\n# live TEST-0\nA|First|Go|a|b\nB|Last|Stop|b|c\n')
    track = root/'TEST-0.track'
    track.write_text('game TEST 0\nfield 02000024 -1 1 255\npage A 1\npage B 2\n')
    def run():
        return verify('TEST-0',root,root,Path(sys.argv[1]))
    assert run()==['no captures']*2
    record(root/'BananaDS/TEST-0',1)
    folder = root/'SuperDrastic/TEST-0'
    record(folder,1)
    assert run()==['passed','rejected']
    for fault in ('menu','absent','text'):
        record(folder,2,fault)
        assert run()==['passed','rejected'],fault
    record(folder,2)
    assert run()==['passed']*2
    with track.open('a') as out:
        out.write('page C 3\n')
    with pages.open('a') as out:
        out.write('C|Extra|a|b|c\n')
    assert run()==['partial 2/3']*2
print('PASS dual replay checks, negative controls, duplicate data, wrong step and incomplete coverage')
