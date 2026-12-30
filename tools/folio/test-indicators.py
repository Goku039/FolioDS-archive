"""Exercise the actual Folio footer generator and the live gauge panel without private assets."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

repo = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(repo / "tools"))
build = runpy.run_path(str(repo / "tools/folio-theme.py"))["cartridge_library"]


def centered(image):
    scale = image.width / 640
    for i, key in enumerate("BYXA"):
        center = 80 + 160*i
        cell = image.crop(tuple(round(a*scale) for a in (center-72,432,center+72,468)))
        # Plate interior contains only the disk, letter and caption.
        ink = cell.convert("L").point(lambda x: 255 if x < 100 else 0).getbbox()
        assert ink and abs(ink[0]+ink[2]-cell.width) <= 6*scale, (key, ink, cell.size)
        diff = ImageChops.difference(cell, Image.new("RGB", cell.size, "#25262b"))
        disk = ImageChops.invert(diff.convert("L").point(lambda x: 255 if x else 0)).getbbox()
        assert disk and abs(disk[1]+disk[3]-cell.height) <= 2, (key, disk)
        assert abs(disk[2]-disk[0]-30*scale) <= 1, (key, disk)
        pad = round(5*scale)
        box = (disk[0]+pad,disk[1]+pad,disk[2]-pad,disk[3]-pad)
        white = cell.crop(box).convert("L").point(lambda x: 255 if x == 255 else 0).getbbox()
        assert white and white[0]+white[2] == box[2]-box[0], (key, white, disk)
        assert white[1]+white[3] == box[3]-box[1], (key, white, disk)


def help_badge(image, cx, cy):
    # Check the first bright shape in the prompt is a full-height keycap.
    # Plain A/Y text on the first line used to leave the lower half blank.
    scale = image.width / 640
    area = image.crop(tuple(round(v*scale) for v in (cx-120,cy-18,cx+120,cy+18)))
    ink = area.convert("L").point(lambda x: 255 if x >= 245 else 0)
    bounds = ink.getbbox()
    assert bounds and abs(bounds[0]+bounds[2]-area.width) <= 6*scale, (cx, bounds)
    left = bounds[0]
    cap = ink.crop((left, 0, left+round(32*scale), area.height)).getbbox()
    assert cap and abs(cap[3]-cap[1]-30*scale) <= 1, (cx, cap)
    assert abs(cap[1]+cap[3]-area.height) <= 2, (cx, cap)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for sub in ("data", "roms/nds"):
        (root/sub).mkdir(parents=True)
    (root/"roms/nds/Fixture.nds").write_bytes(bytes(512))
    layout = dict(name="Indicators", base="light", folioDS=True, icons={}, behavior={},
                  input=dict(library=dict(y="fav")), screens={})
    build(layout, "", True)
    Image.new("RGB", (8, 8), "white").save(root/"fixture.png")
    layout["icons"] = {"classic-grid":"fixture.png", "classic-board":"fixture.png"}
    del layout["screens"]["launch"]
    layout["screens"]["library"]["top"] = []
    layout["screens"]["library"]["bottom"] = layout["screens"]["library"]["bottom"][-4:]
    (root/"layout.json").write_text(json.dumps(layout))
    for w in (640, 1024):
        env = dict(os.environ, BANANA_ROOT=tmp, BANANA_RUN=tmp, BANANA_DS_ROOT=tmp,
                   BANANA_BOARD="rgds-plus", BANANA_WIFI="/bin/false")
        subprocess.run([Path(sys.argv[1]).resolve(), "--headless", root/"v-", "--size", f"{w}x{w*3//4}",
                        "--assets", repo/"ui/assets/rnds", "--banana", repo/"ui/assets/banana",
                        "--systems", repo/"system/rootfs/etc/banana/systems.conf",
                        "--roms", root/"roms", "--data", root/"data", "--theme", root/"layout.json",
                        "--script", "lib nds 0; wait 800; shot one; press y; wait 300; shot two; "
                        "press x; wait 1; wait 800; shot chip; press down; wait 1; wait 450; shot options; "
                        "press b; wait 1; wait 650; battery 63 discharging 3910000 -720000 2520000 4000000 210; "
                        "row Look & sound battery; wait 200; shot meter; "
                        "battery 63 plugged 3910000 -720000 2520000 4000000; shot cable; "
                        "battery 63; shot basic; press y; shot help; press y; shot back; "
                        "press a; shot choices; press b; shot cancel; press y; press b; shot close; "
                        "row Nintendo DS nds_companion; wait 200; shot inactive; press a; shot choose; "
                        "press right; press a; shot active; press a; press left; press a; shot disabled"],
                       env=env, check=True, timeout=30, capture_output=True)
        for name in ("one", "two"):
            centered(Image.open(root/f"v-{name}-bot.png").convert("RGB"))
        assert (root/"v-one-bot.png").read_bytes() != (root/"v-two-bot.png").read_bytes()
        def top(name):
            return (root/f"v-{name}-top.png").read_bytes()
        # The footer changes with focus. The lower panel stays passive.
        assert top("chip") != top("options")
        assert (root/"v-chip-bot.png").read_bytes() == (root/"v-options-bot.png").read_bytes()
        for name in ("chip", "options"):
            board = Image.open(root/f"v-{name}-top.png").convert("RGB")
            for x in (418, 540):
                assert board.getpixel((round((x-10)*w/640), round(461*w/640))) == (37,38,43)
        assert len({top(name) for name in ("meter","cable","basic","help")}) == 4
        assert top("basic") == top("back") == top("cancel") == top("close")
        assert top("choices") != top("basic")
        def bottom(name):
            return (root/f"v-{name}-bot.png").read_bytes()
        assert len({bottom(name) for name in ("inactive", "choose", "active")}) == 3
        assert bottom("inactive") == bottom("disabled")
        assert "nds_companion = off" in (root/"data/settings.conf").read_text().splitlines()
        print("PASS optional Pokémon companion off, on and back off", w)
        meter = Image.open(root/"v-meter-top.png")
        for cx in (250, 510):
            help_badge(meter, cx, 440)
        help_badge(Image.open(root/"v-help-top.png"), 380, 160)
        print("PASS library key alignment, favorite, live battery panel, cable, missing data and help", w)
