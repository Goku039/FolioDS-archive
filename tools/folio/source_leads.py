"""Cross-reference English batches with public catalogues on a development machine."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import re
import time
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

SPLITTERS = 'https://raw.githubusercontent.com/LiveSplit/LiveSplit.AutoSplitters/master/LiveSplit.AutoSplitters.xml'
WIKI = 'https://strategywiki.org/w/api.php?'


def key(name):
    name = name.lower().replace('&',' and ').replace('é','e').replace(' - the ',' ')
    return re.sub('[^a-z0-9]','',re.sub('(^the |, the$|, the - )','',name))


def get(url):
    req = Request(url,headers={'User-Agent':'FolioDS-source-review/1.0 (https://github.com/Goku039/FolioDS)'})
    with urlopen(req,timeout=30) as reply:
        return reply.read(8000000)


def pages(**params):
    while True:
        data = json.loads(get(WIKI+urlencode(dict(action='query',format='json',**params))))
        yield data['query']
        if 'continue' not in data:
            return
        params.update(data['continue'])
        time.sleep(1)


def fetch(cache):
    cache.mkdir(exist_ok=False)
    ids = [str(p['pageid']) for group in pages(list='categorymembers',cmtitle='Category:Nintendo_DS',
                                               cmlimit=500,cmnamespace=0) for p in group['categorymembers']]
    wiki = {}
    for i in range(0,len(ids),40):
        time.sleep(1)
        for group in pages(prop='categories',pageids='|'.join(ids[i:i+40]),cllimit=500):
            for page in group['pages'].values():
                title = page['title']
                wiki.setdefault(title,[page['pageid'],'?'])
                for category in page.get('categories',[]):
                    match = re.search(r'Guides at completion stage (\d+)$',category['title'])
                    if match:
                        wiki[title][1] = match[1]
    (cache/'wiki.json').write_text(json.dumps(wiki))
    (cache/'splitters.xml').write_bytes(get(SPLITTERS))


def audit(folder, cache, output):
    wiki,splits,tables = defaultdict(list),defaultdict(set),defaultdict(list)
    for title,(_,stage) in json.loads((cache/'wiki.json').read_text()).items():
        wiki[key(title)].append((title,stage))
    for node in ET.parse(cache/'splitters.xml').getroot().findall('AutoSplitter'):
        for name in node.findall('./Games/Game'):
            if name.text:
                splits[key(name.text)].update(u.text for u in node.findall('./URLs/URL')
                                               if u.text and u.text.startswith('https://'))
    with (folder/'candidates.jsonl').open() as data:
        for line in data:
            item = json.loads(line)
            tables[item['code']].append(item['table']['kind'])
    with (folder/'english.csv').open(encoding='utf-8-sig') as data, output.open(
            'x',encoding='utf-8-sig',newline='') as dest:
        writer = csv.writer(dest)
        fields = ['Batch','Code','Title','Guide','Pages','Reader revisions']
        writer.writerow(fields+['Table candidates','StrategyWiki leads','Wiki stages','LiveSplit leads (platform unverified)'])
        for row in csv.DictReader(data):
            name = key(row['Title'])
            leads = sorted(wiki[name])
            writer.writerow([row[k] for k in fields]+[', '.join(tables[row['Code']]),
                            ' '.join('https://strategywiki.org/wiki/'+quote(t.replace(' ','_')) for t,_ in leads),
                            ', '.join(level for _,level in leads),' '.join(sorted(splits[name]))])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('batches','cache','output'):
        parser.add_argument(arg,type=Path)
    parser.add_argument('--fetch',action='store_true',help='Create a new public metadata cache')
    args = parser.parse_args()
    if args.fetch:
        fetch(args.cache)
    audit(args.batches,args.cache,args.output)
