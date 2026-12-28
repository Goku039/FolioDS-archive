#!/usr/bin/env python3
"""Exercise the native DS first run with a generated Classic theme and a staged rootfs."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile

p = argparse.ArgumentParser()
p.add_argument("launcher", type=Path)
p.add_argument("rootfs", type=Path)
p.add_argument("theme", type=Path)
p.add_argument("output", type=Path)
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=True)
share = a.rootfs / "usr/share/banana"
palette = [int(rgb, 16) for rgb in re.findall(r"0x([0-9a-f]{6})",
    (Path(__file__).resolve().parents[2]/"ui/src/folio_settings.inc").read_text()
    .split("dsPalette[] = {", 1)[1].split("};", 1)[0])]
assert len(set(palette)) == 16

with tempfile.TemporaryDirectory(prefix="folio-setup-") as tmp:
    base = Path(tmp)
    data = base / "banana"
    for d in (data, base/"roms", base/"run", base/"ds/drastic/config", base/"ds/bananads"):
        d.mkdir(parents=True, exist_ok=True)
    (base/"ds/drastic/config/drastic.cfg").write_text("firmware.username = Dr DraStic\n")
    env = dict(os.environ, BANANA_DS_ROOT=str(base/"ds"), BANANA_RUN=str(base/"run"),
               BANANA_ROOT=str(base), BANANA_WIFI="/bin/false")

    def run(script):
        result = subprocess.run([a.launcher, "--headless", str(a.output/"ds-"), "--size", "640x480",
            "--assets", share/"rnds", "--banana", share/"banana",
            "--systems", a.rootfs/"etc/banana/systems.conf", "--roms", base/"roms",
            "--data", data, "--theme", a.theme, "--script", script],
            env=env, check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(result.stdout)
        if "setupneeded" in script:
            assert "setup finished: home" in result.stdout and "setupneeded: 0" in result.stdout, result.stdout
        return [(s, int(c), int(saved), int(error), int(ask)) for s,c,saved,error,ask in
                re.findall(r"setupstate: slide=(\w+) tint=(\d+) saved=(\d+) error=(\d+) ask=(\d+)", result.stdout)]

    # Tapping between the two buttons must leave the question open.
    assert run("setup;press a;touch 1 320 284;setupstate")[0][4] == 1
    assert run("setup;press a;touch 1 440 284;setupstate")[0][0] == "welcome"
    states = run("setup;shot language;press a;shot question;setupstate;press b;setupstate;"
                 "press a;press right;press a;setupstate;shot welcome;press a;setupstate;shot keyboard;"
                 "press start;setupstate;press b;touch 1 128 177;press x;press down;press a;"
                 "shot input;press start;setupstate;wait 1600;setupstate")
    assert [s[0] for s in states] == ["language","language","welcome","name","name","name","color"], states
    assert states[0][4] == 1 and states[1][4] == 0 and states[4][3] and states[5][2], states
    for path in [base/"ds/bananads/bananads.conf", base/"ds/drastic/config/drastic.cfg"]:
        assert re.search(r"=\s*1Q\s*$", path.read_text(), re.M), path.read_text()

    # Validate every swatch without confirming, then relaunch to check cancellation.
    probes = ["setupat color"]
    for i in range(16):
        probes.extend([f"touch 1 {100+80*(i%4)} {120+80*(i//4)}", "setupstate", f"shot color{i}"])
    states = run(";".join(probes+["press b","setupstate"]))
    assert [s[1] for s in states] == palette + [palette[0]], states
    frames = {(a.output / f"ds-color{i}-bot.png").read_bytes() for i in range(16)}
    assert len(frames) == 16, "All sixteen swatches need distinct rendered previews"
    assert run("setupat color;setupstate")[0][1] == palette[0]
    states = run("setupat color;press right;press right;setupstate;press a;setupstate;shot saved;"
                 "wait 1600;setupstate;shot date")
    assert [s[:3] for s in states] == [("color",palette[2],0),("color",palette[2],1),("date",palette[2],0)], states
    assert (data/"setup-step").read_text().strip() == "date boot"
    # A separate process must load the persisted color and resume at the recorded step.
    states = run("setupat date;setupstate;press a;wait 1600;setupstate;shot time;press a;wait 1600;"
                 "setupstate;shot birthday;press a;wait 1600;setupstate;shot wifi;press b;setupstate;"
                 "press a;wait 1600;setupstate;press start;setupstate;shot timezone;press start;setupstate;"
                 "shot achievements;press start;setupstate;shot art;press b;setupstate;"
                 "press start;setupstate;press a;setupneeded;wait 400;shot home")
    assert [s[0] for s in states] == ["date","time","birthday","wifi","birthday","wifi",
                                      "timezone","retroachievements","boxart","retroachievements","boxart"], states
    assert all(s[1]==palette[2] and not s[3] for s in states)
    assert not (data/"setup-step").exists() and (data/"setup-done").read_text().strip()=="setup 2"
    # A failed marker write must leave Finish available for retry.
    (data/"setup-done").unlink()
    (data/"setup-done.new").mkdir()
    assert run("setupat boxart;press a;setupstate")[0][3]
    assert (data/"setup-step").exists() and not (data/"setup-done").exists()
    (data/"setup-done.new").rmdir()
    for finish in ("setupat boxart;touch 1 320 195", "setupat boxart;press start", "setupat done;press a"):
        run(finish + ";setupneeded")
        assert not (data/"setup-step").exists()
    assert run("setupagain;press b;setupat color;setupstate")[0][1] == palette[2]
    states = run("setupat wifi;touch 1 320 450;setupstate;press b;setupstate")
    assert [s[0] for s in states] == ["timezone","wifi"], states
    states = run("setupat timezone;press right;setupstate;press start;setupstate")
    assert [s[0] for s in states] == ["timezone","retroachievements"]
    assert (data/"setup-step").read_text().strip()=="retroachievements boot"
    assert run("setupat retroachievements;press b;setupstate")[0][0]=="timezone"
    print("Classic setup checks passed")
