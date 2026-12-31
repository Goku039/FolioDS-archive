"""Folio DS adapter for RAOfflineProxy. Only the emulators evaluate triggers."""
import json
import zipfile
import logging
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import tempfile
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlencode

RUN = Path("/run/banana/hall")
DATA = Path("/data/folio-ra")
ACCOUNTS = Path("/data/banana/accounts.conf")
TF1 = Path("/data/roms")
TF2 = Path("/run/sd2/roms")
UI = "/usr/bin/banana-ui"
API = "/dorequest.php"
CONFIG = {"folio": True, "cache_images": False}
DIGEST = re.compile("[0-9a-f]{32}")


def read(path):
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""


def publish(name, text):
    if read(RUN / name) != text:
        tmp = RUN / (name + ".new")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(RUN / name)


def account():
    fields = {}
    for line in read(ACCOUNTS).splitlines():
        key, _, value = line.partition("=")
        fields.setdefault(key, value)
    user = fields.get("ra_user", "")
    password = fields.get("ra_password")
    token = fields.get("ra_retroarch_token")
    if re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", user) and (password or token):
        return user, {"p": password} if password else {"t": token}
    return "", {}


def library():
    # Only the launcher's filtered manifest. Do not traverse arbitrary files on a card.
    for row in read(RUN / "library").splitlines():
        rel, _, path = row.partition("\t")
        second = rel.startswith("@sd2/")
        base = (TF2 if second else TF1) / "nds"
        game = base / rel.removeprefix("@sd2/")
        if str(game) == path and game.is_relative_to(base) and ".." not in game.parts:
            try:
                if game.resolve() == game and game.is_file():
                    yield rel, game
            except (OSError, RuntimeError):
                continue


def identify(path, folder):
    if path.suffix.lower() not in (".nds", ".dsi", ".zip"):
        return "-"
    # Leave room for save data even when hashing a large compressed cartridge.
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            size = max((f.file_size for f in archive.infolist()), default=0)
        if size > 512 << 20 or shutil.disk_usage(folder).free < size + (160 << 20):
            return "-"
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        proc = subprocess.run([UI, "--folio-ra-hash", str(path), scratch],
                              capture_output=True, timeout=90)
    digest = proc.stdout.decode("ascii", "ignore").strip().lower()
    return digest if proc.returncode == 0 and DIGEST.fullmatch(digest) else "-"


class Requests(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        self.connection.settimeout(10)
        length = self.headers.get("Content-Length", "")
        if self.path != API or not length.isdecimal() or not 0 < int(length) <= 1048576:
            self.send_error(400)
            return
        body = self.rfile.read(int(length)).decode("ascii")
        params = parse_qs(body, keep_blank_values=True)
        users = params.get("u", [self.server.user])
        if (self.server.user != account()[0] or len(users) != 1 or
                users[0].lower() != self.server.user.lower()):
            self.send_error(403)
            return
        action = params.get("r", [""])[0]
        if action == "awardachievement" and "u" not in params:
            self.send_error(403)
            return
        response = None
        if action in ("login", "login2") and not self.server.is_online():
            response = self.server.handle_offline_login(API, body, action)
        if not response:
            response = self.server.process_proxy_request(
                "POST", API, body, {"User-Agent": self.headers.get("User-Agent", "FolioDS/1.0"),
                                    "Content-Type": "application/x-www-form-urlencoded"})
        self.wfile.write(response)
        self.server.changed.set()


def make_server(user):
    # Import only after choosing a profile. The upstream module binds paths at import.
    from raofflineproxy import proxy_service, storage

    class LocalServer(proxy_service.ProxyRuntimeServer):
        address_family = socket.AF_UNIX

        def _proxy_base_url(self):
            # The two clients fetch media separately. Only API calls use our socket.
            return "https://media.retroachievements.org"

        def server_bind(self):
            self.server_address = str(RUN / "ra.sock")
            super().server_bind()

        def handle_error(self, *args):
            pass  # Never log request bodies or credentials.

    (RUN / "ra.sock").unlink(missing_ok=True)
    server = LocalServer(CONFIG, storage.Storage())
    server.user = user
    server.changed = threading.Event()
    server.RequestHandlerClass = Requests
    return server


def clean(field):
    return " ".join(str(field).split())[:512] or "-"


class Hall:
    def __init__(self, server):
        from raofflineproxy import cache_keys, cache_budget, rom_browser, rom_cache, utils
        self.keys, self.budget = cache_keys, cache_budget
        self.browser, self.cache = rom_browser, rom_cache
        self.agent = utils.self_user_agent()
        self.server, self.db, self.user = server, server.storage, server.user
        self.games = {}
        self.stats = {}
        self.pending = 0
        self.retry = {}
        self.next_download = self.next_login = self.next_flush = 0
        self.last_manifest = None
        self.todo = []
        self.fingerprints = {}
        self.online = False
        self.message = ""

    def credentials(self):
        creds = self.db.load_login_credentials()
        if (creds and creds["user"].lower() == self.user.lower()
                and not self.db.is_token_invalid(creds["token"])):
            return creds

    def reconnect(self):
        self.online = self.server.is_online()
        self.message = ""
        if not self.online:
            return
        if not self.credentials() and time.monotonic() >= self.next_login:
            self.next_login = time.monotonic() + 60
            user, auth = account()
            if user != self.user:
                return
            self.server.process_proxy_request("POST", API, urlencode(dict(r="login2", u=user, **auth)),
                                              {"User-Agent": self.agent,
                                               "Content-Type": "application/x-www-form-urlencoded"})
        if not self.credentials():
            self.message = "Check your RetroAchievements login."
            return
        if self.db.get_pending_awards() and time.monotonic() >= self.next_flush:
            self.next_flush = time.monotonic() + 60
            result = self.server.flush_pending_awards()
            if result["skipped_deleted"] or result["skipped_stale"]:
                self.message = "Some unlocks are no longer eligible."
            elif result["pending_remaining"]:
                self.message = "Sync pending. Retrying automatically."
            self.server.changed.set()

    def cached(self, key):
        entry = self.db.get_cache(key)
        return json.loads(entry["responseBody"]) if entry else {}

    def describe(self, digest, pending):
        key = self.keys
        gid = self.cached(key.game_id(digest)).get("GameID")
        if not gid:
            return ("none" if gid == 0 else "waiting", "0 0 0 0 0")
        patch = self.cached(key.patch(gid, self.user)).get("PatchData", {})
        unlocks = self.cached(key.unlocks(gid, self.user))
        if not (patch and unlocks.get("Success") and self.db.get_cache(key.achievementsets(digest, self.user))):
            return "waiting", "0 0 0 0 0"
        earned = set(unlocks.get("UserUnlocks") or [])
        points = total = count = queued = 0
        rows = []
        badges = patch.get("Achievements") or []
        for badge in badges.values() if isinstance(badges, dict) else badges:
            aid = badge.get("ID")
            if badge.get("Flags") != 3 or not isinstance(aid, int) or aid <= 0:
                continue
            value = int(badge.get("Points", 0))
            state = "Earned" if aid in earned else "Pending" if aid in pending else "Locked"
            total += value
            if state != "Locked":
                count += 1
                points += value
                queued += state == "Pending"
            title, desc = clean(badge.get("Title", "")), clean(badge.get("Description", ""))
            # Reuse badge art downloaded by either core. Locked badges keep the DS lock.
            image = ""
            name = str(badge.get("BadgeName", ""))
            if state != "Locked" and re.fullmatch(r"[0-9]{1,12}", name):
                for folder in ("superdrastic/badges", "bananads/ra-badges"):
                    icon = DATA.parent / folder / (name + ".png")
                    if icon.is_file():
                        image = str(icon)
                        break
            rows.append(f"{value} {state}\t{image}\t{title}\t{desc}\n")
        publish(digest, "".join(rows))
        return ("ready" if rows else "none", f"{count} {len(rows)} {points} {total} {queued}")

    def refresh(self, hashes):
        pending = self.cache.pending_unlock_achievement_ids(self.db.get_pending_awards())
        self.pending = len(pending)
        for digest in hashes:
            if DIGEST.fullmatch(digest):
                self.stats[digest] = self.describe(digest, pending)

    def index(self):
        rows = []
        complete = 0
        for rel, digest in self.games.items():
            state, info = self.stats.get(digest, ("unsupported" if digest == "-" else "waiting", "0 0 0 0 0"))
            complete += state == "ready"
            rows.append(f"{digest or '-'} {state} {info}\t{rel}\n")
        state = "Online" if self.online else "Offline"
        status = self.message or f"{state}   -   {complete} of {len(rows)} ready"
        if self.pending and not self.message:
            status = f"{state}   -   {self.pending} pending sync"
        if not self.online and not self.credentials():
            status = "Connect to Wi-Fi to cache achievements."
        publish("index", f"{self.user}\n{status}\n" + "".join(rows))

    def scan(self):
        # Work in small chunks so a large card cannot starve reconnect checks.
        try:
            stat = (RUN / "library").stat()
        except FileNotFoundError:
            return
        stamp = (stat.st_ino, stat.st_mtime_ns)
        if self.last_manifest != stamp:
            files = dict(library())
            self.todo = list(reversed(list(files.items())))
            self.games = dict.fromkeys(files, "")
            self.fingerprints = {k:v for k,v in self.fingerprints.items() if k in files}
            self.last_manifest = stamp
            self.index()
        if not self.todo:
            return
        start = time.monotonic()
        fresh = set()
        while self.todo and time.monotonic() - start < 0.5:
            if account()[0] != self.user or (RUN.parent / "game.pid").exists():
                break
            rel, path = self.todo.pop()
            try:
                meta = path.stat()
                stamp = (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns)
                old, digest = self.fingerprints.get(rel, (None, "-"))
                if stamp != old:
                    digest = identify(path, DATA / self.user.lower())
                    self.fingerprints[rel] = (stamp, digest)
            except (OSError, subprocess.TimeoutExpired, zipfile.BadZipFile):
                digest = "-"
            self.games[rel] = digest
            fresh.add(digest)
        self.refresh(fresh)
        self.index()

    def download(self):
        if (not self.online or time.monotonic() < self.next_download or not self.credentials()
                or (RUN.parent / "game.pid").exists() or self.user != account()[0]):
            return
        if shutil.disk_usage(DATA).free < 160 << 20:
            self.message = "Cache paused. Free space on TF1."
            return
        if self.budget.remaining(self.db) <= 0:
            self.message = "Cache paused. Retrying automatically."
            return
        for digest in dict.fromkeys(self.games.values()):
            if not DIGEST.fullmatch(digest) or self.retry.get(digest, 0) > time.monotonic():
                continue
            entry = self.db.get_cache(self.keys.game_id(digest))
            gid = json.loads(entry["responseBody"]).get("GameID") if entry else None
            if gid:
                entry = self.db.get_cache(self.keys.unlocks(gid, self.user))
            if entry and self.stats[digest][0] != "waiting" and time.time()*1000 - entry["cachedAt"] < (
                    86400000 if gid else self.browser.GAMEID_MISS_TTL_MS):
                self.retry[digest] = time.monotonic() + 3600
                continue
            self.retry[digest] = time.monotonic() + 300
            self.next_download = time.monotonic() + 1
            creds = self.credentials()
            gid = self.browser.fetch_game_id(digest, creds, self.agent, CONFIG, self.db)
            if gid:
                self.budget.charge_game(self.db)
                if self.budget.used(self.db) >= self.budget.CACHE_BURST_GAMES:
                    self.next_download += self.budget.CACHE_PACE_SECONDS
                try:
                    self.cache.cache_game(gid, digest, creds, self.agent, self.db, CONFIG, cache_images=False)
                except self.cache.CacheGameAuthError:
                    self.db.mark_token_invalid(creds["token"])
                    raise
            self.refresh([digest])
            self.index()
            break
        else:
            self.next_download = time.monotonic() + 10

    def work(self):
        check = 0
        while account()[0] == self.user:
            try:
                playing = (RUN.parent / "game.pid").exists()
                if not playing:
                    self.scan()
                if time.monotonic() >= check:
                    check = time.monotonic() + 15
                    self.reconnect()
                    self.index()
                if not playing and self.server.changed.is_set():
                    self.server.changed.clear()
                    self.refresh(set(self.games.values()))
                    self.index()
                if not playing:
                    self.download()
            except Exception:
                self.message = "Cache interrupted. Retrying automatically."
                self.next_download = time.monotonic() + 60
                self.index()
            time.sleep(1)


def main():
    logging.disable(logging.CRITICAL)
    os.umask(0o077)
    (RUN / "index").unlink(missing_ok=True)
    (RUN / "ra.sock").unlink(missing_ok=True)
    for path in RUN.iterdir():
        if DIGEST.fullmatch(path.name):
            path.unlink(missing_ok=True)
    profile = account()
    while not profile[0]:
        time.sleep(3)
        profile = account()
    os.environ["RAOFFLINEPROXY_CONFIG_DIR"] = str(DATA / profile[0].lower())
    with make_server(profile[0]) as server:
        hall = Hall(server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        worker = threading.Thread(target=hall.work, daemon=True)
        worker.start()
        while worker.is_alive() and account() == profile:
            time.sleep(2)
        server.shutdown()
    os.execv(sys.executable, [sys.executable, "-E", "-s", "-B", __file__])


if __name__ == "__main__":
    main()
