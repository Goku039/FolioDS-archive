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
               "play.lab && !play.word.done && play.word.meaning=='' && play.word.used==0 && play.word.draft==''",
               "play.lab && play.word.help && play.word.draft=='QW'",
               "play.lab && play.word.used==1 && play.word.c00=='C' && play.word.kC>0",
               "play.lab && play.word.clue && play.word.used==0",
               "play.tracker && play.error && play.mark=='Unmarked'",
               "play.calendar && play.dayCount==2 && play.title=='B' && play.size==1",
               "play.calendar && play.dayCount==0 && play.size==0",
               "play.lab && play.word.help", "play.tracker && play.size==0",
               "play.lab && play.word.done && !play.word.won && play.word.answer!='' && play.word.meaning!=''", "play.tracker && play.mark=='Unmarked'",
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
        # A row in Play Time and a tile in More overlap. A tap queued with
        # Back must never reinterpret a row number as the new page's action.
        run(enter+"shot list;press b;touch 1 180 230;shot stale;"
            "touch 1 180 230;shot fresh")
        first_frame("stale","extra")
        check("fresh",25)
        run(enter+"shot list;touchdown 1 180 230;press b;frame;touchup 1 180 230;shot held")
        first_frame("held","extra")
    more="touch 1 600 450;frame;"
    tracker=more+"touch 1 180 230;frame;"
    lab=more+"touch 1 300 350;frame;"
    def cues(out):
        return re.findall(r"(?:action|touch) sound: (\w+)",out)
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
        out=run(more+"press down;press down;press a;snap labFirst;shot board;press a;press right;press a;shot draft;"
            "touch 1 530 30;snap tipFirst;shot tip;press a;press b;shot resume;press x;touch 1 245 446;shot erased")
        assert cues(out)==["group","key","scroll","key","group","back","down","down"],out
        # Release outside the key, erase on empty and input under help stay silent.
        out=run(lab+"touchdown 1 71 259;touchup 1 71 80;press x;press r;press l;frame;"
                "press a;press b;frame;touch 1 71 259;frame;touch 1 245 446;frame;touch 1 70 445")
        assert cues(out)==["group","notify","group","back","key","down","back"],out
        first_frame("labFirst","board")
        first_frame("tipFirst","tip")
        check("board",15)
        check("tip",16)
        check("erased",15)
        first_frame("draft","resume")
        # ABLER is accepted as a guess but never drawn as an answer.
        abler=("touch 1 71 259;frame;touch 1 381 337;frame;touch 1 567 259;frame;"
               "touch 1 164 181;frame;touch 1 226 181;frame;touch 1 520 445;frame;")
        out=run(lab+"touch 1 257 337;frame;touch 1 226 181;frame;touch 1 71 259;frame;"
                "touch 1 443 337;frame;touch 1 164 181;frame;press r;shot guessed;press b;shot returned")
        # CRANE might solve the round.
        assert any(cues(out)==["group"]+["key"]*5+[submit,"back"] for submit in ("up","confirm")),out
        check("guessed",17)
        rounds=run(lab+"press y;shot clue;"+abler*6+"snap firstResult;shot result;press l;shot againHelp;"
                 "press b;shot restored;touch 1 520 445;shot newRound;touch 1 70 445;shot left")
        assert cues(rounds)==(["group","fav"]+(["key"]*5+["up"])*5+["key"]*5+
                              ["collapse","group","back","continue","back"]),rounds
        out+=rounds
        first_frame("firstResult","result")
        first_frame("result","restored")
        check("clue",18)
        check("result",24)
        check("againHelp",22)
        check("newRound",15)
        assert shot("left")==shot("returned")
        assert "view 1" not in out and "view 2" not in out
        assert choices.read_text()==""
        assert stats.read_text()==original and (data/"favorites.txt").read_text()=="nds/B.nds\n"
    choices.write_text("P0\tC.nds\nM3\tA.nds\n")
    (data/"settings.conf").write_text("parental = on\n")
    (data/"parental.conf").write_text("pin = "+"a"*64+"\n")
    (data/"parental-games.txt").write_text("nds/B.nds\n")
    run(enter+"shot parent")
    check("parent",8)
    out=run(lab+"touch 1 520 100;shot clueRestricted;press b;frame;touch 1 400 220;shot restricted")
    check("clueRestricted",18)
    check("restricted",20)
    assert "view 1" not in out and "view 2" not in out
    (data/"settings.conf").write_text("shelf.nds = hide\n")
    run(enter+"shot hidden")
    check("hidden",7)
    run(tracker+"shot noTracker;press b;frame;touch 1 400 220;shot noDays;"
        "press b;frame;touch 1 200 350;shot gameOnly;press l;shot helpOnly")
    for name,i in [("noTracker",23),("noDays",21),("gameOnly",15),("helpOnly",22)]:
        check(name,i)
    assert choices.read_text()=="P0\tC.nds\nM3\tA.nds\n"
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
    print("PASS Tracker stamp/filter, play days, word puzzle controls, tutorial and results, cancellation, persistence, invalid data, library jumps")
    print("PASS Home geometry, play totals, four sort orders, touch, D-pad, paging, Back, empty and restricted libraries")

    # Real image worker, generated Classic controls and launcher dispatch.
    # No emulator or copyrighted game data. Red and green identify DSS panels.
    import zlib
    def fingerprint(path):
        info=path.stat()
        return f"{info.st_size}-{info.st_mtime_ns//10**9}-{info.st_mtime_ns%10**9}"
    def session(core,title,state):
        game=roms/(title+".nds")
        return f"{core}\t{fingerprint(game)}_{fingerprint(state)}\t{game.name}\n"
    def pixel(name,side,x,y):
        with Image.open(root/f'v-{name}-{side}.png') as im:
            return im.convert("RGB").getpixel((x*w//640,y*w//640))
    mst=root/"states/nds/A.resume.mst"
    dss=root/"drastic/savestates/B.resume.dss"
    for p in (mst,dss): p.parent.mkdir(exist_ok=True,parents=True)
    mst.write_bytes(b"fixture")
    pic=Path(str(mst)+".pic")
    pic.write_bytes((b'\xff\x00\x00\x00'*49152+b'\x00\xff\xff\x00'*49152))
    dss.write_bytes(b'DraStic-SaveState'.ljust(68,b'\0')+zlib.compress(b'\x00\xf8'*49152+b'\xe0\x07'*49152))
    sessions=data/"folio-switch.tsv"
    journal=data/"folio-review.tsv"
    journal.write_text("20260101\t3600\t1\tA.nds\n20251231\t30\t0\tB.nds\n20260101\t99\t0\t.Hidden.nds\n")
    more="touch 1 600 450;frame;"
    browse=more+"press a;frame;press x;frame;"
    for i,c in enumerate(("play.third","play.review && play.r.total=='1h 0m' && play.r.cleared=='1'",
                          "play.r.page==1 && play.r.previous=='30s'","play.r.period=='Dec 2025' && play.r.total=='30s'",
                          "play.switcher && play.engine=='BananaDS' && play.size==2",
                          "play.switcher && play.size==0","play.showTime && play.switcher")):
        home["top"].append(dict(x=12*i,y=12,w=10,h=10,fill="=("+c+")?'#00ff00':'#ff0000'"))
    (root/"fixture.json").write_text(json.dumps(layout))
    for w in (640,1024):
        run(more+"press down;press right;press right;shot third;press a;wait 500;shot review;"
            "press right;shot highlights;press x;press l;shot dec;press b;shot thirdBack;"
            "press b;frame;touch 1 590 236;shot thirdTouch;touch 1 177 110;wait 500;shot reviewTouch")
        for i,n in enumerate(("third","review","highlights","dec")):
            assert pixel(n,"top",i*12+4,16)==(0,255,0),(w,n)
        assert shot("third")==shot("thirdBack")==shot("thirdTouch")
        assert shot("review")==shot("reviewTouch")
        sessions.write_text(session("bananads","A",mst)+session("superdrastic","B",dss))
        out=run(browse+"shot games;press select;shot times;press right;shot red;press y;shot full;"
                "press y;frame;touch 1 69 201;shot tapGame;press b;shot playBack")
        assert "search open" not in out and "launch 0:" not in out
        for name,i in (("games",4),("times",6),("tapGame",4)):
            assert pixel(name,"top",12*i+4,16)==(0,255,0),(w,name)
        for name,upper,lower in (("games",(0,0,255),(255,255,0)),("red",(255,0,0),(0,255,0))):
            assert pixel(name,"top",320,190)==upper and pixel(name,"bot",320,190)==lower,(w,name)
        assert pixel("full","bot",12,12)==(0,255,0)
        out=run(browse+"press right;press a")
        assert "launch 1:" in out and "/B.nds (system nds)" in out,out
        out=run(f"launchpath {roms/'A.nds'};gameend 0 previous;frame")
        assert "launch 1:" in out,out
        run(browse+"press x;shot removed;press x;shot noGames")
        assert pixel("noGames","top",64,16)==(0,255,0)
        assert not sessions.read_bytes() and mst.exists() and dss.exists() and pic.exists()
        sessions.write_text(session("bananads","A",mst)+session("superdrastic",".Hidden",dss))
        mst.write_bytes(mst.read_bytes()+b'X')
        run(browse+"shot staleGame")
        assert pixel("staleGame","top",64,16)==(0,255,0)
    print("PASS third page, review periods, two-core previews, fullscreen, resume, previous, hide and stale games")
