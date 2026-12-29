"""Offline research index. No emulator input, memory labels or game files are generated."""
import argparse
import csv
from hashlib import sha1
from io import BytesIO
import json
from pathlib import Path
import re
import runpy
import time
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

replays = runpy.run_path(str(Path(__file__).with_name('replay-sources.py')))
IA = 'https://archive.org/'
QUERY = IA+'advancedsearch.php?q=title%3A%28%22Nintendo+DS+Longplay%22%29&fl%5B%5D=identifier&fl%5B%5D=title&rows=500&output=json'


def key(title):
    return re.sub('[^a-z0-9]','',title.lower().replace('&','and'))


def archive_titles(items):
    for item in items:
        title = item['title'].replace('_',' ')
        suffix = re.fullmatch(r'(?i)Nintendo DS Longplay\s*(?:\[?\d{3}\]?\s+)?[- ]*(.+?)\s*',title)
        if suffix and re.fullmatch(r'[a-zA-Z0-9_-]+',item['identifier']):
            name = re.sub(r'\s+\(?(US|EU|JP|US/EU)\)?$','',suffix[1])
            yield key(name),item['identifier'],item['title']


def references(rows, items, publications, matches):
    by_code = {r['Code']:r for r in rows}
    if len(by_code)!=len(rows):
        raise ValueError('duplicate code')
    sources = {}
    for k,identifier,title in archive_titles(items):
        for code,row in by_code.items():
            if key(row['Title'])==k:
                url = IA+'details/'+identifier
                sources[code,url] = (code,'title only',url,title,'')
    published = {str(r['submissionId']):r for r in publications
                 if r['systemCode']=='DS' and not r.get('obsoletedById')}
    for r in matches:
        p = published.get(r['Submission'])
        if (not p or r['Code'] not in by_code or r['Status']!='Published' or r['Superseded']
                or int(p['frames'])!=int(r['Frames'])):
            continue
        for url in p['urls']:
            if re.fullmatch(r'https://www\.youtube\.com/watch\?v=[a-zA-Z0-9_-]{11}',url):
                sources[r['Code'],url] = (r['Code'],'TAS listing',url,p['title'],r['URL'])
    return list(sources.values())


def fetch(url, limit=4194304):
    time.sleep(.6)
    req = Request(url,headers={'User-Agent':'FolioDS/1.0 DS guide reference review'})
    with urlopen(req,timeout=16) as f:
        data = f.read(limit+1)
    if len(data)>limit:
        raise ValueError('oversized response')
    return data


def frames(identifier, metadata):
    if metadata['metadata']['identifier']!=identifier:
        raise ValueError('wrong item')
    choices = [f for f in metadata['files'] if f['format']=='Thumbnail' and
               f['name'].startswith(identifier+'.thumbs/') and
               re.fullmatch(r'[^/]+/[^/]+_[0-9]{6}\.jpg',f['name'])]
    choices.sort(key=lambda f:f['name'])
    if choices:
        for i in sorted({len(choices)*k//10 for k in (1,5,9)}):
            f = choices[i]
            yield IA+'download/'+identifier+'/'+quote(f['name']),f['sha1']


def sample(url,digest):
    from PIL import Image
    data = fetch(url,2097152)
    if sha1(data).hexdigest()!=digest:
        raise ValueError('thumbnail mismatch')
    with Image.open(BytesIO(data)) as im:
        if im.format!='JPEG' or im.width*im.height>4194304:
            raise ValueError('unexpected preview')
        im.load()
    return data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ('coverage','matched','metadata','archive','report'):
        cli.add_argument(arg,type=Path)
    cli.add_argument('--fetch',action='store_true')
    cli.add_argument('--samples',type=Path,help='new private directory for optional Archive JPEG checks')
    a = cli.parse_args()
    if a.fetch:
        with a.archive.open('xb') as out:
            out.write(fetch(QUERY))
    items = json.loads(a.archive.read_text())['response']
    if len(items['docs'])<items['numFound']:
        raise ValueError('incomplete Archive response')
    def read(path):
        with path.open(encoding='utf-8-sig') as src:
            return list(csv.DictReader(src))
    pool = [r for r in read(a.coverage) if r['Bundled']=='missing' and r['DS guide candidates']]
    refs = references(pool,items['docs'],replays['pages'](a.metadata,'publications').values(),read(a.matched))
    if a.samples:
        a.samples.mkdir(mode=0o700)
    checked = {}
    with a.report.open('x',encoding='utf-8-sig',newline='') as dest:
        writer = csv.writer(dest)
        writer.writerow(['Code','Match','URL','Video title','Input source','Checked JPEGs','Status'])
        for code,kind,url,title,submission in sorted(refs):
            if a.samples and url.startswith(IA) and url not in checked:
                checked[url] = []
                item = url.split('/')[-1]
                try:
                    for i,(picture,digest) in enumerate(frames(item,json.loads(fetch(IA+'metadata/'+item)))):
                        raw = sample(picture,digest)
                        with (a.samples/f'{item}-{i}.jpg').open('xb') as f:
                            f.write(raw)
                        checked[url].append(picture)
                except (OSError,URLError,ValueError,KeyError) as e:
                    print(item,type(e).__name__,flush=True)
                    if getattr(e,'code',None) in (403,429):
                        a.samples = None
            writer.writerow([code,kind,url,replays['clean'](title),submission,
                             ' '.join(checked.get(url,[])),'review only, no RAM'])
            dest.flush()
    print(len(pool),'codes,',len(refs),'matches,',len(checked),'items sampled')


if __name__=='__main__':
    main()
