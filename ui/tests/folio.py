#!/usr/bin/env python3
"""Headless Folio DS regressions. Run after make -C ui host."""
from datetime import datetime, timezone
import os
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
    run("press start; shot groups; press a; shot ds; press up; press a; shot emus; "
        "press a; shot first; press b; press down; press a; shot second; "
        "press b; press b; press b; shot back; press b; frame")
    run("frame; touch 1 320 445; frame; touch 1 100 150; shot tapped")

    def image(name, side="bot"):
        return (folder / f"{name}-{side}.png").read_bytes()

    for side in ("top", "bot"):
        assert image("groups", side) == image("back", side)
        assert image("ds", side) == image("tapped", side)
        assert image("first", side) != image("second", side)
        assert image("emus", side) != image("ds", side)
    run("press start; " + "; ".join(f"shot tab{i}; press right" for i in range(6)) + "; shot wrap")
    assert len({image(f"tab{i}") for i in range(6)}) == 6
    assert image("tab0") == image("wrap")
    run("splash start 0; splash flash 470; splash end 970")
    assert image("start") != image("end")
    assert image("flash", "top") != image("end", "top")

    # A non-DS favorite and a more recent GBA session must stay on disk
    # without taking over the DS card or showing up in search.
    with (data / "favorites.txt").open("a") as fp:
        fp.write("gba/Orchard Tactics.gba\n")
    with (data / "playstats.tsv").open("a") as fp:
        fp.write("gba/Orchard Tactics.gba\t4\t30\t2000000000\n")
    assert "not on the shelf" in run("homeid gba", status=2)
    assert "homeid gba: tile" in run("homeid gba", THEMES / "canvas.json")
    assert "shelf 0, 0 games" in run("search Orchard; press start")
    log = run("search Puzzle; press start; press b; press y; press a; wait 1400; frame")
    assert "shelf 0, 1 games" in log and "Banana Kart DS.nds (system nds)" in log, log
    log = run("press down; press a; press a; wait 1400; frame")
    assert "Peel Quest.nds (system nds)" in log, log
    log = run("press right; press a; press down; press a; wait 1400; frame")
    assert "Peel Quest.nds (system nds)" in log, log
    log = run("wait 600; frame; touch 1 300 350; press down; press a; wait 1400; frame")
    assert "Monkey Puzzle League.nds (system nds)" in log, log
    log = run("wait 600; frame; touch 1 300 105; wait 1400; frame")
    assert "Banana Kart DS.nds (system nds)" in log, log
    assert "touch: key start" in run("frame; touch 1 320 445")
    assert "touch: key select" in run("frame; touch 1 70 445")
    assert "gba/Orchard Tactics.gba" in (data / "favorites.txt").read_text()
    run("wait 1300; shot a; wait 3000; shot b")
    run("wait 1300; shot c", second=1)
    assert (folder / "a-top.png").read_bytes() == (folder / "b-top.png").read_bytes()
    assert (folder / "a-top.png").read_bytes() != (folder / "c-top.png").read_bytes()
    for name in ("playstats.tsv", "favorites.txt"):
        (data / name).write_text("")
    log = run("press a; wait 1400; frame")
    assert "view 1" in log and "launch 0:" not in log, log
    # Empty collections and a fresh card must remain navigable.
    (folder / "roms/nds").rename(folder / "held")
    log = run("press l; press a; press b; press r; press a; press b; press y; press a; frame")
    assert log.count("press a: unused, view 1") == 3, log


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp) / "fixture")
    print("Folio DS headless checks passed")
