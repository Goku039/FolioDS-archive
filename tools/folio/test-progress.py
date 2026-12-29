"""No game, saves, network, or external Python dependencies."""
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from progress_session import capture

lab = Path(__file__).with_name("progress-lab.py")
binary, producer, catalog, reader = map(Path, sys.argv[1:])


@contextmanager
def guest(recorder, changed=False):
    with subprocess.Popen([producer, recorder.env["BANANA_COMPANION"], "x" if changed else "ok"],
                          stdout=subprocess.PIPE) as proc:
        try:
            assert proc.stdout.read(1) == b"!"
            yield
        finally:
            proc.terminate()
            proc.wait()


def protocol(root):
    with capture(binary, root/"guest") as rec, guest(rec):
        rec.sample(lambda: 12)
        assert rec.rows == [[12, "guest/000000.ram"]]
        raw = (root / rec.rows[0][1]).read_bytes()
        assert len(raw) == 4194304 and raw[0] == 29 and raw[-1] == 42
        assert all(raw[i] == (i // 7919) % 256 for i in range(1, len(raw), 7919))
        try:
            rec.sample(iter([1, 2]).__next__)
            raise AssertionError("transition accepted")
        except RuntimeError:
            assert len(rec.rows) == 1
    with capture(binary, root/"changed") as rec, guest(rec, True):
        try:
            rec.sample(lambda: 0)
            raise AssertionError("changed header accepted")
        except RuntimeError:
            assert not rec.rows and not list((root/"changed").glob("*.ram"))


def fixture(root, code, mode, values, fault="", width=1):
    folder = root/code
    folder.mkdir()
    train, check = [], []
    stages = list(range(len(values)))
    for i, stage in enumerate(stages*2 + stages[::-1] + [0, None]):
        held = i >= 2*len(values)
        value = values[stage] if stage is not None else (0 if mode == "flag" else 77)
        label = value if mode == "counter" else str(stage)
        ram = bytearray(4194304)
        ram[0x3ffe0c:0x3ffe10] = code.encode()
        ram[0x3ffe1e] = 3 if held and fault == "revision" else 2
        ram[530] = i  # frame-like noise
        if mode == "flag":
            ram[123] = (value << 6) | (i % 2)
        else:
            if stage is None and fault == "menu":
                value = values[0]
            raw = value.to_bytes(width, "little")
            ram[123:123+width] = raw
            # A tempting duplicate that breaks only on the holdout.
            if not held or fault == "alias":
                ram[900:900+width] = raw
            if fault in ("pointer", "outside"):
                pos = 5000 + 64*i
                ptr = 0x02400000 if held and fault == "outside" else 0x02000000+pos
                ram[64:68] = ptr.to_bytes(4, "little")
                ram[123:123+width] = bytes(width)
                ram[pos+17:pos+17+width] = raw
            if held and fault == "moved":
                ram[123:123+width] = bytes(width)
        name = f"{i}.ram"
        (folder/name).write_bytes(ram)
        if stage is None and mode == "flag":
            continue  # no third value on a single bit
        (check if held else train).append([label if stage is not None else None, name])
    if fault == "duplicate":
        check[0][1] = train[0][1]
    if fault == "incomplete":
        check.pop(0)
    meta = dict(mode=mode, code=code, revision=2, train={"play":train}, check={"reload":check})
    if fault == "same":
        meta["check"] = meta["train"]
    if fault == "short":
        (folder/"0.ram").write_bytes(b"")
    if fault in ("pointer", "outside"):
        meta["pointer_window"] = 32
    path = folder / "samples.json"
    path.write_text(json.dumps(meta))
    return path


def replay(root):
    path = fixture(root, "FORC", "counter", [0, 6, 11, 12])
    data = json.loads(path.read_text())
    data["revision"] = 1
    data["pages"] = {"0":"First six stars", "6":"Faster stars", "11":"One star left", "12":"Orchard full"}
    for group in ("train", "check"):
        for rows in data[group].values():
            for label, name in rows:
                with (path.parent / name).open("r+b") as ram:
                    ram.seek(0x3ffe1e)
                    ram.write(b"\x01")
                    ram.seek(0x20000)
                    ram.write(bytes([label or 0,0,0,0,12-label if label is not None else 0,0,0,0,128]))
    for expected in ("pages_pass", "pages_failed"):
        path.write_text(json.dumps(data))
        result = subprocess.run([sys.executable, lab, "--verify-pages", catalog, "--profiles",
                                 "system/rootfs/usr/share/banana/companions/nds", path],
                                text=True, capture_output=True, timeout=60)
        assert result.returncode == int(expected == "pages_failed"), result.stdout + result.stderr
        assert json.loads(result.stdout)["status"] == expected
        data["pages"]["11"] = "Orchard full"


def run(root, files, expected):
    res = subprocess.run([sys.executable, lab, "--profiles", root, *files],
                         capture_output=True, text=True, timeout=60)
    assert res.returncode == expected, res.stderr
    rows = [json.loads(row) for row in res.stdout.splitlines()]
    assert len(rows) == len(files)
    return rows


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    protocol(root)
    replay(root)
    (root/"CNTR-2.tsv").write_text("0200007b 2 500 Stars\n02000384 2 500 Copy\n")
    files = [fixture(root, "CNTR", "counter", [0, 2, 321], width=2),
             fixture(root, "FLAG", "flag", [0, 1]),
             fixture(root, "ENUM", "state", [101, 17, 254]),
             fixture(root, "WIDE", "counter", [0, 1, 100000], width=4),
             fixture(root, "PAIR", "state", [0, 1, 256], width=2)]
    rows = run(root, files, 0)
    assert rows == run(root, files, 0)
    for row, width in zip(rows, [2,1,1,4,2]):
        assert row["status"] == "review" and row["candidate"]["address"] == "0200007b", row
        assert row["candidate"]["width"] == width
    assert rows[0]["fitted"] == 2 and rows[0]["surviving"] == 1
    assert rows[0]["existing_counter_matches"] == [dict(address="0200007b", width=2, field="Stars")]
    assert rows[1]["candidate"]["predicates"] == {"0":"0:64:0:0","1":"0:64:64:64"}
    assert rows[2]["candidate"]["predicates"]["1"] == "0:255:17:17"
    moving = fixture(root, "MOVE", "counter", [3, 12], "pointer")
    outside = fixture(root, "EDGE", "counter", [3, 12], "outside")
    good, bad = run(root, [moving, outside], 1)
    assert good["candidate"]["pointer"] == "02000040" and good["candidate"]["offset"] == 17
    assert bad["status"] == "no_match"
    # Batch draft, then read back with the exact same native reader.
    def expect(path, labels):
        data = json.loads(path.read_text())
        code = data["code"]
        (root/(code+".walk")).write_text(
            f"# codes {code}\n# live {code}-2\n# progress start|2|-|7\n"
            "start|Start|Open the door|Go inside|Look up\n" +
            ("end|End|Exit|Save|Return\n" if len(labels) == 3 else ""))
        data["pages"] = {str(k):"End" if i == 2 else "Start" for i,k in enumerate(labels)}
        path.write_text(json.dumps(data))
        steps = {str(k):dict(next=["Open the door","Go inside","Exit"][i],
                             events=[[],[2,7],[]][i], done=i==1) for i,k in enumerate(labels)}
        path.with_suffix(".steps.json").write_text(json.dumps(steps))

    def exercise(paths, ok, *options):
        proc = subprocess.run([sys.executable, lab, "--profiles", root, "--replay-route", reader,
                               *options, *paths], capture_output=True, text=True, timeout=60)
        assert proc.returncode == int(not ok), proc.stdout + proc.stderr
        assert all(json.loads(r)["status"] == ("replay_pass" if ok else "invalid")
                   for r in proc.stdout.splitlines()), proc.stdout

    with tempfile.TemporaryDirectory() as output:
        batch = [files[0], files[1], moving]
        for path, labels in zip(batch, [[0,2,321],[0,1],[3,12]]):
            expect(path, labels)
        exercise(batch, True, "--draft", output)
        exercise(batch, False, "--draft", output)  # no overwrite
        for file in Path(output).glob("*.track"):
            (root/file.name).write_bytes(file.read_bytes())
        exercise(batch, True)
        # Replay two releases together. Leave uncertain languages out of the run.
        planner = lab.with_name("english-batches.py")
        sessions = root/"inputs"
        sessions.mkdir()
        dat = root/"example.dat"
        def record(name, code, region, lang=""):
            return (f'game (\n name "{name}"\n region "{region}"\n language "{lang}"\n'
                    f' serial "{code}"\n)\n')
        dat.write_text(record("A (USA)", "CNTR","USA","English")+
                       record("Unverified (USA)", "UNKN","USA")+
                       record("Promo (USA) (Promo)", "ADVT","USA","English")+
                       record("B (Europe) (En,Fr)","MOVE","Europe","English / French")+
                       record("C (USA) (Es)","TEST","USA","Spanish")+
                       record("D (Europe)","HOLD","Europe")+
                       record("E (France)","ONLY","France","French")+
                       record("F (USA) (Video)","FILM","USA"))
        original = moving.read_text()
        for path in (batch[0],moving):
            dest = sessions/(path.parent.name+"-2")
            dest.mkdir()
            for file in path.parent.iterdir():
                (dest/file.name).hardlink_to(file)
        def planned(name, ok, selection=("--batch","1"), count=2):
            # Drafts must be outside profiles. In this case the two
            # approved profiles were copied in above, so both are replays.
            output = sessions/name
            proc = subprocess.run([sys.executable,planner,dat,output,*selection,"--sessions",
                                   sessions,"--profiles",root,"--reader",reader],
                                  text=True,capture_output=True,timeout=60)
            assert proc.returncode==int(not ok),proc.stderr
            summary=json.loads(proc.stdout)
            assert summary["codes"]==count and summary["review"]==2
            return (output/"evidence.csv").read_text()
        assert planned("valid",True).count("replay passed")==2
        (sessions/"MOVE-2"/"samples.json").write_text("{}")
        assert "MOVE,2,blocked" in planned("invalid",False)
        both = ("--all-batches","--size","1")
        # A blocked release must not prevent a later batch from running.
        (sessions/"MOVE-2"/"samples.json").write_text(original)
        before = dat.read_text()
        assert planned("both",True,both).count("replay passed")==2
        dat.write_text(record("0 Missing (USA)","NONE","USA","English")+before)
        result = planned("gap",False,both,3)
        assert "NONE,,no captures,1," in result and result.count("replay passed")==2
        assert len((sessions/"gap"/"batches.csv").read_text().splitlines())==4
        dat.write_text(before)
        moving.write_text(original)
        wrong = moving.with_suffix(".steps.json")
        wrong.write_text(wrong.read_text().replace("Go inside","Open the door"))
        exercise([moving], False)
        ambiguous = fixture(root, "TWIN", "counter", [0,3], "alias")
        expect(ambiguous, [0,3])
        exercise([ambiguous], False, "--draft", output)
        assert not (Path(output)/"TWIN-2.track").exists()
        (root/"TWIN-2.tsv").write_text("0200007b 1 99 Stars\n")
        exercise([ambiguous], True, "--draft", output, "--known-field", "Stars")
    # Two releases share prose but use different pointers. The held-out
    # negative is a non-playing scene with a stale, otherwise valid course.
    for code, anchor in (("AMCE",0x1759a0), ("AMCP",0x1759c0)):
        path = fixture(root, code, "state", [0,1])
        data = json.loads(path.read_text())
        data.update(revision=0, pages={"0":"Mushroom / Figure-8 Circuit", "1":"4-Boss / King Boo (5:00)"})
        for group in ("train","check"):
            for rows in data[group].values():
                for label, name in rows:
                    with (path.parent/name).open("r+b") as ram:
                        ram.seek(0x3ffe1e)
                        ram.write(bytes([0]))
                        ram.seek(0x1653ba)
                        ram.write(bytes([1 if label is None else 2]))
                        ram.seek(anchor)
                        ram.write((0x02200000).to_bytes(4,"little"))
                        ram.seek(0x200000)
                        ram.write(bytes([20]))
                        if label == "1":
                            ram.seek(0x200008)
                            ram.write(bytes([4]))
                            ram.seek(0x200054)
                            ram.write(bytes([4,9]))
        path.write_text(json.dumps(data))
        path.with_suffix(".steps.json").write_text(json.dumps({
            "0":{"next":"Start wide and drift into the first long curve."},
            "1":{"next":"Collect coins in groups around the arena."}}))
        subprocess.run([sys.executable,lab,"--profiles","system/rootfs/usr/share/banana/companions/nds",
                        "--replay-route",reader,path],check=True,timeout=60)
    # Exercise the actual packaged inventory routes with independent page
    # labels. Include the other region's flags as a distracting stale save.
    checks = {
        "0": ("Mercay / The mountain pass", "Cut through the bushes. Clear the enemies for a key."),
        "1": ("Ember / Find Astrid", "Clear the basement under Astrid's house. Call through the door."),
        "2": ("Fire / Reach Blaaz", "Curve throws over lava to hit crystals. Stun the rat to get its key."),
    }
    for code, base, other in (("AZEE",0xe9db8,0xe9e18), ("AZEP",0xe9e18,0xe9db8)):
        path = fixture(root,code,"state",[0,1,2])
        data = json.loads(path.read_text())
        data.update(revision=0,pages={k:v[0] for k,v in checks.items()})
        for group in ("train","check"):
            for rows in data[group].values():
                for label, name in rows:
                    with (path.parent/name).open("r+b") as ram:
                        ram.seek(0x3ffe1e)
                        ram.write(bytes([0]))
                        ram.seek(other)
                        ram.write(bytes([5,0,0,0,3]))
                        ram.seek(base)
                        ram.write(bytes([{None:0,"0":1,"1":1,"2":5}[label],0,0,0,
                                         0 if label=="0" else 2]))
        path.write_text(json.dumps(data))
        path.with_suffix(".steps.json").write_text(json.dumps({k:{"next":v[1]} for k,v in checks.items()}))
        subprocess.run([sys.executable,lab,"--profiles","system/rootfs/usr/share/banana/companions/nds",
                        "--replay-route",reader,path],check=True,timeout=60)
    # A title with no .track uses the same native puzzle reader as the device.
    path = fixture(root,"C3JE","state",[0,1])
    data = json.loads(path.read_text())
    data.update(revision=0, pages={"0":"001 / Party Crasher","1":"014 / Find the Station"})
    for group in ("train","check"):
        for rows in data[group].values():
            for label, name in rows:
                with (path.parent/name).open("r+b") as ram:
                    ram.seek(0x3ffe1e)
                    ram.write(bytes([0]))
                    ram.seek(0xfe764)
                    ram.write(bytes([1 if label=="0" else 2]))
                    ram.seek(0xfe764+26)
                    ram.write(bytes([1]))
                    ram.seek(0xfe726)
                    ram.write(bytes([2,int(label=="1")]))  # stale index in the negative
    path.write_text(json.dumps(data))
    steps = {"0":{"next":"Puzzle index / 001 of 168"},"1":{"next":"Puzzle index / 014 of 168"}}
    draft = root/"puzzle-draft"
    for valid in (True,False):
        if not valid:
            steps["1"]["next"] = steps["0"]["next"]
        path.with_suffix(".steps.json").write_text(json.dumps(steps))
        proc = subprocess.run([sys.executable,lab,"--profiles","system/rootfs/usr/share/banana/companions/nds",
                              "--replay-route",reader,"--draft",draft,path],capture_output=True,text=True,timeout=60)
        assert proc.returncode==int(not valid) and not draft.exists(),proc.stderr
        result = json.loads(proc.stdout)
        assert result["status"]==("replay_pass" if valid else "invalid")
        if valid:
            assert result["source"]=="native puzzle index"
    # Replay the same checks with the new retail code layouts on synthetic
    # frames. Independently specify both the heading and the first step.
    for code, revision, base, edits, labels in (
        *((c,0,address,[(0,1,1),(4,0,1)],[
            ("Leaf Storm / Act 2","Take the second route through Leaf Storm."),
            ("Egg Hammer","Choose the boss of Zone 1.")])
            for c,address in (("ASCE",0x2c4690),("ASCP",0x2c4690),("ASCJ",0x2c46b0))),
        *((c,r,address,[(0,1,1),(1,0,1)],[
            ("1-2 / Hit the M Blocks!","Keep Mario on for the M Blocks."),
            ("1-3 / Mario's Fleet Feet","Run with Mario to get beyond the big Tap-Tap.")])
            for c,r,address in (("AYWE",0,0xeca84),("AYWE",1,0xecd14),
                                ("AYWP",0,0xecb64),("AYWP",1,0xece14))),
        *((c,0,0xa800c,[(0,1,31)],[
            ("File 1 / Collect stars","Open Mission and pick an athlete with empty stars."),
            ("File 1 / Rival ready","Find an athlete with five stars but no emblem.")])
            for c in ("AY9E","AY9P")),
        ("AS2X",0,0x166da0,[(i*20,1,int(i==0)) for i in range(13)],[
            ("14 / Final Showdown","Move past Ock's jumps. Watch for falling rocks after the warning."),
            ("2 / Convict Caper","Sweep the rooftops for escaped prisoners. Drop to the streets too.")]),
        ("YAAE",0,0x22e408,[(0,4,9)],[
            ("Quest / A-5","Break all 3 yellow blocks."),
            ("Quest / B-5","Break all 4 yellow blocks.")]),
        ("ANOP",0,0x615d0,[(0,19,39),(4,19,39)],[
            ("Chapter 3","As you enter the Bronze Hall, D will remember more about Franny. You cannot go any farther as D will want to go to the art room at the lower right door."),
            ("Epilogue (1/8)","In this chapter you do not need to examine items or solve mysteries. When you leave the cave with D, head to the beach. There, a short scene with Ashley will take place.")]),
        ("AP2P",0,0x3d4274,[(0,1,2)],[
            ("Phazon Mines","Aim for the Omega Pirate and keep the ball in play."),
            ("Phendrana Drifts","Hit Thardus with the ball to break down his defenses.")]),
        *((c,0,address,[(0,first,second)],[
            ("Bolivia / Tiwanaku","Climb through the ruins toward the stone dais."),
            ("Peru / Return to Paraiso","Meet Anaya in town and fight through the ambush.")])
            for c,address,first,second in (("AL8E",0x14943d,1,2),("AL8P",0xd56c8,6,14))),
        ("ASNP",0,0xc8cd0,[(100,10,10),(0,0,1)],[
            ("Puzzle 1 / 5 x 5","Start at row 2, column 3, counting the grey rim."),
            ("Puzzle 2 / 5 x 7","Start at row 2, column 4, counting the grey rim.")]),
        ("ANWP",0,0xf7645,[(0,1,1),(1,0,1),(2,0,1)],[
            ("Chapter 1 / Taz","Start with the three numbered events. Learn the route before pushing."),
            ("Chapter 2 / Ender","Clear events 1 to 3. Watch where the leading car brakes.")]),
        ("AMHP",1,0xe845c,[(0,2,2),(1,45,46)],[
            ("Celestial Gateway","Save in the gunship. Scan the door control and enter the archives."),
            ("Helm Room","Use the Scan Visor on the panels to learn about the installation.")]),
        *((c,0,address,[(0,1,31)],[
            ("Green Grounds / Stage 1","Team minimum 1. Rainbow medal 3 of 5."),
            ("Green Grounds / Stage 2","Team minimum 2. Rainbow medal 1 of 3.")])
            for c,address in (("TADE",0x2fcbc4),("TADP",0x2fc224)))
    ):
        with tempfile.TemporaryDirectory(dir=root) as scratch:
            path = fixture(Path(scratch),code,"state",[0,1])
            data = json.loads(path.read_text())
            data.update(revision=revision,pages={str(i):r[0] for i,r in enumerate(labels)})
            for group in ("train","check"):
                for rows in data[group].values():
                    for label,name in rows:
                        with (path.parent/name).open("r+b") as ram:
                            ram.seek(0x3ffe1e)
                            ram.write(bytes([revision]))
                            if label is not None:
                                for offset,a,b in edits:
                                    ram.seek(base+offset)
                                    ram.write(bytes([a if label=="0" else b]))
            path.write_text(json.dumps(data))
            path.with_suffix(".steps.json").write_text(json.dumps(
                {str(i):{"next":r[1]} for i,r in enumerate(labels)}))
            subprocess.run([sys.executable,lab,"--profiles","system/rootfs/usr/share/banana/companions/nds",
                            "--replay-route",reader,path],check=True,timeout=60)
    faults = ["alias", "moved", "menu", "revision", "duplicate", "incomplete", "same", "short"]
    files = [fixture(root, f"T00{i}", "counter", [0, 3], fault) for i, fault in enumerate(faults)]
    rows = run(root, files + [files[0]], 1)
    assert [r["status"] for r in rows] == ["ambiguous", "no_match", "no_match"] + ["invalid"]*5 + ["ambiguous"], rows
    assert all("candidate" not in r for r in rows)
    print("PASS DS capture, state transitions, independent validation, 6 field cases and 9 rejection cases")
