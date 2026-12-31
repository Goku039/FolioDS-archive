"""Run with PYTHONPATH pointing to the patched RAOfflineProxy linux directory."""
from contextlib import contextmanager
from http.client import HTTPResponse
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit
import json
import os
import socket
import sys
import tempfile
import threading

repo = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(repo/'buildroot/package/raofflineproxy'))
import hall


@contextmanager
def local():
    with hall.make_server("Test") as service:
        service.is_online = lambda: False
        thread = threading.Thread(target=service.serve_forever, daemon=True)
        thread.start()
        try:
            yield hall.Hall(service)
        finally:
            service.shutdown()
            thread.join()
            service.storage.close()


def post(agent, action, user="Test", status=200, **args):
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(4)
        s.connect(str(hall.RUN/'ra.sock'))
        body = urlencode(dict(r=action, u=user, t='fixture-token', **args))
        s.sendall((f"POST /dorequest.php HTTP/1.0\r\nUser-Agent: {agent}\r\n"
                   f"Content-Length: {len(body)}\r\n\r\n{body}").encode())
        response = HTTPResponse(s)
        response.begin()
        assert response.status == status, response.status
        if status == 200:
            return json.loads(response.read())


def network_forbidden(*args, **kwargs):
    raise AssertionError("fixture attempted a network connection")


with tempfile.TemporaryDirectory() as tmp, patch('socket.create_connection', network_forbidden), \
        patch('socket.getaddrinfo', network_forbidden), \
        patch('shutil.disk_usage', return_value=SimpleNamespace(free=1<<30)):
    root = Path(tmp)
    hall.RUN = root/'hall'
    hall.DATA = root/'cache'
    hall.ACCOUNTS = root/'accounts.conf'
    hall.TF2 = root/'tf2/roms'
    hall.TF1 = root/'tf1/roms'
    hall.UI = str(Path(sys.argv[1]).resolve())
    os.environ["RAOFFLINEPROXY_CONFIG_DIR"] = str(hall.DATA/'test')
    hall.RUN.mkdir()
    assert not hall.account()[0]
    hall.ACCOUNTS.write_text('ra_user=../../Bad\nra_password=x\n')
    assert not hall.account()[0]
    hall.ACCOUNTS.write_text('ra_user=Test\nra_password=test-password\n')
    cart = hall.TF2/'nds/Race.nds'
    cart.parent.mkdir(parents=True)
    cart.write_bytes(bytes(512))
    (cart.parent/'Outside.nds').symlink_to(hall.ACCOUNTS)
    (hall.RUN/'library').write_text(f'@sd2/Race.nds\t{cart}\n@sd2/Outside.nds\t{cart.parent}/Outside.nds\n')
    assert list(hall.library()) == [("@sd2/Race.nds", cart)]
    from raofflineproxy import flusher, rom_browser, rom_cache, proxy_service
    achievements = [dict(ID=i, Flags=3 if i < 4 else 5, Title=f"Badge {i}", Description="Win\ta\nrace", Points=5)
                    for i in (1, 2, 3, 4)]
    unlocked = [1]
    delivered = []

    def get(url, *args, **kwargs):
        r = parse_qs(urlsplit(url).query)['r'][0]
        payload = dict(gameid=dict(GameID=42), patch=dict(PatchData=dict(ID=42, Title='Race', Achievements=achievements)),
                       achievementsets=dict(GameId=42, Sets=[dict(GameId=42, Type='core', Achievements=achievements)]),
                       unlocks=dict(UserUnlocks=unlocked))[r]
        return json.dumps(dict(Success=True, **payload))

    def send(url, body, **kwargs):
        assert parse_qs(body)['a'] == ['2']
        delivered.append(2)
        unlocked.append(2)
        return 200, "OK", '{"Success":true,"AchievementID":2}'

    with patch.object(rom_browser,'http_get',get), patch.object(rom_cache,'http_get',get), \
            patch.object(proxy_service,'http_post',return_value=(200,'OK','{"Success":true,"User":"Test","Token":"fixture-token"}')):
        with local() as cache:
            cache.scan()
            digest = cache.games['@sd2/Race.nds']
            assert hall.DIGEST.fullmatch(digest)
            cache.server.is_online = lambda: True
            cache.reconnect()
            assert cache.credentials()
            (root/'game.pid').touch()
            cache.download()
            assert cache.stats[digest][0]=='waiting'
            (root/'game.pid').unlink()
            with patch.object(cache.budget, 'remaining', return_value=0):
                cache.download()
                assert cache.stats[digest][0]=='waiting'
            with patch('shutil.disk_usage', return_value=SimpleNamespace(free=10)):
                cache.download()
                assert cache.stats[digest][0]=='waiting'
            cache.download()
            assert cache.stats[digest] == ('ready','1 3 5 15 0'), cache.stats
            cache.server.is_online = lambda: False
            for client in sys.argv[2:]:
                hall.subprocess.run([client, urlencode(dict(r="gameid", m=digest))], check=True, timeout=5,
                                    env=dict(os.environ, FIXTURE_SOCKET=str(hall.RUN/"ra.sock")))
            for agent in ('BananaDS/fixture','SuperDrastic/fixture'):
                assert post(agent,'login2')['Success']
                assert post(agent,'gameid',m=digest)['GameID']==42
                assert post(agent,'achievementsets',m=digest)['Sets'][0]['GameId']==42
                assert post(agent,'patch',g=42)['PatchData']['ID']==42
                assert post(agent,'startsession',g=42,h=0)['Success']
                assert post(agent,'awardachievement',a=2,m=digest,h=0)['Success']
                post(agent,'awardachievement',a=3,m=digest,h=1,status=403)
                post(agent,'login2',user='Other',status=403)
            assert len(cache.db.get_pending_awards())==1
            assert 2 in post(agent,'unlocks',g=42,h=0)['UserUnlocks']
        # Power cycles while an award is queued. Repeated requests from both
        # emulators must never create a second pending record.
        for reboot in range(3):
            with local() as cache:
                cache.scan()
                for client in ('BananaDS/fixture','SuperDrastic/fixture'):
                    assert post(client,'awardachievement',a=2,m=digest,h=0)['Success']
                assert len(cache.db.get_pending_awards())==1
                assert 'Pending' in (hall.RUN/digest).read_text()
        with local() as cache:
            cache.scan()
            assert cache.stats[digest]==('ready','2 3 10 15 1'), cache.stats
            assert 'Pending' in (hall.RUN/digest).read_text()
            cache.server.is_online = lambda: True
            for status in (503,401,503):
                cache.next_flush=0
                with patch.object(flusher,'http_post',return_value=(status,'Unavailable','')) as failed:
                    cache.reconnect()
                    assert failed.called and len(cache.db.get_pending_awards())==1
                    attempts=failed.call_count
                    cache.reconnect()
                    assert failed.call_count==attempts and not delivered
            print("PASS three offline reboots, duplicate requests, expired token and reconnect backoff")
            cache.next_flush = 0
            with patch.object(flusher,'http_post',send):
                # Run one automatic worker iteration after reconnection. End by
                # changing the active user instead of sleeping on a real timer.
                def change_user(seconds):
                    hall.ACCOUNTS.write_text('ra_user=Other\nra_password=other\n')
                with patch('time.sleep', change_user):
                    cache.work()
                post(agent,'login2',status=403)
                hall.ACCOUNTS.write_text('ra_user=Test\nra_password=test-password\n')
                cache.next_flush = 0
                cache.reconnect()
            assert delivered==[2] and not cache.db.get_pending_awards(), delivered
            cache.refresh([digest])
            cache.index()
            assert cache.stats[digest]==('ready','2 3 10 15 0'), cache.stats
            assert 'Earned' in (hall.RUN/digest).read_text()
            assert all('fixture-token' not in path.read_text() and 'test-password' not in path.read_text()
                       for path in hall.RUN.iterdir() if path.is_file())
            cart.unlink()
            (hall.RUN/'library').write_text('')
            cache.scan()
            assert not cache.games and 'Race' not in (hall.RUN/'index').read_text()
print("PASS TF2 hashing, cache budget, low space, game pause, API cache, offline softcore, duplicate, wrong user, hardcore, restart, 503, reconnect, eject")
