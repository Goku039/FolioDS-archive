"""Exercise the generated second Home page with synthetic, local play records."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image

repo = Path(__file__).resolve().parents[2]
binary, theme = (Path(x).resolve() for x in sys.argv[1:])
layout = json.loads(theme.read_text())
home = layout["screens"]["home"]
deck = home["bottom"][0]["children"]
# Both pages render through the same hit boxes. Only their faces change.
assert [(tile["x"], tile["y"], tile["w"], tile["h"], tile["onTap"]) for tile in deck[1:5]] == [
    (82,62,473,113,"do:deck:0"), (82,182,233,113,"do:deck:1"),
    (322,182,233,113,"do:deck:2"), (82,302,473,113,"do:deck:3")]
with Image.open(theme.parent/"classic/home.png") as first, Image.open(theme.parent/"classic/home-extra.png") as second:
    assert first.size == second.size == (1024,768)
    # Check all four outside borders in the native grid, before any scaling.
    for x,y,w,h in [(33,25,190,46),(33,73,94,46),(129,73,94,46),(33,121,190,46)]:
        for left,top,right,bottom in [(x,y,x+w,y+1),(x,y+h-1,x+w,y+h),
                                      (x,y,x+1,y+h),(x+w-1,y,x+w,y+h)]:
            box = tuple(i*4 for i in (left,top,right,bottom))
            assert first.crop(box).tobytes()==second.crop(box).tobytes(),box

with tempfile.TemporaryDirectory(prefix="folio-play-") as folder:
    root=Path(folder)
    roms=root/"roms/nds"
    data=root/"data"
    data.mkdir()
    roms.mkdir(parents=True)
    for child in theme.parent.iterdir():
        if child.is_dir() or child.suffix in (".png",".ttf"):
            (root/child.name).symlink_to(child)
    env=dict(os.environ, BANANA_BOARD="rgds-plus", BANANA_FAKE_NOW="1767225600", TZ="UTC",
             BANANA_DS_ROOT=folder, BANANA_ROOT=folder, BANANA_RUN=folder, BANANA_WIFI="/bin/false")
    # Probe the view model independently of fonts, glyphs and translations.
    checks = ["play.size==6 && play.total=='1h 4m'", "play.title=='A' && play.time=='7s'",
              "play.title=='B' && play.plays=='9'", "play.title=='F' && play.time=='0s'",
              "play.0.name=='C' && play.0.value=='1h 1m'", "play.0.name=='B' && play.0.value=='9'",
              "play.0.name=='D' && play.0.value=='01/01/2026'", "play.size==0 && play.total=='0s'",
              "play.size==1 && play.0.name=='B' && play.total=='2m'"]
    for i,condition in enumerate(checks):
        home["top"].append(dict(x=i*12,y=0,w=10,h=10,fill="=("+condition+")?'#00ff00':'#ff0000'"))
    (root/"fixture.json").write_text(json.dumps(layout))
    def run(script):
        result=subprocess.run([binary,"--headless",root/"v-","--size",f"{w}x{w*3//4}",
             "--assets",repo/"ui/assets/rnds","--banana",repo/"ui/assets/banana",
             "--systems",repo/"system/rootfs/etc/banana/systems.conf","--roms",root/"roms",
             "--data",data,"--theme",root/"fixture.json","--script","wait 550; shot first; "+script],
             env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=30)
        assert result.returncode==0,result.stdout
        return result.stdout
    def shot(name):
        return (root/f"v-{name}-bot.png").read_bytes()
    def check(name,i):
        with Image.open(root/f"v-{name}-top.png") as im:
            assert im.convert("RGB").getpixel((int((12*i+4)*w/640),5))==(0,255,0),(w,name,checks[i])
    enter="touch 1 600 450; snap immediate; shot extra; press a; "
    w=640
    run(enter+"shot empty;press b;shot return")
    check("empty",7)
    assert shot("return")==shot("extra")
    for name in ["A","B","C","D","E","F",".Hidden"]:
        (roms/(name+".nds")).write_bytes(bytes(512))
    stats=data/"playstats.tsv"
    original=("nds/A.nds\t1\t7\t111\nnds/B.nds\t9\t120\t112\nnds/C.nds\t2\t3660\t113\n"
              "nds/D.nds\t3\t60\t1767225600\nnds/.Hidden.nds\t88\t99999\t1777777777\n"
              "nds/Missing.nds\t44\t99999\t1888888888\n")
    stats.write_text(original)
    (data/"favorites.txt").write_text("nds/B.nds\n")
    for w in [640,1024]:
        out=run(enter+"shot alpha;press down;shot game;press r;shot last;press l;frame;touch 1 135 170;shot tap;"
                "press a;shot time;touch 1 530 450;shot count;press a;shot recent;press a;shot wrap;"
                "touch 1 70 450;shot back;press b;shot main;press a;shot button;touch 1 606 450;shot end")
        for i,name in enumerate(["alpha","alpha","game","last","time","count","recent"]):
            check(name,i)
        assert shot("immediate")==shot("extra"), "First frame differs on Home page two"
        assert shot("alpha")==shot("wrap") and shot("game")==shot("tap"),out
        assert shot("extra")==shot("back")==shot("button")!=shot("first"),out
        assert shot("main")==shot("end")!=shot("extra"),out
        assert len({shot(n) for n in ("alpha","game","last","time","count","recent")})==6
        assert stats.read_text()==original
    (data/"settings.conf").write_text("parental = on\n")
    (data/"parental.conf").write_text("pin = "+"a"*64+"\n")
    (data/"parental-games.txt").write_text("nds/B.nds\n")
    run(enter+"shot parent")
    check("parent",8)
    (data/"settings.conf").write_text("shelf.nds = hide\n")
    run(enter+"shot hidden")
    check("hidden",7)
    print("PASS Home geometry, play totals, four sort orders, touch, D-pad, paging, Back, empty and restricted libraries")
