"""Exercise the native DS scanner on disposable cards and a loopback server."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import os
import re
import runpy
import struct
import subprocess
import sys
import zipfile
import zlib

repo = Path(__file__).resolve().parents[2]
binary = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else repo/'ui/banana-scrape'
requests = []
replies = {}
fronts = dict(re.findall(r'\{"(....)","([^"]+)"\}', (repo/'ui/src/folio_fronts.inc').read_text()))
assert list(fronts) == sorted(fronts)
assert fronts['AMCE'] != fronts['AMCP']
assert fronts['BGTP'].endswith('.jpg')
generate = runpy.run_path(str(repo/'tools/folio/make-card-index.py'))['build']
sample = dict(Name='Test Game', DatabaseID='1')
cart = dict(DatabaseID='1', Type='Cart - Front', Region='North America', FileName=fronts['AMCE'])
dat = '\ngame (\n name "Test Game (USA)"\n region "USA"\n serial "TSTE"\n)'
assert dict(generate([sample, cart], dat)) == {'TSTE': fronts['AMCE']}
for bad in [dict(Type='Fanart - Cart - Front'), dict(Type='Box - Front'), dict(Region='Europe'),
            dict(FileName='../other.png')]:
    assert not list(generate([sample, {**cart, **bad}], dat))
assert not list(generate([sample, dict(sample, DatabaseID='2'), cart], dat))


def chunk(name, data):
    return struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data))


png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 160, 172, 8, 2, 0, 0, 0))
       + chunk(b'IDAT', zlib.compress(bytes(481 * 172))) + chunk(b'IEND', b''))


class Fronts(BaseHTTPRequestHandler):
    def do_GET(self):
        requests.append(self.path)
        if self.path in replies:
            code, body = replies[self.path]
            self.send_response(code)
            self.end_headers()
            self.wfile.write(body)
        elif self.path == '/US/RATE.png':
            self.send_error(429)
        elif self.path == '/EN/MISP.png':
            self.send_error(404)
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(png[:40] if self.path == '/JA/BADJ.png' else png)


def header(code):
    return bytes(12) + code.encode() + bytes(496)


def snapshot(directory):
    return {p.relative_to(directory): (p.stat().st_mtime_ns, p.read_bytes())
            for p in directory.rglob('*') if p.is_file()}


with TemporaryDirectory() as tmp, HTTPServer(('127.0.0.1', 0), Fronts) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    root = Path(tmp)
    first, second, data = root/'one/nds', root/'two/nds', root/'data'
    for directory in (first, second, data):
        directory.mkdir(parents=True)
    (root/'sd2').write_text(str(second.parent) + '\n')
    env = dict(os.environ, BANANA_SYSTEMS=str(repo/'system/rootfs/etc/banana/systems.conf'),
               BANANA_ROMS=str(first.parent), BANANA_SD2=str(root/'sd2'), BANANA_DATA=str(data),
               BANANA_RUN=str(root), BANANA_SCRAPE_GAMETDB=f'http://127.0.0.1:{server.server_port}',
               BANANA_SCRAPE_LAUNCHBOX_CARDS=f'http://127.0.0.1:{server.server_port}/lb',
               NO_PROXY='127.0.0.1', no_proxy='127.0.0.1')

    def scan(*args):
        requests.clear()
        before = snapshot(first), snapshot(second)
        subprocess.run([binary, '--cards', *args], env=env, check=True, timeout=25)
        assert before == (snapshot(first), snapshot(second))
        assert not (root/'awake.pid').exists()
        return (root/'scrape.status').read_text().strip()

    (first/'Trial.nds').write_bytes(header('AMCE'))
    (first/'Dup.nds').write_bytes(header('AMCE'))
    (first/'Bad.nds').write_bytes(header('../E'))
    (second/'Trial.nds').write_bytes(header('IRBO'))
    with zipfile.ZipFile(second/'Compressed.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('sub/Game.nds', header('ABCP'))
    (second/'media').mkdir()
    (second/'media/old.png').write_bytes(b'existing art')
    cache = data/'cache/nds-cards'
    assert scan('nds/@sd2/Trial.nds') == 'done 1 1 cards'
    assert requests == ['/US/IRBO.png']
    assert scan() == 'done 4 5 cards', requests
    assert sorted(requests) == ['/EN/ABCP.png', '/US/AMCE.png']
    index = (cache/'index.tsv').read_text()
    assert '@sd2/Trial.nds' in index and '@sd2/Compressed.zip' in index
    assert scan() == 'done 4 5 cards' and not requests
    (cache/'AMCE.png').write_bytes(png[:23])
    assert scan() == 'done 4 5 cards' and requests == ['/US/AMCE.png']
    assert (cache/'AMCE.png').read_bytes() == png
    (second/'Missing.nds').write_bytes(header('MISP'))
    (second/'Broken.nds').write_bytes(header('BADJ'))
    assert scan() == 'done 4 7 cards'
    assert not (cache/'MISP.png').exists() and not (cache/'BADJ.png').exists()
    (second/'Pause.nds').write_bytes(header('RATE'))
    assert scan().endswith('cards paused') and requests[-1] == '/US/RATE.png'
    assert not list(cache.glob('*.part'))
    # No public network, even when the main provider refuses requests.
    def fallback(code):
        return '/lb/' + fronts[code]

    def single(code):
        (second/'Custom Name.nds').write_bytes(header(code))
        return scan('nds/@sd2/Custom Name.nds')

    replies['/US/YKWE.png'] = 404, b''
    assert single('YKWE') == 'done 1 1 cards'
    assert requests == ['/US/YKWE.png', fallback('YKWE')]
    assert (cache/'YKWE.png').read_bytes() == png
    assert single('YKWE') == 'done 1 1 cards' and not requests

    # A wrong-format response from GameTDB must not prevent a JPEG fallback.
    jpeg = subprocess.check_output(['convert', '-size', '160x172', 'xc:blue', 'jpg:-'])
    replies['/EN/BGTP.png'] = 200, b'<html>unavailable</html>'
    replies[fallback('BGTP')] = 200, jpeg
    assert single('BGTP') == 'done 1 1 cards' and requests == ['/EN/BGTP.png', fallback('BGTP')]
    assert (cache/'BGTP.png').read_bytes().startswith(png[:8])
    assert single('BGTP') == 'done 1 1 cards' and not requests

    replies['/US/BGTE.png'] = 503, b''
    replies[fallback('BGTE')] = 200, png[:-8]
    assert single('BGTE') == 'done 0 1 cards'
    assert requests == ['/US/BGTE.png', fallback('BGTE')] and not (cache/'BGTE.png').exists()
    replies['/EN/AMCP.png'] = 429, b''
    assert single('AMCP') == 'done 1 1 cards'
    assert requests == ['/EN/AMCP.png', fallback('AMCP')]
    # Bulk scan after primary throttling must continue on LaunchBox.
    for id in ('ASME', 'ASMP'):
        (first/(id + '.nds')).write_bytes(header(id))
    replies['/US/ASME.png'] = replies['/EN/ASMP.png'] = (403, b'')
    assert scan().endswith('cards paused')
    assert {fallback('ASME'), fallback('ASMP')} <= set(requests)
    assert sum(p in requests for p in ('/US/ASME.png','/EN/ASMP.png')) <= 1
    assert not list(cache.glob('*.part'))
    print('Passed regional LaunchBox fallback, JPEG conversion, missing art, caching and independent backoff.')
    server.shutdown()
    print('Passed both cards, ZIP, region routing, duplicate IDs, cache repair, 404, bad PNG and rate limits.')
