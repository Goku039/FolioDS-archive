"""Offline fixtures. No ROM, network, emulator, or production saves."""
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from visual_labels import VisualLabels, sample

here=Path(__file__).parent
sources=runpy.run_path(str(here/"replay-sources.py"))
collect=runpy.run_path(str(here/"import-replay.py"))["collect"]


def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("invalid evidence was accepted")


def rule(label, value):
    return {"label":label,"pixels":[[x,0,("%02x"%value)*3] for x in range(3)]}


spec=dict(size=[3,1],states=[rule(0,30),rule(1,60),rule(None,90)],game_hash='A'*32,
          code='DEMO',revision=0,mode='counter')
labels=VisualLabels(spec)
assert labels.read(bytes([90]*12))==(True,None)
assert labels.read(bytes([31]*12))==(False,None)
conflict=VisualLabels(dict(spec,states=[rule(1,30),rule(0,30)]))
assert conflict.read(bytes([30]*12))==(False,None)
reject(lambda: labels.read(bytes(20)))
assert not sample(None,labels,lambda:bytes([90]*12))
assert not sample(None,labels,lambda:bytes([5]*12))


class Session:
    def sample(self,read):
        read()
        read()


frames=iter([bytes([v]*12) for v in [30,30,60]])
reject(lambda:sample(Session(),labels,lambda:next(frames)))
assert sample(Session(),labels,lambda:bytes([60]*12))


with TemporaryDirectory() as temp:
    root=Path(temp)
    def fixture(split, values, button):
        d=root/split
        d.mkdir()
        movie=root/(split+".bk2")
        (d/"session.txt").write_text("A"*32+"\n20\n"+movie.name+"\n")
        with ZipFile(movie,"w") as z:
            z.writestr('Header.txt',"Platform NDS\nSHA1 "+"A"*32+"\n")
            z.writestr('Input Log.txt','[Input]\n'+('|'+button+'|\n')*20+'[/Input]\n')
        for i,value in enumerate(values,1):
            prefix=d/f"{i:09}"
            for side in ("before","after"):
                pixel=60 if side=="after" and value==31 else 30 if value==31 else value
                (d/(prefix.name+"-"+side+".png")).write_bytes(bytes([pixel]*9))
            with prefix.with_suffix(".ram").open("wb") as f:
                f.truncate(4194304)
                f.write(bytes([i,ord(button)]))
                f.seek(0x3ffe0c)
                f.write(b"DEMO")
        return split,split,movie
    train=fixture("train",[30,30,60,60,31,90,4],"A")
    check=fixture("check",[60,30,90],"B")
    def read(path,labels):
        return labels.read(path.read_bytes(),3)
    def run(recipe):
        return collect(root,recipe,[train,check],read)
    reject(lambda:run(dict(spec,revision=1)))
    reject(lambda:run(dict(spec,game_hash="B"*32)))
    reject(lambda:run(dict(spec,states=spec["states"][:2])))
    original=check[2].read_bytes()
    check[2].write_bytes(train[2].read_bytes())
    reject(lambda:run(spec))
    check[2].write_bytes(original)
    assert not (root/"samples.json").exists()
    data=json.loads(run(spec).read_text())
    assert [k for k,_ in data["train"]["train"]]==[0,0,1,1]
    assert [k for k,_ in data["check"]["check"]]==[1,0,None]
    row=dict(Format="bk2",MD5="A"*32,SHA1="B"*40,Frames=20)
    assert sources["inspect_bk2"](train[2],row)["header_match"]=="MD5"
    reject(lambda:sources["inspect_bk2"](train[2],dict(row,Frames=21)))
    for name,rows in {
        "games":[dict(id=5,versions=[dict(id=7,systemCode="DS",sha1="b"*40,md5="a"*32)])],
        "publications":[],
        "submissions":[dict(id=1,systemCode="DS",gameVersionId=7,gameId=5,movieExtension="bk2",
                            publicationId=None,movieStartType=0,status="Rejected",title="demo",
                            emulatorVersion="test",frames=20)]
    }.items():
        (root/(name+"-1.json")).write_text(json.dumps(rows))
    games={"B"*40:{("DEMO","Demo","A"*32)}}
    queue={"DEMO":dict(Batch=1,Guide="missing")}
    assert sources["matches"](root,games,queue)[0]["Status"]=="Rejected"
    assert not sources["matches"](root,{},queue)
    games["B"*40].add(("XXXX","Wrong release","A"*32))
    assert not sources["matches"](root,games,queue)
print("PASS replay evidence, unknown screens, transitions, controls, independent runs and edition checks")
