"""Developer-only evidence intake. Never boot or install third-party save states."""
import argparse
from collections import defaultdict
import csv
import gzip
from hashlib import sha256
import html
from io import BytesIO
from pathlib import Path
import re
import runpy
import struct
import time
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile
import zlib

from capture_batch import movie_bytes

catalogue = runpy.run_path(str(Path(__file__).with_name('replay-sources.py')))['catalogue']
ARCHIVE = 'https://archive.org/download/desmume-save-states/'
TAS = 'https://tasvideos.org/UserFiles/'
MAX = 16 * 1024 * 1024


def blocks(raw, memory=False):
    pos = 0
    seen = set()
    while pos < len(raw):
        if len(seen) >= 4096:
            raise ValueError('too many fields')
        if memory:
            name, size, count = struct.unpack_from('<4sII', raw, pos)
            pos += 12
            size *= count
        else:
            name, = struct.unpack_from('<I', raw, pos)
            if name == 0xffffffff and pos+4 == len(raw):
                return
            size, = struct.unpack_from('<I', raw, pos+4)
            pos += 8
        if name in seen or pos + size > len(raw):
            raise ValueError('duplicate or truncated field')
        seen.add(name)
        yield name, raw[pos:pos+size]
        pos += size
    if not memory:
        raise ValueError('missing state terminator')


def pair(blob, expected):
    if len(blob) > MAX or blob[:16] != b'DeSmuME SState\0\0':
        raise ValueError('unexpected state')
    version, build, length, compressed = struct.unpack_from('<4I', blob, 16)
    if ((version, build) not in {(11,90400),(12,90600),(12,90700),(12,90800),(12,90900)}
            or length > MAX or compressed != len(blob)-32):
        raise ValueError('unsupported state header')
    dec = zlib.decompressobj()
    data = dec.decompress(blob[32:], length+1)
    if not dec.eof or dec.unused_data or len(data) != length:
        raise ValueError('invalid state stream')
    chunks = dict(blocks(memoryview(data)))
    memory = dict(blocks(chunks[4], True))
    ram = bytes(memory[b'WRAM'])
    screen = chunks[7]
    if len(ram) != 0x400000 or len(screen) != 196644 or bytes(screen[:4]) != b'\1\0\0\0':
        raise ValueError('unsupported RAM or framebuffer layout')
    code = ram[0x3ffe0c:0x3ffe10].decode('ascii')
    if not re.fullmatch('[A-Z0-9]{4}', code) or (expected is not None and code not in expected):
        raise ValueError('unexpected cartridge')
    # The in-RAM header is mutable. It does not prove a ROM hash.
    return code, ram[0x3ffe1e], build, ram, bytes(screen[4:196612])


def preview(pixels):
    from PIL import Image
    return Image.frombytes('RGB', (256,384), pixels, 'raw', 'RGB;15')


def fingerprints(dat, english):
    editions, queue = catalogue(dat, english)
    index = defaultdict(set)
    for line in dat.read_text(encoding='utf-8-sig').splitlines():
        m = re.search(r' crc (\w{8}) md5 (\w{32}) sha1 (\w{40}) serial "(\w{4})"', line, re.I)
        if not m:
            continue
        crc, md5, sha, code = (v.upper() for v in m.groups())
        if any(c == code and d == md5 for c, _, d in editions.get(sha, ())):
            for key in (sha, md5, (code, crc)):
                index[key].add((code, sha))
    return index, queue


def movie(blob, index, frames=None):
    if len(blob) > MAX:
        raise ValueError('large input')
    if blob.startswith(b'\x1f\x8b'):
        with gzip.GzipFile(fileobj=BytesIO(blob)) as stream:
            blob = stream.read(MAX+1)
        if len(blob) > MAX:
            raise ValueError('large input')
    bk = blob.startswith(b'PK')
    if bk:
        with ZipFile(BytesIO(movie_bytes(blob))) as z:
            header = z.read('Header.txt')
            log = z.read('Input Log.txt')
    else:
        off = blob.find(b'\n|')
        if off < 0:
            raise ValueError('no text inputs')
        header, log = blob[:off], blob[off+1:]
    if len(header) > 65536:
        raise ValueError('large header')
    fields = {}
    for line in header.decode('utf-8-sig').splitlines():
        key, _, value = line.partition(' ')
        if not key or key == 'comment':
            continue
        if key in fields:
            raise ValueError('ambiguous header')
        fields[key] = value.strip()
    if bk:
        if fields['Platform'] != 'NDS' or fields['Core'] != 'MelonDS':
            raise ValueError('unsupported core')
        # Older BizHawk versions stored a 32-digit MD5 in the SHA1 field.
        key = fields['SHA1'].upper()
        if len(key) not in (32,40):
            raise ValueError('invalid digest length')
        kind = 'BK2 MD5' if len(key)==32 else 'BK2 SHA1'
    else:
        if (fields['version'] != '1' or fields.get('binary','0') != '0'
                or {'savestate','sram'} & fields.keys()):
            raise ValueError('unsupported DSM start')
        match = re.fullmatch('NTR-([A-Z0-9]{4})-[A-Z0-9]{3}', fields['romSerial'])
        if not match or fields['romChecksum'] == '00000000':
            raise ValueError('missing DSM identity')
        key = (match[1], fields['romChecksum'].upper())
        kind = 'DSM serial + CRC32'
    matches = index.get(key, set())
    if len(matches) != 1:
        raise ValueError('no unique English edition')
    count = len(re.findall(rb'(?m)^\|', log))
    if not count or (frames is not None and count != frames):
        raise ValueError('frame count mismatch')
    code, sha = next(iter(matches))
    return code, kind, sha, count, sha256(log).hexdigest()


def members(page):
    pattern = r'<a href="(//archive.org/download/desmume-save-states/[^"]+)">([^<]+\.ds[0-9])</a>.*?id="size">(\d+)</tr>'
    for url, name, size in re.findall(pattern, page, re.I):
        url = html.unescape('https:'+url)
        path = unquote(urlsplit(url).path)
        if (url.startswith(ARCHIVE) and '?' not in url and '#' not in url
                and '..' not in path.split('/') and '\\' not in path
                and re.fullmatch(r'/download/desmume-save-states/DeSmuME 0\.9\.[6789] [Ss]aves\.zip/.+\.ds[0-9]', path, re.I)
                and 32 < int(size) <= MAX):
            yield url, html.unescape(name), int(size)


def userfiles(page):
    for block in page.split('<div class="border-primary-subtle border mb-2 card">')[1:]:
        movie_id = re.search(r'/UserFiles/Info/([0-9]+)\?handler=Download', block)
        frames = re.search(r'\.(?:dsm|bk2)\s*<div>\s*In [^()]+\((\d+) frames', block, re.I)
        if movie_id and frames and '<span>DS,</span>' in block:
            yield TAS+'Info/'+movie_id[1]+'?handler=Download', int(frames[1])


def obtain(cache, url, fetch, limit=MAX):
    path = cache / sha256(url.encode()).hexdigest()
    if not path.exists():
        if not fetch:
            raise FileNotFoundError('not cached')
        time.sleep(1)
        request = Request(url, headers={'User-Agent':'FolioDS/1.0 DS evidence research'})
        with urlopen(request, timeout=25) as response:
            if urlsplit(response.url).scheme != 'https':
                raise ValueError('insecure redirect')
            blob = response.read(limit+1)
        if len(blob) > limit:
            raise ValueError('oversized response')
        with path.open('xb') as out:
            out.write(blob)
    if path.is_symlink() or path.stat().st_size > limit:
        raise ValueError('invalid cache entry')
    return path.read_bytes()


def sources(read, games, titles, per_title):
    seen = set()
    for gid in games:
        if not gid.isdecimal():
            raise ValueError('expected a TASVideos game number')
        page = read(TAS+'Game/'+gid).decode()
        for url, frames in userfiles(page):
            if url not in seen:
                seen.add(url)
                yield url, frames, None, None
    for code, title in titles:
        if not re.fullmatch('[A-Z0-9]{4}',code) or not title.strip():
            raise ValueError('expected CODE=title')
        matches = []
        for build in '6789':
            slug = 'DeSmuME%200.9.'+build+'%20'+('Saves' if build=='8' else 'saves')+'.zip/'
            for url, name, size in members(read(ARCHIVE+slug).decode()):
                if title.casefold() in name.casefold() and 'demo' not in name.casefold():
                    matches.append((url, None, code, size))
        n = min(len(matches), per_title)
        for i in range(n):
            yield matches[round(i*(len(matches)-1)/max(n-1,1))]


def audit(items, read, index, queue, out):
    seen = {}
    for url, frames, expected, size in items:
        result = dict(source=url, code='', identity='', frames='', fingerprint='', screen='', duplicate='',
                      status='review required')
        try:
            if expected is not None:
                if expected not in queue:
                    raise ValueError('outside English catalogue')
                raw = read(url, size)
                if len(raw) != size:
                    raise ValueError('size mismatch')
                code, rev, build, ram, pixels = pair(raw, {expected})
                digest = sha256(ram).hexdigest()
                result.update(code=code, identity=f'header rev {rev}, DeSmuME {build}',
                              fingerprint=digest)
                image = preview(pixels)
                result['screen'] = sha256(image.tobytes()).hexdigest()
                if digest not in seen:
                    image.save(out/(digest+'.png'))
                    (out/(digest+'.ram')).write_bytes(ram)
            else:
                code, kind, sha, count, digest = movie(read(url), index, frames)
                result.update(code=code, identity=kind+' -> '+sha, frames=count,
                              fingerprint=digest)
            result['duplicate'] = seen.get(digest, '')
            seen.setdefault(digest, url)
        except (OSError, EOFError, ValueError, KeyError, BadZipFile, RuntimeError,
                zlib.error, struct.error) as e:
            if getattr(e, 'code', None) in (403,429):
                raise
            result.update(code='', identity='', frames='', fingerprint='', screen='')
            result['status'] = 'rejected: '+(str(e) if type(e) is ValueError else type(e).__name__)
        yield result


def survey(folder, labels):
    """Shortlist byte counters visible in reviewed screens, without approving a profile."""
    from PIL import Image
    with (folder/'evidence.csv').open(encoding='utf-8-sig') as src:
        pairs = {r['fingerprint']:r for r in csv.DictReader(src)
                 if r['code'] and not r['frames'] and r['status']=='review required'}
    rows = []
    for key, value in labels.items():
        if (key not in pairs or not re.fullmatch('[0-9a-f]{64}',key)
                or type(value) is not int or not 0 <= value <= 255):
            raise ValueError('need reviewed screenshot hashes and byte values')
        rows.append((key,value))
    if not 3 <= len(rows) <= 128 or len(set(labels.values())) < 3:
        raise ValueError('need three distinct readings')
    if len({(pairs[k]['code'],pairs[k]['identity']) for k,_ in rows}) != 1:
        raise ValueError('mixed release or emulator')
    # Filter by the rarest value in the first sample to bound the working set.
    first = (folder/(rows[0][0]+'.ram')).read_bytes()
    rows.sort(key=lambda kv: first.count(bytes([kv[1]])))
    offsets = None
    for key, value in rows:
        ram = (folder/(key+'.ram')).read_bytes()
        if len(ram) != 4194304 or sha256(ram).hexdigest() != key:
            raise ValueError('changed RAM')
        with Image.open(folder/(key+'.png')) as image:
            if image.size != (256,384) or sha256(image.convert('RGB').tobytes()).hexdigest() != pairs[key]['screen']:
                raise ValueError('changed screenshot')
        if offsets is None:
            if ram.count(bytes([value])) > 262144:
                raise ValueError('insufficient contrast')
            offsets = [i for i,x in enumerate(ram) if x == value]
        else:
            offsets = [i for i in offsets if ram[i] == value]
    return offsets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dat', type=Path)
    parser.add_argument('english', type=Path)
    parser.add_argument('cache', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--game', action='append', default=[], help='TASVideos game ID')
    parser.add_argument('--state', action='append', default=[], help='CODE=archive name fragment')
    parser.add_argument('--per-title', type=int, default=3)
    parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    if not 1 <= args.per_title <= 1000 or not (args.game or args.state):
        parser.error('choose at least one source and 1 to 1000 samples per title')
    index, queue = fingerprints(args.dat, args.english)
    args.cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)

    def read(url, limit=MAX):
        return obtain(args.cache, url, args.fetch, limit)

    if any('=' not in item for item in args.state):
        parser.error('state must be CODE=title')
    pairs = [item.split('=', 1) for item in args.state]
    items = sources(read, args.game, pairs, args.per_title)
    with (args.output/'evidence.csv').open('x', encoding='utf-8', newline='') as out:
        writer = csv.DictWriter(out, 'source code identity frames fingerprint screen duplicate status'.split())
        writer.writeheader()
        writer.writerows(audit(items, read, index, queue, args.output))


if __name__ == '__main__':
    main()
