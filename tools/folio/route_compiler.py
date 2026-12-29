"""Compile reviewed offline route facts and read-only edition layouts in bulk."""
from collections import defaultdict
import csv
import json
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
ROUTES = HERE / "routes"
DB = 'https://github.com/libretro/libretro-database/tree/12c21cf79f1e/cht/Nintendo%20-%20Nintendo%20DS'
STAMP = '# Generated from tools/folio/routes by walks.py'
STAGES = [f'{world}-{level}' for world in range(1,6)
          for level in [*range(1,9),'Secret','Extra']]


def require(ok, why):
    if not ok:
        raise ValueError(str(why))


def verify_table(kind, address, text):
    """Compare only documented data shapes. Never evaluate instructions."""
    if kind == 'Scores':
        pairs = re.findall(r'^cheat(\d+)_desc = "World (\S+) (No|Perfect) Score"\n'
                           r'cheat\1_code = "2([\dA-F]{7})\+([\dA-F]{8})"$',text,re.M)
        expected = [(stage,label,address+i,value) for i,stage in enumerate(STAGES)
                    for label,value in [('No',1),('Perfect',101)]]
        actual = [(stage,label,int(a,16),int(v,16)) for _,stage,label,a,v in pairs]
        require(sorted(actual)==sorted(expected),'score endpoints differ')
    elif kind == 'Zones':
        for hero,offset in [('Sonic',0),('Blaze',88)]:
            start = text.partition(hero+' - Zone/Act Score Codes"')[2]
            section = start.partition('_desc = "Blaze Codes"')[0]
            pairs = re.findall(r'^cheat(\d+)_desc = "Max/Infinite Score - Zone (\d) - (Act [12]|VS Boss)"\n'
                               r'cheat\1_code = "([\dA-F]{8})\+000F423F"$',section,re.M)
            expected = [(str(i//3+1),('Act 1','Act 2','VS Boss')[i%3],address+offset+4*i)
                        for i in range(21)]
            require([(w,k,int(a,16)) for _,w,k,a in pairs]==expected,'zone table differs')
    elif kind == 'Stars':
        section = text.partition('Save Slot 1 - Mission Star Codes"')[2].partition('Save Slot 2')[0]
        for stars,mask,count,base in [(5,'1F',3,address),(6,'3F',7,address-16)]:
            pattern = (rf'^cheat(\d+)_desc = "{stars}-Stars for All Characters"\n'
                       rf'cheat\1_code = "D5000000\+{mask*4}\+C0000000\+{count:08X}'
                       rf'\+D6000000\+{base:08X}\+D2000000\+00000000"$')
            require(len(re.findall(pattern,section,re.M))==1,'star endpoints differ')
    else:
        raise ValueError(kind)


def discover(text):
    """Extract a candidate base from a label and validate the entire table."""
    anchors = {
        'Scores': r'World 1-1 No Score"\ncheat\d+_code = "2([\dA-F]{7})\+',
        'Zones': r'Max/Infinite Score - Zone 1 - Act 1"\ncheat\d+_code = "([\dA-F]{8})\+',
        'Stars': r'5-Stars for All Characters"\ncheat\d+_code = "D5000000\+1F1F1F1F\+C0000000\+00000003\+D6000000\+([\dA-F]{8})\+',
    }
    for kind,pattern in anchors.items():
        match = re.search(pattern,text)
        if match:
            address = int(match[1],16)
            try:
                verify_table(kind,address,text)
            except ValueError:
                continue
            yield kind,address


def compile_route(text, layouts):
    lines = text.splitlines()
    require(lines and lines[0].startswith('# codes '),'missing route header')
    codes = lines[0].split()[2:]
    require(codes and all(re.fullmatch('[A-Z0-9]{4}',c) for c in codes),codes)
    versions = [v for v in layouts if v[:4] in codes]
    kinds = {layouts[v][0] for v in versions}
    require(len(kinds)<=1,codes)
    out = [lines[0],STAMP]
    if versions:
        out += ['# live '+' '.join(versions),'# source '+DB]
    stages, athletes, phases, circuits = [], set(), set(), set()
    sources = pages = 0

    def page(key,*fields):
        nonlocal pages
        require(len(fields)==4 and all(0<len(s)<=80 and s.strip()==s and
                s.isascii() and s.isprintable() for s in fields),fields)
        out.append('|'.join((key,*fields)))
        pages += 1

    for line in lines[1:]:
        if line.startswith('# source https://'):
            require(line.isascii() and line.isprintable() and len(line.split())==3,line)
            sources += 1
            out.append(line)
            continue
        action,*items = line.split('|')
        if action == 'page':
            page('-',*items)
        elif action == 'stage':
            require(not kinds or kinds=={"Scores"},line)
            label,title,*instructions = items
            n = len(stages)
            stages.append(label)
            if versions:
                out.append(f'# progress S{n}|-|-|{n}')
            page(f'S{n}' if versions else '-',label+' / '+title,*instructions)
        elif action == 'zone':
            name,first,second,boss,opening,finish = items
            require(name not in stages and kinds=={'Zones'},line)
            prefix = str(len(stages)+1)
            for j,(title,tip,next_step) in enumerate([
                    (name+' / Act 1',first,'Clear the goal and select Act 2.'),
                    (name+' / Act 2',second,'Prepare for '+boss+'.'),
                    (boss,opening,finish)]):
                i = len(stages)*3+j
                out.append(f'# progress Z{i}|-|-|{i}')
                if j==0:
                    page(f'Z{i}',title,'Enter '+name+' as Sonic.',tip,next_step)
                elif j==1:
                    page(f'Z{i}',title,'Take the second route through '+name+'.',tip,next_step)
                else:
                    page(f'Z{i}',title,'Choose the boss of Zone '+prefix+'.',tip,next_step)
            stages.append(name)
        elif action == 'missions':
            name,*targets = items
            require(name not in athletes and len(targets)==6,line)
            athletes.add(name)
            page('-',name+' / 1-3',*targets[:3])
            page('-',name+' / 4-5 and final',*targets[3:])
        elif action == 'circuit':
            name,*events = items
            require(name not in circuits and 3<=len(events)<=5,line)
            circuits.add(name)
            page('-',name,'Start with '+events[0]+'.','Next: '+', then '.join(events[1:-1])+'.',
                 'Finish with '+events[-1]+'. Check the standings.')
        elif action in ('phase','end'):
            key = items.pop(0) if action=='phase' else 'Index'
            require(key not in phases and key in ('Base','Final','End','Index','Blaze'),line)
            phases.add(key)
            page(key if versions else '-',*items)
        else:
            raise ValueError(line)
    if kinds == {'Scores'}:
        require(stages==STAGES and phases=={'Index'},codes)
    if kinds == {'Zones'}:
        require(len(stages)==7 and phases=={'Index','Blaze'},codes)
    if kinds == {'Stars'}:
        require(len(athletes)==16 and len(circuits)==16 and phases=={'Base','Final','End'} and not stages,codes)
    data = '\n'.join(out)+'\n'
    require(sources and 0<pages<=1024 and len(data)<=262144,codes)
    return codes,data


def build(packs, header, write=False, database=None):
    layouts, results, owners = {}, {}, {}
    entries = ['// Generated from tools/folio/routes/readers.txt by walks.py']
    for line in (ROUTES/'readers.txt').read_text('ascii').splitlines():
        kind,version,base,name = line.split('|')
        require(re.fullmatch(r'[A-Z0-9]{4}-(0|[1-9]\d{0,2})',version) and version not in layouts,version)
        code,rev = version.split('-')
        count = {'Scores':50,'Stars':16,'Zones':172}[kind]
        address = int(base,16)
        require(int(rev)<256 and 0x02000000<=address<=0x02400000-count,line)
        if database:
            require(Path(name).name==name,name)
            detected = list(discover((database/(name+'.cht')).read_text('utf8')))
            require(detected==[(kind,address)],f'{version} does not match source table')
        layouts[version] = kind,address
        entries.append(f'    {{"{code}",0x{address:08x},{count},1,0,Kind::{kind},{rev}}},')
    for src in sorted(ROUTES.glob('*.route')):
        codes,data = compile_route(src.read_text('ascii'),layouts)
        require(src.stem==codes[0],src)
        for code in codes:
            require(code not in owners,code)
            owners[code] = src.name
        results[packs/(src.stem+'.walk')] = data
    require(all(v[:4] in owners for v in layouts),'orphan reader')
    for path in packs.glob('*.walk'):
        text = path.read_text('ascii')
        if STAMP in text:
            require(path in results,path)
        else:
            require(path not in results and not set(owners).intersection(
                re.search(r'^# codes (.+)$',text,re.M)[1].split()),path)
    results[header] = '\n'.join(entries)+'\n'
    for path,data in results.items():
        if write:
            path.write_text(data,'ascii')
        require(path.read_text('ascii')==data,f'stale {path}, run walks.py --write')
    return owners


def normalized(name):
    # Names are leads only. Preserve region and revision, even on punctuation matches.
    return re.sub('[^a-z0-9]','',re.sub(r'\(En(?:,[A-Za-z]+)*\)','',name).lower())


def check_editions(dat):
    """Require every binding to identify the exact English DAT record."""
    planner = runpy.run_path(str(HERE/'english-batches.py'))
    records,_ = planner['inventory'](dat.read_text(encoding='utf-8-sig'))
    bindings = (ROUTES/"readers.txt").read_text("ascii").splitlines()
    bindings.extend("|".join(("inferred",entry["version"],"-",entry["record"]))
                    for entry in json.loads((ROUTES/"tables.json").read_text()))
    for line in bindings:
        _,version,_,name = line.split('|')
        code,revision = version.split('-')
        matches = [record for _,record,status in records.get(code,[])
                   if status in ('curated','listed') and normalized(record)==normalized(name)]
        require(len(matches)==1,version+' edition missing or ambiguous')
        rev = re.search(r'\(Rev (\d+)\)',matches[0])
        require((rev[1] if rev else '0')==revision,version+' revision mismatch')


def audit(inventory, database, output, owners):
    names = defaultdict(list)
    indexed = {}
    for path in database.glob('*.cht'):
        names[normalized(path.stem)].append(path)
        text = path.read_text(errors='replace')
        hits = len(re.findall(r'(?im)^cheat\d+_desc = ".*?\b(?:world|mission|stage|chapter|'
                              r'puzzle|event|level|case|act)\s*#?\d+',text))
        indexed[path] = hits,list(discover(text))
    require(names,'no source files')
    with inventory.open(encoding='utf-8-sig') as source, output.open('x',encoding='utf-8-sig',newline='') as dest:
        writer = csv.writer(dest)
        writer.writerow(['Batch','Code','Title','Guide','Reader revisions','Database name leads',
                         'Stage/mission label hits','Recognized tables','Disposition'])
        for row in csv.DictReader(source):
            c = row['Code']
            paths = {p for record in row['Records'].split(' / ') for p in names[normalized(record)]}
            hits = sum(indexed[p][0] for p in paths)
            tables = [kind for p in paths for kind,base in indexed[p][1]]
            if c in owners:
                status = 'Compiled '+owners[c]
            elif row['Guide'] not in ('missing','starter'):
                status = 'Existing guide or reader retained'
            elif tables:
                status = 'Table candidate only. Need reviewed route and release binding'
            elif hits:
                status = 'Check labels against objectives, edition and state semantics'
            elif paths:
                status = 'Name lead only. Need route facts and reader evidence'
            else:
                status = 'No database name match. Need separate sources'
            writer.writerow([row[k] for k in ['Batch','Code','Title','Guide','Reader revisions']]+
                            [' / '.join(sorted(p.stem for p in paths)),hits,' '.join(sorted(tables)),status])
