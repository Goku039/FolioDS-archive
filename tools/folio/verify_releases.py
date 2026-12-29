"""Run both emulators' offline evidence through the native reader. No sample generation."""
import argparse
from collections import Counter
from contextlib import ExitStack
import csv
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys

from walks import packs

HERE = Path(__file__).resolve().parent
lab = runpy.run_path(str(HERE/'progress-lab.py'))
ENGINES = ('BananaDS','SuperDrastic')


def expected(pages, version):
    code = version[:4]
    books = []
    for walk in pages.glob('*.walk'):
        lines = walk.read_text('ascii').splitlines()
        if any(l.startswith('# live ') and version in l.split()[2:] for l in lines):
            books.append(lines)
    if len(books)!=1 or not any(l.startswith('# codes ') and code in l.split()[2:] for l in books[0]):
        raise ValueError('missing or conflicting book')
    goals = {}
    for line in books[0]:
        if line and line[0] not in '#-':
            key,heading,*_ = line.split('|')
            if heading in goals or key in goals.values():
                raise ValueError('ambiguous goal or heading')
            goals[heading] = key
    if not goals:
        raise ValueError('no keyed goals')
    return set(goals)


def inspect(path, version, previous, profiles, reader):
    # Training and holdout headings must be explicit. No expected page
    # text is generated from the track, the guide or the emulator reply.
    with ExitStack() as stack:
        game,_,_,train,check,_,headings = lab['load'](path,stack)
        if game!=version or not isinstance(headings,dict):
            raise ValueError('wrong edition or missing expectations')
        if not any(label is None for label,_ in check):
            raise ValueError('missing negative control')
        if len(set(headings.values()))!=len(headings):
            raise ValueError('duplicate heading')
        digests = {hashlib.sha256(ram).digest() for _,ram in train+check}
        if digests & previous:
            raise ValueError('reused sample across datasets')
    args = [sys.executable,HERE/'progress-lab.py','--profiles',profiles,'--replay-route',reader,path]
    result = subprocess.run(args,capture_output=True,text=True,timeout=120)
    report = json.loads(result.stdout)
    if (result.returncode or report.get('status')!='replay_pass' or report.get('game')!=version
            or report.get('source') not in ('native puzzle index','existing route')
            or report.get('negatives',0)<1):
        raise ValueError('replay failed')
    previous.update(digests)
    return set(headings.values())


def verify(version, sessions, profiles, reader):
    seen = set()
    results = []
    try:
        goals = expected(profiles,version)
    except (OSError,ValueError):
        return ['no unique route']*2
    for engine in ENGINES:
        folder = sessions/engine/version
        candidates = sorted(folder.glob('*/samples.json'))
        if (folder/'samples.json').is_file():
            candidates.append(folder/'samples.json')
        if not candidates:
            results.append('no captures')
            continue
        try:
            covered = set()
            for path in candidates:
                covered.update(inspect(path,version,seen,profiles,reader))
            if not covered<=goals:
                raise ValueError('unknown heading')
            results.append('passed' if covered==goals else f'partial {len(covered)}/{len(goals)}')
        except (OSError,ValueError,TypeError,KeyError,subprocess.TimeoutExpired):
            results.append('rejected')
    return results


def audit(inventory,sessions,profiles,reader,output):
    count = Counter()
    with inventory.open(encoding='utf-8-sig') as src,output.open('x',encoding='utf-8-sig',newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['Batch','Code','Revision',*ENGINES,'Replay result'])
        for row in csv.DictReader(src):
            for rev in row['Reader revisions'].split() or ['']:
                if not rev:
                    results = ['']*2
                    status = 'no declared reader revision'
                elif rev=='dynamic' or row['Code'] in ('YKWE','YKWP','ASMP'):
                    results = ['']*2
                    status = 'separate native test required'
                else:
                    version = row['Code']+'-'+rev
                    results = verify(version,sessions,profiles,reader)
                    status = 'both replays passed' if results==['passed']*2 else 'unverified'
                writer.writerow([row['Batch'],row['Code'],rev,*results,status])
                count[status] += 1
    print(dict(count))
    return 0 if count and set(count)=={'both replays passed'} else 1


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('inventory','sessions','reader','output'):
        p.add_argument(arg,type=Path)
    p.add_argument('--profiles',type=Path,default=packs)
    a = p.parse_args()
    if not a.sessions.is_dir() or not a.reader.is_file():
        p.error('provide the capture root and compiled reader')
    sys.exit(audit(a.inventory,a.sessions,a.profiles,a.reader,a.output))
