#!/usr/bin/env python3
"""Headless Folio DS regressions. Run after make -C ui host."""
from datetime import datetime, timezone
import os
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / "ui"
ETC = ROOT / "system/rootfs/etc/banana"
THEMES = ROOT / "system/rootfs/usr/share/banana/themes"
FOLIO = THEMES / "folio-ds.json"


def check(folder):
    subprocess.run(["sh", UI / "tests/fixture.sh", folder], check=True)
    data = folder / "data"
    env = dict(os.environ, TZ="UTC", BANANA_DS_ROOT=str(folder))
    date = datetime(2028, 2, 29, 10, 8, 39, tzinfo=timezone.utc)

    def run(script, theme=FOLIO, second=0, status=0):
        env["BANANA_FAKE_NOW"] = str(int(date.timestamp()) + second)
        cmd = [UI / "banana-ui", "--headless", str(folder) + "/", "--size", "1024x768",
               "--assets", UI / "assets/rnds", "--banana", UI / "assets/banana",
               "--systems", ETC / "systems.conf", "--roms", folder / "roms",
               "--data", data, "--theme", theme, "--script", script]
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=40)
        log = result.stderr
        assert result.returncode == status, log
        return log

    # Folio adds a renderer only. Touch and the pad open the same sections,
    # and backing out of a nested emulator page returns to its parent.
    # The fallback theme has a second four-tile tab and two-column submenus.
    run("press start; press r; shot groups; press a; shot ds; press right; press a; shot first; "
        "press b; shot emus; press down; press a; shot second; "
        "press b; press b; press b; press b; shot back; press b; frame")
    run("frame; touch 1 320 445; frame; touch 1 490 30; frame; touch 1 140 360; shot tapped")

    def image(name, side="bot"):
        return (folder / f"{name}-{side}.png").read_bytes()

    for side in ("top", "bot"):
        assert image("groups", side) == image("back", side)
        assert image("ds", side) == image("tapped", side)
        assert image("first", side) != image("second", side)
        assert image("emus", side) != image("ds", side)
    run("press start; " + "; ".join(f"shot tab{i}; press right" for i in range(4)) +
        "; shot edge; press r; press left; shot folioLeft; " +
        "; ".join(f"shot tab{i}; press right" for i in range(4, 8)) +
        "; shot otherEdge; press l; shot restored")
    assert len({image(f"tab{i}") for i in range(8)}) == 8
    assert image("tab3") == image("edge")
    assert image("tab4") == image("folioLeft") == image("groups")
    assert image("tab7") == image("otherEdge")
    assert image("tab0") == image("restored")
    run("splash start 0; splash flash 470; splash end 970")
    assert image("start") != image("end")
    assert image("flash", "top") != image("end", "top")

    # Keep the original hardware sprites in the image and off the newer
    # isometric asset path. The same images supply Settings and the shelves.
    icons = json.loads(FOLIO.read_text())["icons"]
    for key in ("nds", "gba", "picture", "phone", "moon", "gear", "search", "cart", "recently-played"):
        header = (FOLIO.parent / icons[key]).read_bytes()[:24]
        assert header[16:24] == bytes.fromhex("0000002000000020"), key
    assert "view 1" in run("press a; frame")
    assert "Banana Kart DS.nds (system nds)" in run("press x; wait 1400; frame")

    # A non-DS favorite and a more recent GBA session must stay on disk
    # without taking over the DS card or showing up in search.
    with (data / "favorites.txt").open("a") as fp:
        fp.write("gba/Orchard Tactics.gba\n")
    with (data / "playstats.tsv").open("a") as fp:
        fp.write("gba/Orchard Tactics.gba\t4\t30\t2000000000\n")
    assert "not on the shelf" in run("homeid gba", status=2)
    assert "homeid gba: tile" in run("homeid gba", THEMES / "canvas.json")
    assert "shelf 0, 0 games" in run("search Orchard; press start")
    log = run("search Puzzle; press start; press b; press x; wait 1400; frame")
    assert "shelf 0, 1 games" in log and "Banana Kart DS.nds (system nds)" in log, log
    log = run("press down; press a; press a; wait 1400; frame")
    assert "Peel Quest.nds (system nds)" in log, log
    log = run("press right; press a; press down; press a; wait 1400; frame")
    assert "Peel Quest.nds (system nds)" in log, log
    log = run("wait 600; frame; touch 1 300 105; press down; press a; wait 1400; frame")
    assert "Monkey Puzzle League.nds (system nds)" in log, log
    log = run("wait 600; frame; touch 1 300 350; wait 1400; frame")
    assert "Banana Kart DS.nds (system nds)" in log, log
    assert "touch: key start" in run("frame; touch 1 320 445")
    assert "touch: key select" in run("frame; touch 1 70 445")
    assert "gba/Orchard Tactics.gba" in (data / "favorites.txt").read_text()
    run("wait 1300; shot a; wait 3000; shot b")
    run("wait 1300; shot c", second=1)
    assert (folder / "a-top.png").read_bytes() == (folder / "b-top.png").read_bytes()
    assert (folder / "a-top.png").read_bytes() != (folder / "c-top.png").read_bytes()
    # Favorites must not rewrite system pins. Simulate a card read error
    # using a symlink loop, which even a privileged host cannot read.
    pins = data / "favorite-systems.txt"
    pins.write_text("snes\ngba\n")
    favorites = data / "favorites.txt"
    # Y on Home is a system pin. Enter the library before starring a game.
    run("press a; press y; frame")
    assert pins.read_text() == "snes\ngba\n"
    assert "gba/Orchard Tactics.gba" in favorites.read_text()
    assert "nds/Banana Kart DS.nds" in favorites.read_text()
    saved = favorites.read_bytes()
    favorites.rename(data / "favorites.keep")
    favorites.symlink_to(favorites.name)
    log = run("press a; press y; frame")
    assert "disabling writes" in log and favorites.is_symlink(), log
    favorites.unlink()
    (data / "favorites.keep").rename(favorites)
    # A full or unavailable destination must roll back the on-screen star.
    (data / "favorites.txt.new").mkdir()
    log = run("press a; wait 1000; frame; wait 1000; shot before; press y; wait 1000; shot after")
    assert "favorite unchanged" in log and favorites.read_bytes() == saved, log
    assert image("before") == image("after")
    (data / "favorites.txt.new").rmdir()
    for name in ("playstats.tsv", "favorites.txt"):
        (data / name).write_text("")
    log = run("press a; wait 1400; frame")
    assert "view 1" in log and "launch 0:" not in log, log
    # Empty collections and a fresh card must remain navigable.
    (folder / "roms/nds").rename(folder / "held")
    log = run("press l; press a; press b; press r; press a; press b; press up; press a; press a; frame")
    assert log.count("press a: unused, view 1") == 3, log


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp) / "fixture")
    print("Folio DS headless checks passed")
