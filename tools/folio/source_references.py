"""Development-only index. Discover references, never install third-party FAQs."""
import argparse
from collections import defaultdict
import csv
from html import unescape
import json
from pathlib import Path
import re
import time
from urllib.parse import urlencode

from source_leads import get, key

FAQ = 'https://gamefaqs.gamespot.com'
SUPER = 'https://www.supercheats.com'
IGN = 'https://www.ign.com/games/'
# This is a game entity, NOT a wiki or a walkthrough.
QUERY = ('SELECT ?game ?title ?link WHERE { ?game wdt:P400 wd:Q170323; '
         'wdt:P5385 ?link; rdfs:label ?title. FILTER(LANG(?title)="en") }')


def plain(text):
    return ' '.join(unescape(re.sub('<[^>]*>',' ',text)).split())


def faq_rows(html):
    for row in re.findall(r'(?is)<tr\b[^>]*>(.*?)</tr>',html):
        game = re.search(r'<a href="(/ds/\d+-[\w-]+)">(.*?)</a>',row,re.S)
        if game and f'href="{game[1]}/faqs"' in row:
            yield game[1]+'/faqs',plain(game[2])


def super_rows(html):
    for url,title in re.findall(r"""(?is)<a\b[^>]*?href=["'](.*?)["'][^>]*>(.*?)</a>""",html):
        if re.fullmatch(r'/(?:guides/[\w-]+|[\w-]+/walkthrough)/?',url) and plain(title):
            yield url,plain(title)


def ign_rows(data):
    for row in data['results']['bindings']:
        slug = row['link']['value']
        if re.fullmatch('[a-z0-9-]+',slug):
            yield slug,row['title']['value']


def fetch(folder):
    folder.mkdir(exist_ok=False)
    for i in range(150):
        if i:
            time.sleep(1.2)
        html = get(FAQ+'/ds/category/999-all'+(f'?page={i}' if i else '')).decode('utf-8','replace')
        if 'class="rtitle"' not in html:
            raise ValueError('unrecognised DS catalogue page')
        (folder/f'page{i}.json').write_text(json.dumps(list(faq_rows(html))))
        if f'/ds/category/999-all?page={i+1}"' not in html:
            break
    else:
        raise ValueError('catalogue did not end')
    wiki = 'https://query.wikidata.org/sparql?'+urlencode(dict(query=QUERY,format='json'))
    save(folder,json.loads(get(wiki)),get(SUPER+'/guides.htm').decode('utf-8','replace'))


def save(folder,wikidata,super_html):
    (folder/'ign.json').write_text(json.dumps(list(ign_rows(wikidata))))
    (folder/'super.json').write_text(json.dumps(list(super_rows(super_html))))


def collect(folder):
    indexes = [defaultdict(set) for _ in range(3)]
    paths = list(folder.glob('page*.json'))
    if not paths:
        raise ValueError('empty catalogue')
    for idx,group,base in zip(indexes,[paths,[folder/'super.json'],[folder/'ign.json']],[FAQ,SUPER,IGN]):
        for path in group:
            for suffix,name in json.loads(path.read_text()):
                if key(name):
                    idx[key(name)].add(base+suffix)
    return indexes


def report(baseline,now,folder,output):
    indexes = collect(folder)
    with now.open(encoding='utf-8-sig') as src:
        status = {r['Code']:r for r in csv.DictReader(src)}
    with baseline.open(encoding='utf-8-sig') as src, output.open('x',encoding='utf-8-sig',newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['Batch','Code','Title','Current guide','Pages','Experimental revisions',
                         'GameFAQs DS guide listings','SuperCheats leads (platform unverified)',
                         'IGN game IDs via Wikidata (not guides)','Gameplay verification'])
        for r in csv.DictReader(src):
            if r['Guide']!='missing':
                continue
            row = status[r['Code']]
            if r['Title']!=row['Title']:
                raise ValueError('changed title')
            writer.writerow([row[k] for k in ('Batch','Code','Title','Guide','Pages','Reader revisions')]+
                            [' '.join(sorted(idx[key(row['Title'])])) for idx in indexes]+
                            ['Not assessed by reference matching'])


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ('baseline','current','cache','output'):
        p.add_argument(flag,type=Path)
    p.add_argument('--fetch',action='store_true')
    a = p.parse_args()
    if a.fetch:
        fetch(a.cache)
    report(a.baseline,a.current,a.cache,a.output)
