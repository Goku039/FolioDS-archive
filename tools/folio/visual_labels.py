"""Independent screen observations for disposable DS progress captures."""
from collections import Counter
from pathlib import Path
import json
import re


class VisualLabels:
    """Match several fixed RGB anchors per visible state. Never read game RAM."""

    def __init__(self, spec):
        self.width,self.height=spec["size"]
        if not all(type(n) is int and 0<n<=4096 for n in (self.width,self.height)):
            raise ValueError("bad frame size")
        self.tolerance=spec.get("tolerance",0)
        if type(self.tolerance) is not int or not 0<=self.tolerance<=16:
            raise ValueError("bad tolerance")
        self.rules=[]
        for rule in spec["states"]:
            label=rule["label"]
            if not (label is None or type(label) is int or
                    (type(label) is str and re.fullmatch(r"[\w .-]{1,48}",label))):
                raise ValueError("invalid label")
            anchors={}
            for x,y,rgb in rule["pixels"]:
                if (type(x) is not int or type(y) is not int or not 0<=x<self.width or not 0<=y<self.height
                        or not re.fullmatch("[a-fA-F0-9]{6}",rgb) or (x,y) in anchors):
                    raise ValueError("invalid anchor")
                anchors[x,y]=bytes.fromhex(rgb)
            if len(anchors)<3:
                raise ValueError("need multiple distinct landmarks")
            self.rules.append((label,anchors))
        if not self.rules:
            raise ValueError("no labels")

    def read(self, frame, stride=4):
        if stride not in (3,4) or len(frame)!=self.width*self.height*stride:
            raise ValueError("unexpected pixel layout")
        found=[]
        for label,anchors in self.rules:
            for (x,y),rgb in anchors.items():
                i=(y*self.width+x)*stride
                if any(abs(frame[i+k]-rgb[k])>self.tolerance for k in range(3)):
                    break
            else:
                found.append(label)
        # An unknown frame is never a negative control. Only an explicit
        # reviewed null rule can identify a known menu or loading screen.
        return (len(found)==1,found[0] if len(found)==1 else None)


def sample(session, labels, screen, *, allow_negative=False):
    """Use three stable observations including one after capture."""
    ok, label=labels.read(screen())
    if not ok or (label is None and not allow_negative):
        return False
    def stable():
        if labels.read(screen())!=(True,label):
            raise ValueError("unrecognised or changing screen")
        return label
    session.sample(stable)
    return True


def write_sessions(out,code,revision,mode,train,check):
    """Write a new discovery manifest after independent runs. Never publish snapshots."""
    if (not re.fullmatch("[A-Z0-9]{4}",code) or type(revision) is not int or not 0<=revision<=255
            or mode not in ("counter","state","flag") or not train or not check or set(train)&set(check)):
        raise ValueError("invalid capture identity or sessions")
    counts=Counter(k for group in train.values() for k,_ in group)
    held={k for group in check.values() for k,_ in group if k is not None}
    if None in counts or set(counts)!=held or len(counts)<2 or min(counts.values())<2:
        raise ValueError("insufficient repeated observations or independent coverage")
    if mode=="flag" and len(counts)!=2:
        raise ValueError("need two flag states")
    for k in counts:
        if mode=="counter" and (type(k) is not int or not 0<=k<=0xffffffff):
            raise ValueError("invalid counter")
        if mode!="counter" and (type(k) is not str or not re.fullmatch(r"[\w .-]{1,48}",k)):
            raise ValueError("invalid state name")
    out=Path(out)
    seen=set()
    for sessions in (train,check):
        for name,rows in sessions.items():
            if not rows or not name:
                raise ValueError("empty session")
            for _,filename in rows:
                path=(out/filename).resolve()
                if (out.resolve() not in path.parents or path in seen or path.suffix!=".ram"
                        or path.stat().st_size!=4194304):
                    raise ValueError("invalid snapshot")
                with path.open("rb") as f:
                    f.seek(0x3ffe0c)
                    if f.read(4)!=code.encode("ascii"):
                        raise ValueError("wrong game")
                    f.seek(0x3ffe1e)
                    if f.read(1)!=bytes([revision]):
                        raise ValueError("wrong revision")
                seen.add(path)
    if len(seen)>128:
        raise ValueError("split large sessions")
    path=out/"samples.json"
    with path.open("x",encoding="utf8") as f:
        json.dump(dict(code=code,revision=revision,mode=mode,train=train,check=check),f)
    return path
