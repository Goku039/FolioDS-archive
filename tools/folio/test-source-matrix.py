"""Check each bound table through the actual reader using synthetic wire replies."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys

from walks import packs, route_compiler


def cases(item):
    table = item['table']
    addresses,labels = table['addresses'],table['labels']
    mapping = item['mapping']
    if item.get('policy')=='chapter-unlocks':
        # Exhaustively check every bit pattern against the number of leading
        # unlocked chapters. Empty data and holes cannot indicate a chapter.
        n = len(addresses)
        for flags in product(range(2),repeat=n):
            i = sum(flags)
            yield mapping[labels[i-1]] if i and all(flags[:i]) else '-',flags
        for i in range(n):
            for invalid in (2,128,255):
                yield '-',[1]*i+[invalid]+[0]*(n-i-1)
    else:
        by_value = {v:mapping[label] or '-' for v,label in zip(table['values'],labels,strict=True)}
        width = table['width']
        values = set(range(256)) | set(by_value)
        for v in by_value:
            # Detect a wrong mask or truncated high bytes even for compact enums.
            for bit in range(8*width):
                values.add(v^(1<<bit))
        values.add((1<<(8*width))-1)
        for v in sorted(values):
            yield by_value.get(v,'-'),[v]*len(addresses)
        if len(addresses)==2:
            for v,w in product(by_value,values):
                if v!=w:
                    yield '-',[v,w]
                    yield '-',[w,v]


def verify(binary, item):
    version = item['version']
    code,rev = version.split('-')
    walk, = [p for p in packs.glob('*.walk') if any(
        l.startswith('# live ') and version in l.split()[2:] for l in p.read_text().splitlines())]
    table = item['table']
    addresses = table['addresses']
    lines = [' '.join(map(str,[code,rev,len(addresses),table['width'],*addresses]))]
    for key,values in cases(item):
        fields = ' '.join(map(str,values))
        lines.append(f'{key} {code} {rev} {fields}')
        if key!='-':
            lines.extend([f'- {code} {(int(rev)+1)%256} {fields}',f'- ???? {rev} {fields}'])
    result = subprocess.run([binary,walk,packs/(version+'.track')],text=True,
                            input='\n'.join(lines)+'\n',capture_output=True,timeout=60)
    if result.returncode or result.stdout.strip()!=str(len(lines)-1):
        raise ValueError(f'{version} reader failed ({result.returncode})')
    print('PASS synthetic',version,len(lines)-1,'samples')
    return len(lines)-1


if __name__=='__main__':
    data = json.loads((route_compiler.ROUTES/'tables.json').read_text())
    print('PASS',sum(verify(Path(sys.argv[1]).resolve(),item) for item in data),'synthetic samples')
