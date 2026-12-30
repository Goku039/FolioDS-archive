"""Exercise the native DS scanner on disposable cards and a loopback server."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import fcntl
import os
import re
import runpy
import struct
import subprocess
import sys
import time
import zipfile
import zlib

repo = Path(__file__).resolve().parents[2]
binary = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else repo/'ui/banana-scrape'
requests = []
pause_after_two = None
throttles = {}
outage = False
arrivals = []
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
    def throttle(self, seconds, code=429):
        self.send_response(code)
        if seconds is not None:
            self.send_header('Retry-After', str(seconds))
        self.end_headers()

    def do_GET(self):
        requests.append(self.path)
        arrivals.append(time.monotonic())
        if outage:
            self.throttle(1, 503)
        elif self.path == '/US/Q97E.png' and requests.count(self.path) == 1:
            # Simulate a dropped connection before any HTTP response.
            self.close_connection = True
        elif self.path == '/US/BGTE.png' and requests.count(self.path) == 1:
            self.throttle(1, 503)
        elif throttles.get(self.path):
            self.throttle(throttles[self.path].pop(0))
        elif self.path.startswith('/US/Q0') and pause_after_two and len(requests) == 3:
            self.throttle(pause_after_two)
        elif self.path == '/US/Q99E.png' and requests.count(self.path) == 1:
            self.send_error(502)
        elif self.path in replies:
            code, body = replies[self.path]
            self.send_response(code)
            self.end_headers()
            self.wfile.write(body)
        elif self.path == '/US/RATE.png':
            self.throttle(1)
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

    tdb_wait = root/'cards-GameTDB.until'
    lb_wait = root/'cards-LaunchBox.until'

    def scan(*args, expected=0):
        requests.clear()
        arrivals.clear()
        before = snapshot(first), snapshot(second)
        result = subprocess.run([binary, '--cards', *args], env=dict(env, BANANA_SCRAPE_VERBOSE='1'),
                                capture_output=True, text=True, timeout=25)
        scan.log = result.stderr
        assert result.returncode == expected, scan.log
        assert before == (snapshot(first), snapshot(second))
        assert not (root/'awake.pid').exists()
        return (root/'scrape.status').read_text().strip()

    # Reproduce the two-front pause in either directory order. Resume from
    # the verified local count and never request either saved front again.
    codes = ['Q01E', 'Q02E', 'Q03E', 'Q04E']
    assert not set(codes + ['Q97E', 'Q98E', 'Q99E']).intersection(fronts)
    for code in codes:
        (second/(code+'.nds')).write_bytes(header(code))
    # A competing process must leave the owner's progress and PID alone.
    with (root/'cards.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        (root/'scrape.status').write_text('running 2 4 DS cards|GameTDB')
        (root/'awake.pid').write_text('123')
        subprocess.run([binary, '--cards'], env=env, check=True, timeout=5)
        assert (root/'scrape.status').read_text() == 'running 2 4 DS cards|GameTDB'
        assert (root/'awake.pid').read_text() == '123' and not requests
        (root/'awake.pid').unlink()
    pause_after_two = 3600
    paused = 'done 2 4 cards paused|GameTDB rate limited. Try later.'
    assert scan() == paused, scan.log
    assert len(requests) == 3
    saved = set(requests[:2])
    cards = data/'cache/nds-cards'
    assert len((cards/'index.tsv').read_text().splitlines()) == 2
    stamps = {f: f.stat().st_mtime_ns for f in cards.glob('*.png')}
    assert len(stamps) == 2
    pause_after_two = None
    assert scan() == paused and not requests  # A new process respects the server's long cooldown.
    tdb_wait.unlink()  # Simulate a new boot.
    requests.clear()
    result = subprocess.run([binary, '--cards'], env=dict(env, BANANA_SCRAPE_VERBOSE='1'),
                            check=True, text=True, capture_output=True, timeout=25)
    progress = re.findall(r'^running (\d+) 4 DS cards', result.stderr, re.M)
    assert progress == ['2','3'], result.stderr
    assert (root/'scrape.status').read_text().strip() == 'done 4 4 cards'
    assert len(requests) == 2 and saved.isdisjoint(requests)
    assert all(f.stat().st_mtime_ns == stamp for f,stamp in stamps.items())
    # Reproduce the same pause with a short server delay. No user action,
    # no repeated successful downloads and no reset of the progress count.
    pause_after_two = 1
    env['BANANA_DATA'] = str(root/'fresh')
    (root/'fresh').mkdir()
    assert scan() == 'done 4 4 cards', scan.log
    assert 'running 2 4 DS cards|GameTDB rate limited. Retry in 1s.' in scan.log
    assert len(requests) == 5 and set(requests[:2]).isdisjoint(requests[2:])
    assert requests[2] == requests[3] and arrivals[3] - arrivals[2] >= 1
    assert len(set(requests)) == 4
    pause_after_two = None
    env['BANANA_DATA'] = str(data)
    (second/'Retry.nds').write_bytes(header('Q99E'))
    assert scan() == 'done 5 5 cards'
    assert requests == ['/US/Q99E.png'] * 2
    assert arrivals[1] - arrivals[0] >= 5
    assert 'running 4 5 DS cards|GameTDB HTTP 502. Retry in 5s.' in scan.log
    assert scan() == 'done 5 5 cards' and not requests
    for f in second.glob('*.nds'):
        f.unlink()
    print('Passed two-front pause, cache-first resume, transient retry and offline cache reuse.')

    # A repeat of the hardware symptom. Both providers are unavailable for
    # 32 separate eligible cartridges. Neither attempts nor retries are hits.
    eligible = [k for k in fronts if k.endswith('E') and k.isalnum()][:32]
    assert len(eligible) == 32
    for code in eligible:
        (second/(code+'.nds')).write_bytes(header(code))
    outage = True
    # Either provider can finish last when both timers expire together.
    result = scan(expected=1)
    assert result in {f'error 0 32 DS cards paused|{source} HTTP 503. Try later.'
                      for source in ('GameTDB', 'LaunchBox')}, scan.log
    assert set(re.findall(r'^running (\d+) 32 DS cards', scan.log, re.M)) == {'0'}
    assert len(requests) == 6 and len(set(requests)) == 2, requests
    for path in set(requests):
        hits = [t for t, url in zip(arrivals, requests) if url == path]
        assert len(hits) == 3 and all(b-a >= 1 for a,b in zip(hits,hits[1:]))
    assert not any((cards/(code+'.png')).exists() for code in eligible)
    outage = False
    for marker in (tdb_wait, lb_wait):
        assert marker.read_text().endswith(' 503')
        marker.unlink()
    for f in second.glob('*.nds'):
        f.unlink()
    print('Passed dual provider outage, bounded retries and 0/32 verified artwork.')

    (second/'Drop.nds').write_bytes(header('Q97E'))
    assert scan() == 'done 1 1 cards', scan.log
    assert requests == ['/US/Q97E.png'] * 2 and arrivals[1] - arrivals[0] >= 5
    assert 'running 0 1 DS cards|GameTDB connection failed. Retry in 5s.' in scan.log
    (second/'Drop.nds').unlink()

    # DNS labels over 63 bytes cannot resolve. Bypass proxies and exercise
    # libcurl's resolver error without contacting either real provider.
    (second/'DNS.nds').write_bytes(header('Q98E'))
    old = env.copy()
    env.update(BANANA_SCRAPE_GAMETDB='http://' + 'x'*65 + '.invalid', NO_PROXY='*', no_proxy='*')
    assert scan(expected=1) == 'error 0 1 DS cards paused|GameTDB DNS lookup failed. Try later.', scan.log
    assert not requests and scan.log.count('running 0 1 DS cards|GameTDB\n') == 3
    for wait in (5, 15):
        assert f'GameTDB DNS lookup failed. Retry in {wait}s.' in scan.log
    env = old
    (second/'DNS.nds').unlink()
    print('Passed dropped connection recovery and bounded DNS retries.')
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
    assert scan() == 'done 4 7 cards|GameTDB invalid image.', scan.log
    assert set(re.findall(r'^running (\d+) 7 DS cards', scan.log, re.M)) == {'4'}, scan.log
    assert not (cache/'MISP.png').exists() and not (cache/'BADJ.png').exists()
    (second/'Pause.nds').write_bytes(header('RATE'))
    assert scan().endswith('cards paused|GameTDB rate limited. Try later.'), scan.log
    assert requests.count('/US/RATE.png') == 3 and requests[-1] == '/US/RATE.png'
    assert arrivals[-1] - arrivals[-2] >= 1
    tdb_wait.unlink()
    (second/'Pause.nds').unlink()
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

    # A delayed success must not re-request a corrupt response from the fallback.
    replies[fallback('BGTE')] = 200, png[:-8]
    assert single('BGTE') == 'done 1 1 cards', scan.log
    assert requests == ['/US/BGTE.png', fallback('BGTE'), '/US/BGTE.png']
    assert (cache/'BGTE.png').read_bytes() == png and arrivals[2] - arrivals[0] >= 1
    assert 'running 0 1 DS cards|GameTDB HTTP 503. Retry in 1s.' in scan.log
    replies['/US/APAE.png'] = 404, b''
    replies[fallback('APAE')] = 200, png[:-8]
    assert single('APAE') == 'done 0 1 cards|LaunchBox invalid image.', scan.log
    assert requests == ['/US/APAE.png', fallback('APAE')] and not (cache/'APAE.png').exists()
    replies['/EN/AMCP.png'] = 429, b''
    assert single('AMCP') == 'done 1 1 cards'
    assert requests == ['/EN/AMCP.png', fallback('AMCP')]
    assert 55 < int(tdb_wait.read_text())/1000 - time.monotonic() <= 61
    tdb_wait.unlink()

    # A second limit with no suggested delay backs off for two minutes.
    # Inspect the live countdown without waiting two minutes in every CI run.
    throttles['/US/Q98E.png'] = [1, None]
    (second/'Delayed.nds').write_bytes(header('Q98E'))
    requests.clear()
    with subprocess.Popen([binary, '--cards', 'nds/@sd2/Delayed.nds'], env=env) as proc:
        try:
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                line = (root/'scrape.status').read_text()
                if 'GameTDB rate limited. Retry in 120s.' in line:
                    break
                time.sleep(.03)
            else:
                raise AssertionError(line)
            assert not (root/'awake.pid').exists()
            assert 115 < int(tdb_wait.read_text())/1000 - time.monotonic() <= 121
            assert requests == ['/US/Q98E.png'] * 2
        finally:
            proc.kill()
    (second/'Delayed.nds').unlink()
    tdb_wait.unlink()

    # Only retry the missing source. A primary 404 is conclusive.
    replies['/US/ADAE.png'] = 404, b''
    throttles[fallback('ADAE')] = [1]
    assert single('ADAE') == 'done 1 1 cards', scan.log
    assert requests == ['/US/ADAE.png', fallback('ADAE'), fallback('ADAE')]
    assert arrivals[2] - arrivals[1] >= 1 and 'LaunchBox rate limited. Retry in 1s.' in scan.log

    # Both sources throttle. The earlier one succeeds and cancels the other retry.
    throttles['/US/IPKE.png'] = [8]
    throttles[fallback('IPKE')] = [1]
    assert single('IPKE') == 'done 1 1 cards', scan.log
    assert requests == ['/US/IPKE.png', fallback('IPKE'), fallback('IPKE')]
    assert 1 <= arrivals[2] - arrivals[1] < 8
    assert single('IPKE') == 'done 1 1 cards' and not requests
    tdb_wait.unlink()

    # Keep a terminal cause across a delayed miss from the other source.
    replies['/US/CPUE.png'] = 403, b''
    throttles[fallback('CPUE')] = [1]
    replies[fallback('CPUE')] = 404, b''
    (second/'Custom Name.nds').write_bytes(header('CPUE'))
    assert scan('nds/@sd2/Custom Name.nds', expected=1) == (
        'error 0 1 DS cards paused|GameTDB denied access (403). Try later.'), scan.log
    assert requests == ['/US/CPUE.png', fallback('CPUE'), fallback('CPUE')]
    (second/'Custom Name.nds').unlink()
    print('Passed rate limit countdown, bounded retries, provider independence and failure reasons.')
    # Bulk scan after primary throttling must continue on LaunchBox.
    for id in ('ASME', 'ASMP'):
        (first/(id + '.nds')).write_bytes(header(id))
    replies['/US/ASME.png'] = replies['/EN/ASMP.png'] = (403, b'')
    assert scan().endswith('cards paused|GameTDB denied access (403). Try later.'), scan.log
    assert {fallback('ASME'), fallback('ASMP')} <= set(requests)
    assert sum(p in requests for p in ('/US/ASME.png','/EN/ASMP.png')) <= 1
    assert not list(cache.glob('*.part'))
    print('Passed regional LaunchBox fallback, JPEG conversion, missing art, caching and independent backoff.')
    server.shutdown()
    print('Passed both cards, ZIP, region routing, duplicate IDs, cache repair, 404, bad PNG and rate limits.')
