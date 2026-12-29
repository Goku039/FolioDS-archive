"""Paginate locally authorised text guides for the offline Companion. No network or tracking."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import tempfile
import unicodedata

MAX_BYTES = 8 * 1024 * 1024
MAX_PAGES = 32768


def clean(text):
    text = text.translate(str.maketrans({'’':"'",'‘':"'",'“':'"','”':'"','–':'-','—':'-', '…':'...',
                                        '×':'x','←':'Left','→':'Right','↑':'Up','↓':'Down'}))
    text = unicodedata.normalize('NFKD',text)
    text = ''.join(c for c in text if not unicodedata.combining(c))
    if any((ord(c)<32 and not c.isspace()) or ord(c)==127 for c in text):
        raise ValueError('binary input')
    return ' '.join(text.encode('ascii','replace').decode().split())


def pages(text):
    # All printable words, including credits and usage terms, stay in order.
    section = 'Opening'
    buf = []
    for raw in text.splitlines():
        line = clean(raw)
        if not line:
            continue
        heading = line.strip('=-~*_# []<>+|: ')
        if (4<=len(heading)<=58 and re.search('[a-zA-Z]{3}',heading) and
            (re.match(r'(?i)^(act|world|episode|chapter|area|part|case|stage|mission|level|day|section) +[0-9IVX]+\b',heading)
             or heading.isupper() or (len(line)-len(heading)>=5 and heading[0].isalnum()))):
            if buf:
                yield section,' '.join(buf)
                buf = []
            section = heading.replace('|','/')
        for word in line.split():
            if len(word)>180:
                raise ValueError('unwrappable token')
            if sum(map(len,buf))+len(buf)+len(word)>180:
                yield section,' '.join(buf)
                buf = []
            buf.append(word)
    if buf:
        yield section,' '.join(buf)


def encode(code, rows):
    if not re.fullmatch('[A-Z0-9]{4}',code) or not 1<=len(rows)<=MAX_PAGES:
        raise ValueError('invalid code or page count')
    body = ''.join(f'{title}|{text}\n' for title,text in rows)
    result = f'FOLIO1 {code} {len(rows)}\n'.encode()+body.encode('ascii')
    if len(result)>MAX_BYTES:
        raise ValueError('oversized book')
    return result


def compile_books(records, dest):
    if dest.exists() or not records:
        raise ValueError('need input and a fresh destination')
    with tempfile.TemporaryDirectory(dir=dest.parent) as d:
        library = Path(d)/'private'
        output = library/'companions/nds/books'
        output.mkdir(mode=0o700,parents=True)
        manifest = []
        for rec in records:
            src = Path(rec['file'])
            if not src.is_file() or src.stat().st_size>MAX_BYTES:
                raise ValueError('unexpected file')
            raw = src.read_bytes()
            if sha256(raw).hexdigest()!=rec['sha256']:
                raise ValueError('source changed')
            text = raw.decode('utf-8-sig')
            rows = list(pages(text))
            if ' '.join(t for _,t in rows)!=clean(text):
                raise ValueError('lost text')
            if not isinstance(rec['codes'],list) or not rec['codes']:
                raise ValueError('missing codes')
            for code in rec['codes']:
                data = encode(code,rows)
                with (output/(code+'.book')).open('xb') as file:
                    file.write(data)
                manifest.append(dict(code=code,file=code+'.book',pages=len(rows),sha256=sha256(data).hexdigest()))
        (library/'records.json').write_text(json.dumps(manifest))
        private_files(library)
        library.rename(dest)


def private_files(folder):
    """Only return manifest-bound, checked books for a private test image."""
    manifest = folder/'records.json'
    if manifest.is_symlink() or manifest.stat().st_size>1024*1024:
        raise ValueError('unexpected index')
    rows = json.loads(manifest.read_text())
    if not isinstance(rows,list) or not rows:
        raise ValueError('missing books')
    result = {}
    root = folder/'companions/nds/books'
    if root.resolve()!=folder.resolve()/'companions/nds/books':
        raise ValueError('external directory')
    total = 0
    for row in rows:
        code = row['code']
        name = code+'.book'
        path = root/name
        if (not re.fullmatch('[A-Z0-9]{4}',code) or row['file']!=name or name in result
                or path.is_symlink() or not path.is_file() or path.stat().st_size>MAX_BYTES):
            raise ValueError('invalid book path')
        data = path.read_bytes()
        total += len(data)
        if total>64*1024*1024 or sha256(data).hexdigest()!=row['sha256']:
            raise ValueError('unexpected library size or checksum')
        header,*body = data.decode('ascii').split('\n')
        if (not 1<=row['pages']<=MAX_PAGES or header!=f"FOLIO1 {code} {row['pages']}"
                or len(body)!=row['pages']+1 or body[-1]):
            raise ValueError('incomplete book')
        for line in body[:-1]:
            title,_,text = line.partition('|')
            if not (line.isprintable() and 1<=len(title)<=58 and text.strip() and len(text)<=180):
                raise ValueError('invalid private page')
        result[name] = data
    return {'usr/share/banana/companions/nds/books/'+k:v for k,v in result.items()}


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('manifest',type=Path)
    cli.add_argument('directory',type=Path)
    args = cli.parse_args()
    compile_books(json.loads(args.manifest.read_text()),args.directory)
