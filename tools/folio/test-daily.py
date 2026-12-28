"""Drive the actual library with a minimal layout and disposable DS inventory."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parents[2]
binary = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix="folio-daily-") as tmp:
    root = Path(tmp)
    data, roms = root/"data", root/"roms/nds"
    data.mkdir()
    roms.mkdir(parents=True)
    theme = root/"daily.json"
    tab = dict(x=430, y=0, w=95, h=60, onTap="do:shelf:daily",
               fill="=folioDaily?'#ee4411':'#333333'")
    layout = dict(name="Daily test", folioDS=True, base="light", behavior=dict(dailyCartridge=True),
                  input=dict(library=dict(l="shelf:prev", r="shelf:next", b="back", a="launch",
                                          right="next", y="fav")),
                  screens=dict(home=dict(top=[],bottom=[]), library=dict(top=[],bottom=[tab])))
    theme.write_text(json.dumps(layout))
    def run(script, date="2026-12-31T12:00", size="640x480"):
        clock = dt.datetime.fromisoformat(date).replace(tzinfo=dt.timezone.utc)
        env = dict(os.environ, BANANA_ROOT=tmp, BANANA_DS_ROOT=tmp, BANANA_RUN=tmp,
                   TZ="UTC", BANANA_FAKE_NOW=str(int(clock.timestamp())))
        proc = subprocess.run([binary, "--headless", str(root/"check-"), "--size", size,
            "--assets", repo/"ui/assets/rnds", "--banana", repo/"ui/assets/banana",
            "--systems", repo/"system/rootfs/etc/banana/systems.conf", "--roms", root/"roms",
            "--data", data, "--theme", theme, "--script", "games nds; "+script],
            env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=20)
        assert proc.returncode==0, proc.stdout
        return proc.stdout

    def pick(date):
        output=run("lib nds 1; press l",date)
        pos=re.search(r"press l: used, view 1 sys \d+ game (\d+)",output)
        assert pos and ".Hidden.nds" not in output, output
        return int(pos[1])

    for name in ("A","B","C",".Hidden"):
        (roms/(name+".nds")).write_bytes(bytes(4096))
    last=pick("2026-12-31T00:01")
    assert last==pick("2026-12-31T23:59")
    assert (last+1)%3==pick("2027-01-01T00:00")
    assert (pick("2028-02-28")+1)%3==pick("2028-02-29")==((pick("2028-03-01")-1)%3)
    for size in ("640x480","1024x768"):
        output=run("lib nds 1; shot all; press l; shot key; press b; shot back; "
                   "touch 1 477 28; shot tap; press b; press l; press a",size=size)
        def shot(name):
            return (root/f"check-{name}-bot.png").read_bytes()
        assert shot("all")==shot("back")!=shot("key")==shot("tap"),output
        assert re.search(r"press b: used, view 1 sys \d+ game 1",output),output
        assert "press a: used, view 2" in output and f"game {last}" in output.split("press a:")[-1],output
    print("PASS daily selection, rollover, touch, cancel, launch and both panel sizes")
    (data/"settings.conf").write_text("parental = on\n")
    (data/"parental.conf").write_text("pin = "+"a"*64+"\n")
    (data/"parental-games.txt").write_text("nds/B.nds\n")
    output=run("lib nds 0; press l; press y; press b; press r; press l")
    assert "games nds: [B.nds]" in output and "press l: used" in output,output
    assert (data/"favorites.txt").read_text().strip()=="nds/B.nds"
    (data/"settings.conf").write_text("parental = on\nparental_minutes = 1\n")
    (data/"playtime.txt").write_text(dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")+" 60\n")
    output=run("lib nds 0; shot limit; touch 1 477 28")
    assert "touch 477 28: unused" in output,output
    (data/"settings.conf").write_text("shelf.nds = hide\n")
    output=run("lib favorites 0; shot hidden; touch 1 477 28")
    assert "games nds: not on the shelf" in output and "touch 477 28: unused" in output,output
    (data/"settings.conf").write_text("")
    for name in ("A","B","C"):
        (roms/(name+".nds")).unlink()
    output=run("lib favorites 0; shot empty; touch 1 477 28")
    assert "touch 477 28: unused" in output,output
    print("PASS single allowed game, favorites, play limit, hidden system and empty inventory")
