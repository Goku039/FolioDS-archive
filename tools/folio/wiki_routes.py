"""Build review copies of offline Guide books from ordered StrategyWiki revisions."""
import argparse
import html
import json
from pathlib import Path
import re
import textwrap
import unicodedata

LICENSE = 'https://creativecommons.org/licenses/by-sa/4.0/'
REV = 'https://strategywiki.org/w/index.php?oldid='


def ds_text(text):
    # Resolve the DS alternative before plain() drops presentation templates.
    text = re.sub(r'{{ct/[ie]\|([^{}|]+)}}',r'\1',text)
    text = re.sub(r'{{(?:ds|snes|psx)\|([^{}|]+)}}',r'\1',text)
    text = text.replace('{{plus}}','+')
    text = re.sub(r'{{ctcontrol\s*\|[^{}|]*\|([^{}|]+)}}',r'\1',text)
    text = re.sub(r'{{control\|[^{}|]*\|[^{}|]*\|([^{}|]+)(?:\|[^{}|]*)?}}',r'\1',text)
    text = re.sub(r'(?m)^-{4,}\s*$','',text)
    text = re.sub(r'\[\[(?:Image|File):[^\[\]]+\]\]', '', text)
    # Main strategy lives inside the boss infobox for Chrono Trigger.
    def boss(m):
        body = m[1]
        title = re.search(r'(?m)^\|dsname=(.+)$',body) or re.search(r'(?m)^\|name=(.+)$',body)
        if not title or '|text=' not in body:
            raise ValueError('incomplete boss strategy')
        return '\n=== '+title[1].strip()+' ===\n'+body.split('|text=',1)[1].strip()+'\n'
    text = re.sub(r'(?ms)^{{Chrono Trigger/Boss\s*(.*?)^}}',boss,text)
    return text.replace('clos[ing]','closing')


def plain(text):
    text = html.unescape(text).replace(chr(127),'').replace('Βlow','Blow')
    text = text.translate(str.maketrans({'’':"'",'‘':"'",'“':'"','”':'"','–':'-','—':'-', '…':'...'}))
    text = unicodedata.normalize('NFKD',text).encode('ascii','ignore').decode()
    text = re.sub(r'<!--.*?-->|<blockquote>.*?</blockquote>|\{\|.*?\|\}', '', text, flags=re.S)
    text = re.sub(r'\{\{ds\|(?:Neutral\|)?(\w+)\}\}',r'\1',text,flags=re.I)
    for _ in range(10):
        text,n = re.subn(r'\{\{[^{}]*\}\}','',text)
        if not n:
            break
    text = re.sub(r'(?im)^\s*\[\[(?:Image|File|Category):.*$','',text)
    text = re.sub(r'\[\[([^\[\]\n]+)\]\]',lambda m:m[1].split('|')[-1].split('/')[-1],text)
    return re.sub(r'<[^>\n]+>',' ',text)


def sections(body, chapter):
    name,skip,lines,quiz = chapter,0,[],0
    choices = {}
    for raw in plain(body).splitlines():
        line = raw.strip().lstrip(':*# ').strip()
        if line.startswith(('Ashley:', 'Bill:', 'In the table below,')):
            continue
        choice = re.fullmatch(r'([A-Z]) - (.+)',line)
        if choice and 'Quiz' in name:
            choices[choice[1]] = choice[2]
            continue
        if not line or (line.startswith(("''",'"...')) and not line.startswith("'''")):
            continue
        line = line.replace("'''","").replace("''","")
        title = re.fullmatch(r'(={2,})\s*(.*?)\s*\1',line)
        if title:
            if lines:
                yield name,' '.join(lines)
            name,lines,quiz = title[2],[],0
            if not skip or len(title[1])<=skip:
                skip = len(title[1]) if re.search(r'\bNES\b',name) else 0
            continue
        if skip or re.match(r'^(Question\s*#?\d+|Difficulty Rating|\[https?://)',line,re.I):
            continue
        if re.match(r'^Answer\s*=',line):
            quiz += 1
            answer = line.split('=',1)[1].strip()
            line = f'Q{quiz}. '+choices.get(answer,answer)
            choices.clear()
        if re.search(r'[{}\[\]|]|https?://',line):
            raise ValueError('unresolved markup '+line[:100])
        line = ' '.join(line.split())
        if line:
            lines.append(line if line[-1] in '.!?:;"' else line+'.')
    if lines:
        yield name,' '.join(lines)


def screens(text, width_limit=76):
    """End at a sentence boundary where possible. Never drop the end of a chapter."""
    words = text.split()
    start = 0
    while start<len(words):
        end = start
        for _ in range(3):
            length = -1
            while end<len(words) and length+1+len(words[end])<=width_limit:
                length += 1+len(words[end])
                end += 1
        if end-start<3:
            raise ValueError('unwrappable passage '+text[:60])
        if end<len(words):
            for i in range(min(end,len(words)-3),start+(end-start)//2,-1):
                if words[i-1].endswith(('.','!','?')):
                    end = i
                    break
            end = min(end,len(words)-3)
        chunk = ' '.join(words[start:end])
        for width in range(max(1,len(chunk)//3),width_limit+1):
            parts = textwrap.wrap(chunk,width,break_long_words=False,break_on_hyphens=False)
            if len(parts)==3 and max(map(len,parts))<=width_limit:
                break
        else:
            parts = textwrap.wrap(chunk,width_limit,break_long_words=False,break_on_hyphens=False)
            if max(map(len,parts))>width_limit:
                raise ValueError('long token')
            while len(parts)<3:
                i = max(range(len(parts)),key=lambda j:len(parts[j].split()))
                a = parts[i].split()
                parts[i:i+1] = [' '.join(a[:len(a)//2]),' '.join(a[len(a)//2:])]
        if ' '.join(parts)!=chunk or not all(parts):
            raise ValueError('unsafe split')
        yield parts
        start = end


def book(spec, revisions):
    codes = spec['codes']
    if not codes or not all(re.fullmatch('[A-Z0-9]{4}',c) for c in codes):
        raise ValueError('bad code')
    rows = ['# codes '+' '.join(codes),'# prose','# source '+LICENSE]
    if spec.get('live'):
        rows.append('# selection')
        rows.append('# live '+' '.join(spec['live']))
    rows.extend('# source '+x for x in spec.get('sources',[]))
    rows.append('-|Guide / '+spec['scope']+'|'+spec['first']+
                '|Abridged from StrategyWiki contributors. CC BY-SA 4.0.|'+LICENSE)
    for chapter in spec['chapters']:
        rev = chapter['revision']
        page = revisions[rev]
        if page['title']!=spec['title']+'/'+chapter['name'] or page['revisions'][0]['revid']!=rev:
            raise ValueError('wrong source revision')
        rows.append('# source '+REV+str(rev))
        body = page['revisions'][0]['slots']['main']['*']
        if spec['title'] in ('Chrono Trigger','Dragon Quest VI: Realms of Revelation'):
            body = ds_text(body)
        key = chapter.get('key','-')
        prefix = chapter.get('short',chapter['name'])
        groups = list(sections(body,prefix))
        if not groups:
            raise ValueError('empty chapter '+prefix)
        for name,text in groups:
            title = name if name==prefix else prefix+' / '+name
            if spec['title']=='Dragon Quest VI: Realms of Revelation' and re.search(r'(?i)SNES (players )?only',name):
                continue
            if chapter['name']=='Epilogue' and text=='Leave.':
                text = 'Leave '+name+' to continue.'
            if len(text.split())<3:
                raise ValueError('short section '+title)
            pages = list(screens(text,80 if spec['title']=='Chrono Trigger' else 76))
            for i,parts in enumerate(pages,1):
                if len(title)>71 and spec['title']=='Dragon Quest VI: Realms of Revelation':
                    title = prefix[:2]+' / '+name
                heading = title+(f' ({i}/{len(pages)})' if len(pages)>1 else '')
                rows.append('|'.join([key,heading,*parts]))
                key = '-'
    rows.extend(spec.get('extra',[]))
    return '\n'.join(rows)+'\n'


def fetch(manifest, cache):
    """Optional workstation-only refresh. Pin revisions, never request by latest title."""
    import time
    import urllib.parse
    import urllib.request
    cache.mkdir(parents=True,exist_ok=True)
    ids = sorted({int(c['revision']) for spec in manifest for c in spec['chapters']
                  if not (cache/(str(int(c['revision']))+'.json')).exists()})
    for i in range(0,len(ids),12):
        if i:
            time.sleep(1)
        batch = ids[i:i+12]
        params = dict(action='query',format='json',prop='revisions',rvprop='ids|content',
                      rvslots='main',revids='|'.join(map(str,batch)))
        url = 'https://strategywiki.org/w/api.php?'+urllib.parse.urlencode(params)
        request = urllib.request.Request(url,headers={'User-Agent':'FolioDS-source-review/1.0 (https://github.com/Goku039/FolioDS)'})
        with urllib.request.urlopen(request,timeout=30) as response:
            data = json.loads(response.read(5000000))
        received = {}
        for page in data['query']['pages'].values():
            for revision in page['revisions']:
                rid = revision['revid']
                if rid not in batch or rid in received:
                    raise ValueError('unexpected revision')
                received[rid] = dict(title=page['title'],revisions=[revision])
        if set(received)!=set(batch):
            raise ValueError('missing revisions')
        for rid,page in received.items():
            with (cache/(str(rid)+'.json')).open('x') as out:
                json.dump(page,out)


def main():
    import walks
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['manifest','revisions','output']:
        parser.add_argument(name,type=Path)
    parser.add_argument('--fetch',action='store_true',help='Cache missing pinned StrategyWiki revisions')
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    if args.fetch:
        fetch(manifest,args.revisions)
    args.output.mkdir(exist_ok=False)
    for spec in manifest:
        revisions = {c['revision']:json.loads((args.revisions/(str(int(c['revision']))+'.json')).read_text())
                     for c in spec['chapters']}
        content = book(spec,revisions)
        out = args.output/(spec['codes'][0]+'.walk')
        with out.open('x',encoding='ascii') as dest:
            dest.write(content)
        print(out.name,walks.parse(out))


if __name__=='__main__':
    main()
