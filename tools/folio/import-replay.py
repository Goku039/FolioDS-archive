"""Pair locally replayed BK2 frames with independently reviewed visual labels."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile
from visual_labels import VisualLabels, write_sessions


def fingerprint(movie, identity, length):
    with ZipFile(movie) as z:
        for filename, limit in (("Header.txt",32768),("Input Log.txt",64*1024*1024)):
            if z.namelist().count(filename)!=1 or z.getinfo(filename).file_size>limit:
                raise ValueError("unexpected movie container")
        header=z.read("Header.txt").decode("utf-8-sig").splitlines()
        if ("Platform NDS" not in header or
                [v[5:].strip().upper() for v in header if v.startswith("SHA1 ")]!=[identity]):
            raise ValueError("wrong movie identity")
        log=z.read("Input Log.txt").splitlines()
        frames=[row for row in log if row.startswith(b"|") and row.endswith(b"|")]
        if len(frames)!=length or not frames:
            raise ValueError("wrong movie length")
        return sha256(b"\n".join(frames)).digest()


def picture(path, labels):
    from PIL import Image
    with Image.open(path) as im:
        if im.format!="PNG" or im.size!=(labels.width,labels.height):
            raise ValueError("screenshot layout changed")
        return labels.read(im.convert("RGB").tobytes(),3)


def collect(root, spec, runs, read=picture):
    labels=VisualLabels(spec)
    movies=set()
    samples=set()
    groups={"train":{},"check":{}}
    ignored=0
    for split, directory, movie in runs:
        if not re.fullmatch(r"[A-Za-z0-9_-]+",directory):
            raise ValueError("bad session name")
        d=root/directory
        if d.resolve().parent!=root.resolve():
            raise ValueError("expected a local session directory")
        identity,length,filename=(d/"session.txt").read_text().splitlines()
        if (Path(movie).name!=filename or not re.fullmatch(r"(?:[A-F0-9]{32}|[A-F0-9]{40})",identity)
                or identity!=spec["game_hash"].upper()):
            raise ValueError("wrong game")
        digest=fingerprint(movie,identity,int(length))
        if digest in movies or directory in groups[split]:
            raise ValueError("need independent input movies")
        movies.add(digest)
        rows=[]
        for ram in sorted(d.glob("*.ram")):
            if (not re.fullmatch(r"[0-9]{9}",ram.stem) or not 0<int(ram.stem)<int(length)-1
                    or ram.is_symlink() or ram.stat().st_size!=4194304):
                raise ValueError("invalid capture")
            before=read(d/(ram.stem+"-before.png"),labels)
            after=read(d/(ram.stem+"-after.png"),labels)
            known,label=before
            if not known or before!=after or (label is None and split=="train"):
                ignored+=1
                continue
            key=sha256(ram.read_bytes()).digest()
            if key in samples:
                ignored+=1
                continue
            samples.add(key)
            rows.append([label,str(ram.relative_to(root))])
        groups[split][directory]=rows
    if not any(label is None for rows in groups["check"].values() for label,_ in rows):
        raise ValueError("need a recognised negative control in the independent run")
    path=write_sessions(root,spec["code"],spec["revision"],spec["mode"],**groups)
    print(f"{path.name} written, {len(samples)} observations, {ignored} skipped")
    return path


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("spec",type=Path)
    for split in ("train","check"):
        cli.add_argument("--"+split,action="append",nargs=2,required=True,metavar=("SESSION","BK2"))
    args=cli.parse_args()
    collect(args.root,json.loads(args.spec.read_text()),
            [(split,d,Path(m)) for split in ("train","check") for d,m in getattr(args,split)])
