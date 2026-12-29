"""Developer-only bulk survey of the pinned DeSmuME state collection."""
import argparse
import csv
import ctypes as ct
import hashlib
import os
from pathlib import Path
import re
import struct
import zipfile
import zlib

from community_evidence import MAX, pair, preview

# Names, size, published SHA1, expected count of state members.
# https://archive.org/metadata/desmume-save-states
ARCHIVES = {
    'DeSmuME 0.9.6 saves.zip': (933384818, '18b7dd33d51eef66b948b64b9a29e61872a5809e', 534),
    'DeSmuME 0.9.7 saves.zip': (1311018532, 'fcce41e6ad98dd7a67f968f32c5d223518650357', 741),
    'DeSmuME 0.9.8 Saves.zip': (9583402, '491e3f19d0026c4399a1df6286e68c580585dad2', 8),
    'DeSmuME 0.9.9 saves.zip': (617403453, 'd145b737f8f40d932fa3271ec6d1a77070ba636b', 349),
    'DeSmuME Save States.7z': (202094314, 'bfc484a0a6d3da985d832eb52afb94ede3723694', 154),
}


def seven(path):
    """Read one solid archive with system libarchive. Never extract paths."""
    lib = ct.CDLL('libarchive.so.13')
    ptr = ct.c_void_p

    def api(name, result, *types):
        func = getattr(lib, 'archive_'+name)
        func.restype = result
        func.argtypes = types
        return func

    arc = api('read_new', ptr)()
    if not arc:
        raise MemoryError()
    try:
        if api('read_support_format_7zip', ct.c_int, ptr)(arc):
            raise ValueError('no 7z support')
        if api('read_open_filename', ct.c_int, ptr, ct.c_char_p, ct.c_size_t)(arc, os.fsencode(path), 65536):
            raise ValueError('cannot open 7z')
        entry = ptr()
        while True:
            status = api('read_next_header', ct.c_int, ptr, ct.POINTER(ptr))(arc, ct.byref(entry))
            if status == 1:
                break
            if status != 0:
                raise ValueError('invalid 7z header')
            name = api('entry_pathname', ct.c_char_p, ptr)(entry).decode()
            if not re.search(r'\.ds[0-9]{1,2}$', name, re.I):
                continue
            size = api('entry_size', ct.c_int64, ptr)(entry)
            if not 32 <= size <= MAX:
                raise ValueError('unexpected state size')
            buf = ct.create_string_buffer(size)
            if api('read_data', ct.c_ssize_t, ptr, ptr, ct.c_size_t)(arc, buf, size) != size:
                raise ValueError('short 7z read')
            yield name, buf.raw
    finally:
        api('read_free', ct.c_int, ptr)(arc)


def members(path):
    if path.suffix == '.7z':
        yield from seven(path)
        return
    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            if re.search(r'\.ds[0-9]{1,2}$', member.filename, re.I):
                if not 32 <= member.file_size <= MAX:
                    raise ValueError('unexpected state size')
                yield member.filename, archive.read(member)


def scan(items, english, seen, pictures=None):
    for number, (name, blob) in enumerate(items, 1):
        row = dict(member=number, slot=int(name.rsplit('.', 1)[1][2:]),
                   state=hashlib.sha256(blob).hexdigest(), code='', revision='', build='',
                   ram='', screen='', duplicate='', status='rejected')
        try:
            code, rev, build, ram, pixels = pair(blob, None)
        except (ValueError, KeyError, struct.error, zlib.error) as err:
            row['status'] = 'rejected / '+(str(err) if type(err) is ValueError else type(err).__name__)
            yield row
            continue
        image = preview(pixels)
        key = hashlib.sha256(ram).hexdigest()
        screen = hashlib.sha256(image.tobytes()).hexdigest()
        row.update(code=code, revision=rev, build=build, ram=key, screen=screen,
                   duplicate=seen.get(key,''), status='outside English queue')
        if code in english:
            row['status'] = 'review'
            if all(lo == hi for lo,hi in image.getextrema()):
                row['status'] = 'uniform screen'
            if pictures and key not in seen:
                image.save(pictures/(key+'.png'), compress_level=1)
        seen.setdefault(key, row['state'])
        yield row


def acquire(root):
    """Resume only known archives. Verify compressed files before parsing anything."""
    from urllib.parse import quote
    from urllib.request import Request, urlopen
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name,(size,digest,_) in ARCHIVES.items():
        path = root/name
        partial = root/(name+'.part')
        if path.is_symlink() or partial.is_symlink():
            raise ValueError('unexpected cache link')
        if path.exists():
            continue
        url = 'https://archive.org/download/desmume-save-states/'+quote(name)
        with partial.open('ab') as dst:
            while dst.tell() < size:
                start = dst.tell()
                end = min(size, start+8*1024*1024)-1
                req = Request(url,headers={'Range':f'bytes={start}-{end}',
                                           'User-Agent':'FolioDS/1.0 DS evidence research'})
                with urlopen(req,timeout=90) as response:
                    if (not response.url.startswith('https://') or
                            response.headers.get('Content-Range') != f'bytes {start}-{end}/{size}'):
                        raise ValueError('unexpected archive range')
                    chunk = response.read(end-start+2)
                if len(chunk) != end-start+1:
                    raise ValueError('truncated download')
                dst.write(chunk)
                dst.flush()
        with partial.open('rb') as src:
            if partial.stat().st_size != size or hashlib.file_digest(src,'sha1').hexdigest() != digest:
                raise ValueError('bad download, inspect partial archive before retrying')
        partial.rename(path)


def review(root, english, output, screens=False):
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    seen = {}
    pictures = output/'screens' if screens else None
    if pictures:
        pictures.mkdir(mode=0o700)
    with (output/'incomplete.csv').open('x', newline='') as dst:
        writer = csv.DictWriter(dst, 'archive member slot state code revision build ram screen duplicate status'.split())
        writer.writeheader()
        for name,(size,digest,count) in ARCHIVES.items():
            path = root/name
            if path.is_symlink() or path.stat().st_size != size:
                raise ValueError('bad archive size or path')
            with path.open('rb') as src:
                if hashlib.file_digest(src,'sha1').hexdigest() != digest:
                    raise ValueError('wrong archive checksum')
            total = 0
            for row in scan(members(path), english, seen, pictures):
                writer.writerow(dict(archive=name, **row))
                total += 1
            if total != count:
                raise ValueError('incomplete state inventory')
            dst.flush()
            print(name, total, flush=True)
    (output/'incomplete.csv').rename(output/'states.csv')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archives', type=Path)
    cli.add_argument('english', type=Path)
    cli.add_argument('output', type=Path)
    cli.add_argument('--screens', action='store_true')
    cli.add_argument('--fetch', action='store_true')
    args = cli.parse_args()
    if args.fetch:
        acquire(args.archives)
    with args.english.open(encoding='utf-8-sig') as source:
        review(args.archives, {r['Code'] for r in csv.DictReader(source)}, args.output, args.screens)
