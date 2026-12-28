"""Drive the actual library with a minimal layout and disposable DS inventory."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

repo = Path(__file__).resolve().parents[2]
binary = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix="folio-tabs-") as tmp:
    root = Path(tmp)
    data, roms = root/"data", root/"roms/nds"
    data.mkdir()
    roms.mkdir(parents=True)
    theme = root/"library.json"
    tabs = [dict(x=x, y=6, w=w, h=48, onTap="do:shelf:"+name,
                 fill=f"=sys.id=='{name}'?'#ee4411':'#333333'")
            for x,w,name in [(50,158,"nds"), (210,158,"favorites"), (370,153,"recently-played")]]
    layout = dict(name="Shelf test", folioDS=True, base="light",
                  input=dict(library=dict(l="shelf:prev", r="shelf:next", b="back", a="launch",
                                          right="next", y="fav")),
                  screens=dict(home=dict(top=[],bottom=[]), library=dict(top=[],bottom=tabs)))
    theme.write_text(json.dumps(layout))
    def run(script, size="640x480"):
        env = dict(os.environ, BANANA_ROOT=tmp, BANANA_DS_ROOT=tmp, BANANA_RUN=tmp,
                   BANANA_BOARD="rgds-plus", BANANA_WIFI="/bin/false")
        proc = subprocess.run([binary, "--headless", str(root/"check-"), "--size", size,
            "--assets", repo/"ui/assets/rnds", "--banana", repo/"ui/assets/banana",
            "--systems", repo/"system/rootfs/etc/banana/systems.conf", "--roms", root/"roms",
            "--data", data, "--theme", theme, "--script", "games nds; "+script],
            env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=20)
        assert proc.returncode==0, proc.stdout
        return proc.stdout

    for name in ("A","B","C",".Hidden"):
        (roms/(name+".nds")).write_bytes(bytes(4096))
    for size in ("640x480","1024x768"):
        output=run("lib nds 1; shot all; press l; shot recent; press l; shot fav; "
                   "press l; shot wrap; press r; shot favorite; press r; shot recent2; "
                   "press r; shot wrap2; touch 1 477 28; shot tap; touch 1 275 28; shot tapfav; "
                   "touch 1 115 28; shot tapall; press b; lib nds 1; press a",size=size)
        def shot(name):
            return (root/f"check-{name}-bot.png").read_bytes()
        assert len({shot("all"),shot("fav"),shot("recent")})==3, output
        assert shot("all")==shot("wrap")==shot("wrap2")==shot("tapall"),output
        assert shot("fav")==shot("favorite")==shot("tapfav"),output
        assert shot("recent")==shot("recent2")==shot("tap"),output
        assert "press b: used, view 0" in output and ".Hidden.nds" not in output,output
        assert re.search(r"press a: used, view 2 sys \d+ game 1",output),output
    print("PASS three shelves, L/R wrap, touch, Back and normal launch at both resolutions")
    (data/"settings.conf").write_text("parental = on\n")
    (data/"parental.conf").write_text("pin = "+"a"*64+"\n")
    (data/"parental-games.txt").write_text("nds/B.nds\n")
    output=run("lib nds 0; press y; press r; press a")
    assert "games nds: [B.nds]" in output and "press a: used, view 2" in output,output
    assert (data/"favorites.txt").read_text().strip()=="nds/B.nds"
    (data/"settings.conf").write_text("shelf.nds = hide\n")
    output=run("lib favorites 0; shot hidden; touch 1 115 28")
    assert "games nds: not on the shelf" in output and "touch 115 28: unused" in output,output
    (data/"settings.conf").write_text("")
    for name in ("A","B","C"):
        (roms/(name+".nds")).unlink()
    output=run("lib nds 0; press a; press b")
    assert "press a: used, view 2" not in output and "press b: used, view 0" in output,output
    print("PASS favorite, parental allowlist, hidden system and empty inventory")
