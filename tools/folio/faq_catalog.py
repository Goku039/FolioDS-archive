"""Classify DS reference links by the site's own sections. No guide text is stored."""
import argparse
from collections import Counter
import tempfile
import csv
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError

from source_leads import get
from source_references import FAQ, plain

INDEX = re.compile(re.escape(FAQ)+r'(/ds/\d+-[\w-]+/faqs)')
LANG = re.compile(r'\((?:Spanish|French|Italian|German|Japanese|Dutch|Chinese|Korean|Portuguese|Russian|Polish|Swedish|Danish|Turkish|Arabic|Brazilian|Trad\.|Thai)[^)]*\)',re.I)


def classify(url, text):
    base = INDEX.fullmatch(url)[1]
    full,other,translations,cross = set(),set(),set(),set()
    chunks = re.split(r'(?is)<h3\b[^>]*>(.*?)</h3>',text)
    for section,body in zip(chunks[1::2],chunks[2::2]):
        for platform,item in re.findall(r'(?is)<li\s+data-platform="([^"]+)"[^>]*>(.*?)</li>',body):
            link = re.search(r'<a\b[^>]*href="(/[^"]+/faqs/\d+)"[^>]*>(.*?)</a>',item,re.S)
            if not link:
                continue
            path,title = link.groups()
            if platform!='DS' or path.rsplit('/',1)[0]!=base:
                cross.add(path)
            elif plain(section)!='Full Game Guides':
                other.add(path)
            elif LANG.search(plain(title)):
                translations.add(path)
            else:
                full.add(path)
    kind = ('full listing' if full else 'translation only' if translations else 'other DS material' if other
            else 'other release' if cross else 'unclassified')
    return dict(status=kind,full=sorted(full),other=len(other),foreign=len(translations),cross=len(cross))


def load_rows(path):
    with path.open(encoding='utf-8-sig') as f:
        return [r for r in csv.DictReader(f) if r['GameFAQs DS guide listings']]


def fetch(rows,cache):
    links = sorted({u for row in rows for u in row['GameFAQs DS guide listings'].split()})
    old = {r['url'] for r in read_cache(cache).values()} if cache.exists() else set()
    with cache.open('a',encoding='utf8') as out:
        for i,url in enumerate(links):
            if url in old:
                continue
            if not INDEX.fullmatch(url):
                raise ValueError('unexpected listing')
            stop = False
            try:
                result = classify(url,get(url).decode('utf8','replace'))
            except HTTPError as e:
                result = dict(status='HTTP '+str(e.code))
                stop = e.code in (403,429)
            except (URLError,TimeoutError):
                result = dict(status='network error')
            print(json.dumps(dict(url=url,**result)),file=out,flush=True)
            if stop:
                break
            if i+1<len(links):
                time.sleep(0.85)


def read_cache(cache):
    with cache.open() as src:
        return {r['url']:r for r in map(json.loads,src)}


def candidates(row, index):
    return {FAQ+path for url in row['GameFAQs DS guide listings'].split()
            for path in index.get(url,{}).get('full',[])}


def coverage(rows,index,report,recordings):
    counts = Counter()
    with report.open('w',encoding='utf-8-sig',newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['Batch','Code','Title','Bundled','Pages','Listing status','DS guide candidates',
                         'Index links','TAS inputs (not gameplay)','Reviewed gameplay'])
        for row in rows:
            code = row['Code']
            urls = row['GameFAQs DS guide listings'].split()
            status = [index.get(url,{}).get('status','unchecked') for url in urls]
            links = sorted(candidates(row,index))
            kind = 'full listing' if links else ' / '.join(sorted(set(status)))
            counts[kind] += 1
            movies = ' | '.join(r['Submission']+' '+r['Result'] for r in recordings if r['Code']==code)
            writer.writerow([row['Batch'],code,row['Title'],row['Current guide'],row['Pages'],kind,
                             ' '.join(links),' '.join(urls),movies,'not verified by this audit'])
    return counts


def compile_routes(rows,index,records,out):
    """Batch compile independently written, reviewed objectives into manual drafts only."""
    from walks import parse
    by_code = {r['Code']:r for r in rows}
    seen = set()
    if not records or out.exists():
        raise ValueError('need routes and a new output directory')
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        staging = Path(d)/'packs'
        staging.mkdir()
        for rec in records:
            codes,guide,pages = rec['codes'],rec['source'],rec['pages']
            if (rec.get('review')!='original DS main route' or not isinstance(codes,list)
                    or not codes or len(set(codes))!=len(codes) or not isinstance(pages,list)
                    or len(pages)<2 or len({p[0] for p in pages})!=len(pages)):
                raise ValueError('incomplete or duplicate objectives')
            for code in codes:
                if (not re.fullmatch('[A-Z0-9]{4}',code) or code in seen or code not in by_code
                        or by_code[code]['Current guide']!='missing'
                        or guide not in candidates(by_code[code],index)):
                    raise ValueError('duplicate, existing or mismatched release')
                seen.add(code)
            content = ['# codes '+' '.join(codes),'# source '+guide]
            for page in pages:
                if (not isinstance(page,list) or len(page)!=4 or
                        any(not isinstance(s,str) or not s.isprintable() or '|' in s for s in page)):
                    raise ValueError('invalid page')
                content.append('-|'+'|'.join(page))
            path = staging/(codes[0]+'.walk')
            path.write_text('\n'.join(content)+'\n',encoding='ascii')
            if parse(path)!=(codes,{},len(pages),0):
                raise ValueError('unexpected draft')
        staging.rename(out)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('references','cache','report'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--fetch',action='store_true')
    cli.add_argument('--recordings',type=Path)
    cli.add_argument('--compile',type=Path,nargs=2,metavar=('REVIEW_JSON','NEW_DRAFT_DIR'))
    args = cli.parse_args()
    rows = load_rows(args.references)
    if args.fetch:
        fetch(rows,args.cache)
    index = read_cache(args.cache)
    recordings = []
    if args.recordings:
        with args.recordings.open(encoding='utf-8-sig') as src:
            recordings = list(csv.DictReader(src))
    print(len(index),'listings',dict(Counter(item['status'] for item in index.values())))
    print(len(rows),'codes',dict(coverage(rows,index,args.report,recordings)))
    if args.compile:
        compile_routes(rows,index,json.loads(args.compile[0].read_text()),args.compile[1])
