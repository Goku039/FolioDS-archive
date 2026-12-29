"""Offline QA for DS progress fields. Never installs a profile."""
import argparse
from collections import Counter
from contextlib import ExitStack
import hashlib
import json
import mmap
from pathlib import Path
import re
import sys
import struct
import subprocess
import tempfile

SIZE = 4 << 20
HEADER = 0x3FFE0C
BASE = 0x02000000
MAX_SEEDS = 32768
MAX_FIELDS = 4096


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def load(path, stack):
    root = path.resolve().parent
    data = json.loads(path.read_text(encoding="utf-8"))
    required = {"code", "revision", "mode", "train", "check"}
    require(type(data) is dict and required <= data.keys() <= required | {"width", "pointer_window", "pages"}, "manifest keys")
    code, rev, mode = data["code"], data["revision"], data["mode"]
    require(type(code) is str and re.fullmatch("[A-Z0-9]{4}", code), "game code")
    require(type(rev) is int and 0 <= rev <= 255, "revision")
    require(mode in ("state", "counter", "flag"), "mode")
    width = data.get("width")
    if "width" in data:
        require(mode != "flag" and type(width) is int and width in (1, 2, 4), "width")
    length = data.get("pointer_window", 0)
    require(type(length) is int and (length == 0 or 4 <= length <= 256), "pointer window")
    sessions, seen, groups = set(), set(), []
    for split in ("train", "check"):
        rows = data[split]
        require(type(rows) is dict and rows, "missing session")
        group = []
        for session, items in rows.items():
            require(session and session not in sessions, "session reused")
            sessions.add(session)
            require(type(items) is list and items, "empty session")
            for item in items:
                require(type(item) is list and len(item) == 2, "sample format")
                label, name = item
                if label is None:
                    require(split == "check", "negative controls belong in check")
                elif mode == "counter":
                    require(type(label) is int and 0 <= label < 1 << (8 * (width or 4)), "counter")
                else:
                    require(type(label) is str and re.fullmatch(r"[\w .-]{1,48}", label), "state name")
                require(type(name) is str and name.endswith(".ram"), "snapshot name")
                file = (root / name).resolve()
                require(root in file.parents and file.is_file() and file.stat().st_size == SIZE, "snapshot path or size")
                require(len(seen) < 128, "split large datasets into smaller experiments")
                with file.open("rb") as f:
                    ram = stack.enter_context(mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ))
                require(ram[HEADER:HEADER+4] == code.encode() and ram[HEADER+18] == rev, "wrong game or revision")
                digest = hashlib.sha256(ram).digest()
                require(digest not in seen, "reused snapshot")
                seen.add(digest)
                group.append((label, ram))
        groups.append(group)
    train, check = groups
    counts = Counter(k for k, _ in train)
    require(len(counts) >= 2 and min(counts.values()) >= 2, "repeat each training state at least twice")
    require(mode != "flag" or len(counts) == 2, "flags require two states")
    require(set(counts) == {k for k, _ in check if k is not None}, "holdout state coverage")
    return f"{code}-{rev}", mode, width, train, check, length, data.get("pages")


def seeds(train):
    # Compute many byte differences in parallel. No Python loop over 4M offsets.
    # A useful field changes between two labels on at least one bit which
    # never changes within ANY training label, even with unrelated activity.
    count = 0
    for start in range(0, len(train[0][1]), 65536):
        refs = {}
        noise = 0
        for key, ram in train:
            chunk = int.from_bytes(ram[start:start+65536], "little")
            noise |= refs.setdefault(key, chunk) ^ chunk
        a, b, *_ = refs.values()
        changed = ((a ^ b) & ~noise).to_bytes(65536, "little")
        for match in re.finditer(rb"[^\x00]", changed):
            count += 1
            require(count <= MAX_SEEDS, "too many differences, vary the training scenes")
            yield start + match.start(), changed[match.start()]


def read(ram, field):
    pos, width, mask = field
    return int.from_bytes(ram[pos:pos+width], "little") & mask


def fit(train, mode, width):
    hits = {}
    if mode == "counter" and not width:
        biggest = max(k for k, _ in train)
        width = next(w for w in (1, 2, 4) if biggest < 1 << (8*w))
    tested = set()
    for offset, changes in seeds(train):
        if mode == "flag":
            fields = ((offset, 1, bit) for bit in (1,2,4,8,16,32,64,128) if bit & changes)
        else:
            fields = ((offset-i, w, (1 << (8*w))-1)
                      for w in ([width] if width else (1, 2, 4)) for i in range(w))
        for field in fields:
            pos, w, _ = field
            if pos < 0 or pos+w > len(train[0][1]) or field in tested:
                continue
            tested.add(field)
            values = {}
            for label, ram in train:
                value = read(ram, field)
                if (mode == "counter" and label != value) or values.setdefault(label, value) != value:
                    break
            else:
                if len(set(values.values())) == len(values):
                    hits[field] = values
                    require(len(hits) <= MAX_FIELDS, "too many candidates, vary the training scenes")
    # Discard padded representations before seeing the holdout. A width
    # inferred from samples is the smallest discriminator, not proof of type.
    if mode == "state" and not width:
        used = {(pos, w) for pos, w, _ in hits}
        hits = {f: v for f, v in hits.items()
                if not any((f[0]+i, w) in used for w in (1, 2) if w < f[1]
                           for i in range(f[1]-w+1))}
    return hits


def window(ram, anchor, length):
    # Only offsets into this immutable guest snapshot. Never a native address.
    pos = int.from_bytes(ram[anchor:anchor+4], "little") - BASE
    if pos % 4 or pos < 0 or pos > SIZE-length:
        return None
    return pos


def discover(train, mode, width, length):
    for field, values in fit(train, mode, width).items():
        yield None, field, values
    if not length:
        return
    # Search single aligned indirections only. Require actual relocation in
    # training so fixed addresses do not get duplicated for every reference.
    scanned = 0
    for i, (address,) in enumerate(struct.iter_unpack("<I", train[0][1])):
        if not (BASE <= address <= BASE+SIZE-length and address % 4 == 0):
            continue
        anchor = 4*i
        offsets = [window(ram, anchor, length) for _, ram in train]
        if None in offsets or len(set(offsets)) < 2:
            continue
        scanned += 1
        require(scanned <= 16384, "too many relocating pointers")
        blocks = [(k, ram[p:p+length]) for (k, ram), p in zip(train, offsets)]
        for field, values in fit(blocks, mode, width).items():
            yield anchor, field, values


def location(anchor, field):
    pos, width, mask = field
    spec = dict(width=width, mask=mask)
    if anchor is None:
        spec.update(address=f"{BASE+pos:08x}")
    else:
        spec.update(pointer=f"{BASE+anchor:08x}", offset=pos)
    return spec


def profile_fields(profile):
    require(profile.stat().st_size <= 4096, "profile size")
    for line in profile.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split(maxsplit=3)
        require(len(parts) == 4, "profile row")
        address, width, limit = int(parts[0], 16), int(parts[1]), int(parts[2])
        require(width in (1, 2, 4) and BASE <= address <= BASE+SIZE-width and
                0 <= limit < (1 << (8*width)), "profile field")
        field = (address-BASE, width, (1 << (8*width))-1)
        yield field, limit, parts[3]


def cross_check(root, game, mode, train, check):
    # Independent, pre-existing numeric profile. Never use it to narrow the search.
    profile = root / (game + ".tsv")
    if not profile.is_file() or mode != "counter":
        return []
    matches = []
    for field, limit, name in profile_fields(profile):
        address, width = BASE + field[0], field[1]
        observed = {k for k, _ in train}
        if max(observed) <= limit and all(
                (read(r, field) not in observed if k is None else read(r, field) == k)
                for k, r in train + check):
            matches.append(dict(address=f"{address:08x}", width=width, field=name))
    return matches


def analyze(path, profiles=None):
    with ExitStack() as stack:
        game, mode, width, train, check, length, _ = load(path, stack)
        fitted = 0
        remaining = []
        for anchor, field, values in discover(train, mode, width, length):
            fitted += 1
            require(fitted <= MAX_FIELDS, "too many candidates")
            for label, ram in check:
                if anchor is not None:
                    pos = window(ram, anchor, length)
                    if pos is None:
                        break
                    ram = ram[pos:pos+length]
                value = read(ram, field)
                if (value in values.values() if label is None else value != values[label]):
                    break
            else:
                remaining.append((location(anchor, field), values))
        status = "review" if len(remaining) == 1 else "ambiguous" if remaining else "no_match"
        result = dict(game=game, mode=mode, status=status, training=len(train), holdout=len(check),
                      negatives=sum(k is None for k, _ in check), fitted=fitted,
                      surviving=len(remaining), alternatives=[spec for spec, _ in remaining[:8]])
        if status == "review":
            spec, values = remaining[0]
            mask = spec["mask"]
            result["candidate"] = dict(spec, predicates={k:f"0:{mask}:{v}:{v}" for k,v in values.items()})
        if profiles is not None:
            result["existing_counter_matches"] = cross_check(profiles, game, mode, train, check)
        return result


def verify_pages(path, profiles, catalog, cases):
    # Expected headings come from the observed scene, never from RAM or
    # from running the matcher. Test the actual C++ matcher on every capture.
    with ExitStack() as stack:
        game, _, _, train, check, _, pages = load(path, stack)
        fields = list(profile_fields(profiles / (game + ".tsv")))
        require(1 <= len(fields) <= 3 and type(pages) is dict, "profile or expected pages")
        rows = []
        for label, ram in train + check:
            heading = "-" if label is None else pages.get(str(label))
            require(type(heading) is str and heading and heading.isprintable(), "missing heading")
            values = []
            for field, limit, _ in fields:
                value = read(ram, field)
                require(value <= limit, "profile field out of range")
                values.append(str(value))
            rows.append(f"{game}\t{','.join(values)}\t{heading}\n")
    with tempfile.TemporaryDirectory() as tmp:
        combined = Path(tmp) / "cases.tsv"
        combined.write_text(cases.read_text(encoding="utf-8").rstrip("\n") + "\n" + "".join(rows),
                            encoding="utf-8")
        run = subprocess.run([catalog.resolve(), profiles, combined], timeout=60,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return dict(game=game, samples=len(rows), status="pages_pass" if not run.returncode else "pages_failed")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifests", nargs="+", type=Path)
    cli.add_argument("--profiles", type=Path, help="cross-check existing .tsv counters independently")
    cli.add_argument("--verify-pages", type=Path, metavar="CATALOG_TEST", help="run the native guide test instead of discovery")
    cli.add_argument("--cases", type=Path, default=Path("tools/folio/guide-cases.tsv"))
    args = cli.parse_args()
    if args.verify_pages and not args.profiles:
        cli.error("--verify-pages needs --profiles")
    failed = False
    for index, path in enumerate(args.manifests, 1):
        try:
            if args.verify_pages:
                result = verify_pages(path, args.profiles, args.verify_pages, args.cases)
            else:
                result = analyze(path, args.profiles)
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
            result = dict(status="invalid", reason=str(error) if type(error) is ValueError else type(error).__name__)
        print(json.dumps(dict(index=index, **result), sort_keys=True), flush=True)
        failed |= result["status"] not in ("review", "pages_pass")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
