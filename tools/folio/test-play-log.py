"""Exercise the generated second Home page with synthetic, local play records."""
import datetime
import json
import os
import re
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
    # Public audit themes normally draw the paper with solid shapes. Exercise
    # the same cold texture load as Classic, without needing the private pack.
    paper=layout["components"]["paper"]["children"]
    if not any(node.get("src") for node in paper):
        Image.new("RGB",(64,48),"#d1d6db").save(root/"fixture-paper.png")
        paper.append(dict(src="fixture-paper.png",x=0,y=0,w=640,h=480,fit="fill"))
    # Probe the view model independently of fonts, glyphs and translations.
    checks = ["play.size==6 && play.total=='1h 4m'", "play.title=='A' && play.time=='7s'",
              "play.title=='B' && play.plays=='9'", "play.title=='F' && play.time=='0s'",
              "play.0.name=='C' && play.0.value=='1h 1m'", "play.0.name=='B' && play.0.value=='9'",
              "play.0.name=='D' && play.0.value=='01/01/2026'", "play.size==0 && play.total=='0s'",
              "play.size==1 && play.0.name=='B' && play.total=='2m'"]
    checks += ["play.tracker && play.mark=='Cleared' && play.cleared",
               "play.tracker && play.filter=='Next Up' && play.size==0",
               "play.tracker && play.filter=='Cleared' && play.size==1 && play.title=='A'",
               "play.calendar && play.day=='01/01/2026' && play.title=='D' && play.dayCount==3",
               "play.day=='12/31/2025' && play.size==2 && play.title=='B'",
               "play.day=='01/01/1970' && play.size==3 && play.title=='A'",
               "play.pins && play.size==4 && !play.pinned",
               "play.picker && play.size==6 && play.slot==1",
               "play.pins && play.pinned && play.title=='C'",
               "play.pins && play.title=='Unavailable' && play.0.value==''",
               "play.tracker && play.error && play.mark=='Unmarked'",
               "play.calendar && play.dayCount==2 && play.title=='B' && play.size==1",
               "play.calendar && play.dayCount==0 && play.size==0",
               "play.picker && play.size==0", "play.tracker && play.size==0",
               "play.pins && play.title=='B'", "play.tracker && play.mark=='Unmarked'",
               "play.calendar && play.day=='01/01/2026' && play.d04s && play.d04p && play.d04n=='1'"]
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
    def first_frame(first,settled):
        for side in ("top","bot"):
            expected=(root/f"v-{settled}-{side}.png").read_bytes()
            assert (root/f"v-{first}-{side}.png").read_bytes()==expected,(w,first,side)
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
        out=run(enter+"snap firstTime;shot alpha;press down;shot game;press r;shot last;press l;frame;touch 1 135 170;shot tap;"
                "press a;shot time;touch 1 530 450;shot count;press a;shot recent;press a;shot wrap;"
                "touch 1 70 450;shot back;press b;shot main;press a;shot button;touch 1 606 450;shot end")
        for i,name in enumerate(["alpha","alpha","game","last","time","count","recent"]):
            check(name,i)
        first_frame("immediate","extra")
        first_frame("firstTime","alpha")
        assert shot("alpha")==shot("wrap") and shot("game")==shot("tap"),out
        assert shot("extra")==shot("back")==shot("button")!=shot("first"),out
        assert shot("main")==shot("end")!=shot("extra"),out
        assert len({shot(n) for n in ("alpha","game","last","time","count","recent")})==6
        assert stats.read_text()==original
    more="touch 1 600 450;frame;"
    tracker=more+"touch 1 180 230;frame;"
    pins=more+"touch 1 300 350;frame;"
    def library(out,index):
        assert "view 2" not in out and re.search(r"view 1 sys \d+ game "+str(index)+r"\b",out),out

    choices=data/"folio-choices.tsv"
    days=data/"folio-days.tsv"
    history="20251231\tB.nds\n20251231\tC.nds\n20251231\tC.nds\n20260215\t.Hidden.nds\n20260401\tMissing.nds\n"
    days.write_text(history)
    for w in [640,1024]:
        if choices.exists():
            choices.unlink()
        out=run(more+"press down;press left;press a;press a;press a;press a;shot cleared;"
                "press x;shot filter;touch 1 220 445;frame;press x;shot marked;press y")
        check("cleared",9)
        check("filter",10)
        check("marked",11)
        library(out,0)
        assert choices.read_text()=="M3\tA.nds\n"
        run(more+"touch 1 180 230;snap firstTracker;shot saved;touch 1 460 24;shot pageTwo;touch 1 370 24;frame;"
            "touch 1 550 450;shot undo;press b;shot moreBack")
        check("pageTwo",3)
        first_frame("firstTracker","saved")
        check("saved",9)
        check("undo",25)
        assert choices.read_text()==""
        out=run(more+"touch 1 420 230;snap firstCalendar;shot newest;press l;shot older;press left;shot oldest;"
                "press r;frame;touch 1 180 170;frame;press a")
        first_frame("firstCalendar","newest")
        for name,i in [("newest",12),("newest",26),("older",13),("oldest",14)]:
            check(name,i)
        library(out,2)
        assert days.read_text()==history
        run(more+"press down;press down;press a;snap firstPins;shot pins;press a;snap firstPicker;shot picker;"
            "press down;press b;shot cancel;press x;frame;touch 1 150 240;frame;touch 1 555 450;shot pin")
        first_frame("firstPins","pins")
        first_frame("firstPicker","picker")
        check("pins",15)
        check("picker",16)
        check("cancel",15)
        check("pin",17)
        assert shot("pins")==shot("cancel")
        assert choices.read_text()=="P0\tC.nds\n"
        library(run(pins+"press a"),2)
        run(pins+"touch 1 225 450;frame;press down;press a;shot replaced;touch 1 400 450;shot removed")
        check("replaced",24)
        check("removed",15)
        assert choices.read_text()==""
        assert stats.read_text()==original and (data/"favorites.txt").read_text()=="nds/B.nds\n"
    choices.write_text("P0\tC.nds\nM3\tA.nds\n")
    (data/"settings.conf").write_text("parental = on\n")
    (data/"parental.conf").write_text("pin = "+"a"*64+"\n")
    (data/"parental-games.txt").write_text("nds/B.nds\n")
    run(enter+"shot parent")
    check("parent",8)
    out=run(pins+"press a;shot unavailable;press b;frame;touch 1 400 220;shot restricted")
    check("unavailable",18)
    check("restricted",20)
    assert "view 1" not in out and "view 2" not in out
    (data/"settings.conf").write_text("shelf.nds = hide\n")
    run(enter+"shot hidden")
    check("hidden",7)
    run(tracker+"shot noTracker;press b;frame;touch 1 400 220;shot noDays;"
        "press b;frame;touch 1 200 350;shot noPins;press x;shot emptyPicker")
    for name,i in [("noTracker",23),("noDays",21),("noPins",18),("emptyPicker",22)]:
        check(name,i)
    (data/"settings.conf").write_text("")
    choices.write_text("M2\tB.nds\ntruncated")
    run(tracker+"press a;shot failure")
    check("failure",19)
    assert choices.read_text()=="M2\tB.nds\ntruncated"
    # A quick launch failure is not a play. A qualifying end retains the
    # old known day and records the actual new end day only once.
    game=roms/"D.nds"
    run(f"launchpath {game};gameend 4")
    assert days.read_text()==history
    run(f"launchpath {game};gameend 9")
    def recorded_day():
        stamp=next(line.split("\t")[3] for line in stats.read_text().splitlines() if line.startswith("nds/D.nds\t"))
        return datetime.datetime.fromtimestamp(int(stamp),datetime.timezone.utc).strftime("%Y%m%d")
    observed={"20260101",recorded_day()}
    run(f"launchpath {game};gameend 5")
    observed.add(recorded_day())
    matches=[line.split("\t")[0] for line in days.read_text().splitlines() if line.endswith("\tD.nds")]
    assert matches==sorted(observed),matches
    days.write_text("20260229\tC.nds\n")
    run(f"launchpath {game};gameend 8")
    assert days.read_text()=="20260229\tC.nds\n", "Invalid history must be preserved"
    print("PASS Session threshold, prior play, local days, duplicates and invalid history")
    print("PASS Tracker stamp/filter, play days, shortcuts, cancellation, persistence, invalid data, library jumps")
    print("PASS Home geometry, play totals, four sort orders, touch, D-pad, paging, Back, empty and restricted libraries")
