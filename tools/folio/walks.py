"""Check bundled walks. Emit the native dispatch table and optional library checker."""
import argparse
import json
import re
import subprocess
import sys
import route_compiler
import source_tables
import quest_routes
from pathlib import Path

root = Path(__file__).resolve().parents[2]
packs = root / 'system/rootfs/usr/share/banana/companions/nds'
header = root / 'ui/src/nds/walk_index.h'
checker = root / 'tools/folio/companion-coverage.html'


def require(ok, why):
    if not ok:
        raise ValueError(str(why))


def parse(path):
    require(0 < path.stat().st_size <= 262144, path)
    lines = path.read_text('ascii').splitlines()
    codes, live = [], {}
    keys, pages, sources = set(), 0, []
    for number, line in enumerate(lines, 1):
        loc = f'{path}:{number}'
        if line.startswith('# codes '):
            require(not codes, loc)
            codes = line.split()[2:]
        elif line.startswith('# live '):
            for field in line.split()[2:]:
                code, revision = field.split('-')
                require(code in codes and int(revision) not in live.get(code,[]) and 0 <= int(revision) <= 255, loc)
                live.setdefault(code, []).append(int(revision))
        elif line.startswith('# source https://'):
            sources.append(line[9:])
        elif line and not line.startswith('#'):
            if path.suffix == '.steps':
                parts = line.split('\t')
                require(len(parts)==5, loc)
                parts[0] = parts[1]
            else:
                parts = line.split('|')
            require(len(parts) == 5 and all(t.strip() == t and 0 < len(t) <= 80
                    and t.isprintable() for t in parts), loc)
            key = parts[0]
            if key != '-':
                require(key not in keys, loc)
                keys.add(key)
            pages += 1
    require(sources and 1 <= pages <= 1024 and codes and path.stem.split("-")[0] == codes[0], path)
    require(bool(live) == bool(keys), path)
    return codes, live, pages, len(keys)


def milestones(path, live, write):
    # Compile many independent completion bits into mutually exclusive
    # rows. Select the earliest outstanding objective on the suggested
    # path without assuming that later victories imply earlier ones.
    lines = path.read_text('ascii').splitlines()
    seen = set()
    for line in lines:
        if not line.startswith('# milestones '):
            continue
        _, _, release, scene, states, mode, address, width = line.split()
        code, rev = release.split('-')
        require(re.fullmatch('[A-Z0-9]{4}',code) and int(rev) in live.get(code,[]) and
                release not in seen and rev==str(int(rev)), path)
        seen.add(release)
        require(width in ('1','2','4'), path)
        for addr in (scene,mode,address):
            require(re.fullmatch('[0-9a-fA-F]{8}',addr) and 0x02000000 <= int(addr,16)
                    <= 0x02400000-(int(width) if addr==address else 1), path)
        allowed = [int(s) for s in states.split(',')]
        require(len(set(allowed))==len(allowed) and all(0<=s<=255 for s in allowed),path)
        keys = [r.split('|')[0] for r in lines if r and r[0] not in '#-']
        require(2<=len(keys)<=15 and keys[-1]=='finish',path)
        bits = []
        for key in keys[:-1]:
            require(re.fullmatch(r'B[0-9]+',key),path)
            bit = int(key[1:])
            require(bit not in bits and bit<8*int(width) and
                    f'# progress {key}|-|-|{bit}' in lines,path)
            bits.append(bit)
        rows = [f'game {code} {rev}',f'field {scene} -1 1 255',f'field {mode} -1 1 255']
        rows.extend(f'field {address} -1 {width} {1<<b}' for b in bits)
        for state in allowed:
            for i,key in enumerate(keys):
                tests = [str(1<<b) if j<i else '0' if j==i else '*' for j,b in enumerate(bits)]
                rows.append(f'page {key} {state} 0 ' + ' '.join(tests))
        rows.extend(f'event {b} {i+2} {1<<b}' for i,b in enumerate(bits))
        data = '\n'.join(rows)+'\n'
        target = path.with_name(release+'.track')
        if write:
            target.write_text(data,encoding='ascii')
        require(target.read_text('ascii')==data, f'stale profile for {release}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--database',type=Path,help='Check stage and star evidence in a local DS metadata directory')
    parser.add_argument('--batches',nargs=2,metavar=('DAT','OUTPUT'),type=Path,
                        help='Check English bindings and audit the whole database in a new folder')
    args = parser.parse_args()
    if args.batches:
        dat,folder = args.batches
        require(args.database and not folder.exists(),'supply --database and a new output directory')
        route_compiler.check_editions(dat)
    owners = route_compiler.build(packs,header.with_name('route_layouts.inc'),args.write,args.database)
    quest_routes.compile_all(route_compiler.ROUTES,packs,args.write)
    source_tables.compile_all(route_compiler.ROUTES,packs,args.write,args.database)
    rows, html, total, signals = [], {}, 0, 0
    for path in sorted([*packs.glob('*.walk'), packs/'ASMP-0.steps']):
        codes, live, pages, keys = parse(path)
        milestones(path, live, args.write)
        total += pages
        signals += keys
        for code in codes:
            require(re.fullmatch('[A-Z0-9]{4}',code) and code not in html, code)
            revision = live.get(code, [])
            revs = ",".join(map(str, revision))
            rows.append(f'    {{"{code}","{path.name}",",{revs},"}},')
            html[code] = [revision, pages]
    require(rows, 'empty catalogue')
    body = """// Generated by tools/folio/walks.py --write
#pragma once
#include <string>
namespace banana::nds::walk {
struct Entry { const char *code, *file; const char *versions; };
inline bool supports(const Entry& e,int rev) {
    return std::string(e.versions).find(","+std::to_string(rev)+",")!=std::string::npos;
}
inline constexpr Entry catalog[] = {
""" + '\n'.join(rows) + '\n};\n}\n'
    js = 'const walks=' + json.dumps(html, separators=(',', ':')) + ';'
    before = checker.read_text()
    after, count = re.subn('^const walks=.*;$', js, before, flags=re.M)
    require(count == 1, checker)
    if args.write:
        header.write_text(body)
        checker.write_text(after)
    require(header.read_text() == body and checker.read_text() == after, 'run walks.py --write')
    if args.batches:
        subprocess.run([sys.executable,root/'tools/folio/english-batches.py',dat,folder],check=True)
        route_compiler.audit(folder/'english.csv',args.database,folder/'sources.csv',owners)
        source_tables.survey(folder/"sources.csv",args.database,folder/"candidates.jsonl")
    print(f'PASS {total} pages, {signals} location keys, {len(rows)} release codes')


if __name__ == '__main__':
    main()
