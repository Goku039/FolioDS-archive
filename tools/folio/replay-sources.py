"""Join local TASVideos API metadata to the English queue. Never downloads games."""
import argparse
import csv
from collections import Counter, defaultdict
from io import BytesIO
import json
from pathlib import Path
import re
from time import sleep
from urllib.request import Request, urlopen
from zipfile import ZipFile


def fetch(folder):
    """Optional developer-only request. Never send the user's library or filenames."""
    folder.mkdir(mode=0o700,parents=True,exist_ok=False)
    for kind in ("games","publications","submissions"):
        for page in range(1,51):
            url=f"https://tasvideos.org/api/v1/{kind}?Systems=DS&PageSize=100&CurrentPage={page}"
            if kind=="publications":
                url+="&ShowObsoleted=true"
            request=Request(url,headers={"User-Agent":"FolioDS/1.0 (offline replay metadata research)"})
            with urlopen(request,timeout=20) as response:
                raw=response.read(4*1024*1024+1)
            if len(raw)>4*1024*1024:
                raise ValueError("oversized metadata page")
            rows=json.loads(raw)
            if not isinstance(rows,list) or len(rows)>100:
                raise ValueError("unexpected API response")
            (folder/f"{kind}-{page}.json").write_bytes(raw)
            sleep(0.6)
            if len(rows)<100:
                break
        else:
            raise ValueError("pagination limit reached")


def pages(folder, kind):
    files = list(folder.glob(kind + "-*.json"))
    if not files:
        raise ValueError("need paged TASVideos metadata for " + kind)
    ids = {}
    for path in sorted(files):
        for row in json.loads(path.read_text(encoding="utf8")):
            if row["id"] in ids:
                raise ValueError("overlapping metadata pages")
            ids[row["id"]] = row
    return ids


def clean(value):
    text = " ".join(str(value or "").split())
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def catalogue(dat, queue):
    with queue.open(encoding="utf-8-sig", newline="") as src:
        english = {r["Code"]:r for r in csv.DictReader(src)}
    result = defaultdict(set)
    for line in dat.read_text(encoding="utf-8-sig").splitlines():
        match = re.search(r'rom \( name "(.+)\.nds".*? md5 (\w+) sha1 (\w+) serial "(\w{4})"', line)
        if not match:
            continue
        name, md5, sha, code = match.groups()
        if code in english and name in english[code]["Records"].split(" / "):
            result[sha.upper()].add((code, name, md5.upper()))
    if not result:
        raise ValueError("no edition metadata")
    return result, english


def matches(folder, games, english):
    versions = {}
    for game in pages(folder, "games").values():
        for v in game["versions"]:
            if v["systemCode"] == "DS":
                versions[v["id"]] = (game["id"],v)
    pubs = pages(folder, "publications")
    records = pages(folder, "submissions")
    results = []
    for sid, item in sorted(records.items()):
        if item["systemCode"] != "DS" or item["gameVersionId"] not in versions:
            continue
        gid,v = versions[item["gameVersionId"]]
        sha = (v["sha1"] or "").upper()
        if gid != item["gameId"] or not re.fullmatch("[A-F0-9]{40}",sha) or len(games.get(sha,()))!=1:
            continue
        code, name, md5 = next(iter(games[sha]))
        if v.get("md5") and v["md5"].upper() != md5:
            continue
        fmt = item["movieExtension"].lower()
        if fmt not in ("bk2","dsm"):
            continue
        pub = pubs.get(item["publicationId"], {})
        if item["publicationId"] and (pub.get("submissionId")!=sid or pub.get("gameVersionId")!=v["id"]):
            continue
        tags = set(pub.get("tags", []))
        start = item["movieStartType"]
        if start == 0 and "save" not in tags:
            start_label = "Power on"
        elif "save" in tags or start in (1,2):
            start_label = "Check initial save or state"
        else:
            start_label = "Unknown"
        flags = sorted(tags & {"warpbug","warps","skipboss","second_quest","savebugs","1level","demo","bugs"})
        results.append(dict(Code=code,Title=clean(name),Batch=int(english[code]["Batch"]),Guide=english[code]["Guide"],
                            Submission=sid,Status=clean(item["status"]),Superseded="yes" if pub.get("obsoletedById") else "",
                            SyncListed="yes" if item.get("syncedOn") else "",Start=start_label,Flags=" ".join(flags),
                            Run=clean(item["title"]),Emulator=clean(item["emulatorVersion"]),Format=fmt,
                            Frames=int(item["frames"]),URL=f"https://tasvideos.org/{sid}S",SHA1=sha,MD5=md5))
    return sorted(results,key=lambda r:(r["Batch"],r["Code"],r["Submission"]))


def inspect_bk2(path, row):
    # Read text only. Do not extract ZIP members, execute scripts or load save states.
    def member(z, name):
        files = [f for f in z.infolist() if f.filename == name]
        if len(files)!=1 or files[0].file_size > 32*1024*1024:
            raise ValueError("missing, duplicate or oversized member")
        return z.read(files[0])
    if path.stat().st_size > 32*1024*1024:
        raise ValueError("movie too large")
    with ZipFile(path) as z:
        names=z.namelist()
        data=member(z,names[0]) if len(names)==1 and names[0].lower().endswith(".bk2") else path
    with ZipFile(BytesIO(data) if isinstance(data,bytes) else data) as z:
        lines=member(z,"Header.txt").decode("utf-8-sig").splitlines()
        values={}
        for line in lines:
            key,_,val=line.partition(" ")
            if key in ("Platform","SHA1","Core","emuVersion","StartsFromSavestate","StartsFromSaveRam"):
                if key in values:
                    raise ValueError("duplicate movie header key")
                values[key]=val.strip()
        inputs=member(z,"Input Log.txt").splitlines()
    frames=sum(line.startswith(b"|") and line.endswith(b"|") for line in inputs)
    # Some NDS cores label a 32-character MD5 as SHA1.
    identity=values.get("SHA1","").upper()
    if (row["Format"]!="bk2" or values.get("Platform")!="NDS" or
            not identity or identity not in (row["SHA1"],row["MD5"]) or
            not frames or frames!=row["Frames"] or
            inputs[0]!=b"[Input]" or inputs[-1]!=b"[/Input]"):
        raise ValueError("input metadata mismatch")
    return dict(core=values.get("Core"),version=values.get("emuVersion"),frames=frames,
                header_match="MD5" if len(identity)==32 else "SHA1",playback_verified=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("metadata","dat","queue","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--fetch",action="store_true",help="fetch public TASVideos metadata into a new folder")
    parser.add_argument("--inspect",nargs=2,metavar=("SUBMISSION","BK2"))
    args=parser.parse_args()
    if args.fetch:
        fetch(args.metadata)
    rows=matches(args.metadata,*catalogue(args.dat,args.queue))
    if not rows:
        parser.error("no matches")
    if args.inspect:
        sid,path=args.inspect
        row=next((r for r in rows if str(r["Submission"])==sid),None)
        if not row:
            parser.error("no matching release")
        print(json.dumps(inspect_bk2(Path(path),row)))
    with args.output.open("x",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(submissions=len(rows),codes=len({r["Code"] for r in rows}),
                          formats=Counter(r["Format"] for r in rows),statuses=Counter(r["Status"] for r in rows))))
