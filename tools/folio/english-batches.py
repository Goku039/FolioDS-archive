"""Plan English DS guide batches from a local No-Intro-style DAT. No network."""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess
import sys
from collections import Counter, defaultdict

TOOLS = Path(__file__).resolve().parent
# English editions with no language field in the DAT. Require the whole
# record name as well as the code so a demo or a renamed entry cannot match.
ENGLISH_EDITIONS = set((TOOLS / "english-editions.txt").read_text(encoding="utf-8").splitlines())
REGIONS = {"USA", "United Kingdom", "Australia"}
REJECT = re.compile(r"\((?:Demo|Sample|Video|Proto|Beta|Save Data|Wi-Fi Kiosk|Kiosk|DS Broadcast|Wii Broadcast|"
                    r"WiiWare Broadcast|Wii U Virtual Console|Menu|Auto Demo|Promo|Trailer|Datel Games n' Music)\b", re.I)


def classify(name, languages, regions):
    if REJECT.search(name):
        return "non-retail"
    if re.search(r'\(En(?:[,)-])',name):
        return "listed"
    if languages:
        return "listed" if "English" in languages.split(" / ") else "other"
    if REGIONS.intersection(regions.split(" / ")):
        return "market"
    if regions in ("Europe", "World", "Canada", ""):
        return "review"
    return "other"


def safe(text):
    return "'"+text if text.startswith(("=", "-", "+", "@")) else text


def inventory(dat):
    records = defaultdict(list)
    excluded = Counter()
    for entry in re.split(r"(?m)^game \(", dat)[1:]:
        fields = dict(re.findall(r'(?m)^\s*(\w+) "([^"\r\n]*)"', entry))
        name, code = fields["name"], fields.get("serial", "")
        regions = fields.get("region","")
        reason = classify(name, fields.get("language",""), regions)
        if not re.fullmatch("[A-Z0-9]{4}", code) or code in ("NTRJ", "NTR0"):
            excluded["missing or shared identifier"] += 1
            continue
        if reason not in ("listed","market","review"):
            excluded[reason] += 1
            continue
        if reason in ("market", "review") and f"{code} {name}" in ENGLISH_EDITIONS:
            reason = "curated"
        title = name.split(" (")[0].strip()
        records[code].append((title,name,reason))
    return records, excluded


def coverage():
    html = (TOOLS/"companion-coverage.html").read_text()
    walks = json.loads(re.search(r"(?m)^const walks=(.*);$",html)[1])
    routes = (TOOLS.parents[1]/"ui/src/nds/starter_guide.h").read_text()
    starters = {c for pair in re.findall(r'\{"([A-Z0-9]{4})","([A-Z0-9]{4})",\{',routes) for c in pair}
    def status(code):
        if code in walks:
            revisions, pages = walks[code]
            return ("experimental" if revisions else "manual", pages, " ".join(map(str,revisions)))
        if re.fullmatch("(ADA|APA|CPU|IPK|IPG|IRB|IRA|IRE|IRD)[EO]",code):
            return "native reader","","dynamic"
        if code in ("YKWE","YKWP"):
            return "experimental","","0"
        return ("starter" if code in starters else "missing"),"",""
    return status


def plan(records, size, status):
    groups = defaultdict(list)
    review = []
    for code, rows in sorted(records.items()):
        english = [row for row in rows if row[2] in ("listed", "curated")]
        titles = {title.casefold() for title, _, _ in rows}
        if len(titles) != 1 or not english:
            reason = "title collision" if len(titles) != 1 else "check language"
            if reason == "check language" and any(r[2] == "market" for r in rows):
                reason = "market only"
            review.append([code, reason, safe(" / ".join(r[1] for r in rows))])
            continue
        title, name, reason = min(english,key=lambda x:x[2])
        # A family is a research suggestion only. No ID, address or release
        # permission is inherited from another member.
        groups[(title.casefold(),code[:3])].append([code,safe(title),reason,*status(code),
                                                  safe(" / ".join(row[1] for row in english))])
    batches = []
    for key, rows in groups.items():
        # Completing a guide must not move unrelated titles across batches.
        batches.append((-len(rows), key, rows))
    return [[1+i//size, *row] for i,(_,_,rows) in enumerate(sorted(batches)) for row in rows], review


def run(args):
    records, excluded = inventory(args.dat.read_text(encoding="utf-8-sig"))
    if not records:
        raise ValueError("empty or unrecognized DAT")
    rows, review = plan(records, args.size, coverage())
    if args.batch:
        rows = [r for r in rows if r[0]==args.batch]
    if not rows:
        raise ValueError("no releases in this selection")
    args.out.mkdir(mode=0o700,parents=True,exist_ok=False)
    for filename,header,contents in [
        ("english.csv",["Batch","Code","Title","English evidence","Guide","Pages","Reader revisions","Records"],rows),
        ("review.csv",["Code","Reason","Records"],review)]:
        with (args.out/filename).open("x",encoding="utf-8-sig",newline="") as file:
            writer = csv.writer(file)
            writer.writerow(header)
            writer.writerows(contents)
    print(json.dumps(dict(codes=len(rows),families=len({(r[2].casefold(),r[1][:3]) for r in rows}),
                          batches=len({r[0] for r in rows}),guide=Counter(r[4] for r in rows),
                          language=Counter(r[3] for r in rows),review=len(review),excluded_records=excluded)))
    if not args.sessions:
        return 0
    # The directory must match an independently labelled, release-specific
    # manifest. Keep missing evidence distinct from successful replays.
    pending = {r[1] for r in rows}
    ok = True
    with (args.out/"evidence.csv").open("x",newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["Code","Revision","Result"])
        for code in sorted(pending):
            seen = False
            for path in sorted(args.sessions.glob(code+"-*/samples.json")):
                match = re.fullmatch(code+r"-(0|[1-9][0-9]{0,2})",path.parent.name)
                if not match:
                    continue
                seen = True
                rev = int(match[1])
                try:
                    data = json.loads(path.read_text())
                    if (not isinstance(data,dict) or data.get("code")!=code or
                            data.get("revision")!=rev or rev>255):
                        raise ValueError("wrong release")
                    cmd = [sys.executable, TOOLS/"progress-lab.py","--profiles",args.profiles,
                           "--replay-route",args.reader]
                    if not (args.profiles/(path.parent.name+".track")).exists():
                        cmd.extend(["--draft",args.out/"drafts"])
                    proc = subprocess.run([*cmd,path],capture_output=True,text=True,timeout=120)
                    result = json.loads(proc.stdout)
                    if proc.returncode or result.get("status")!="replay_pass":
                        raise ValueError("failed replay")
                    writer.writerow([code,rev,result["source"]+" replay passed"])
                except (OSError,ValueError,subprocess.TimeoutExpired):
                    writer.writerow([code,rev,"blocked"])
                    ok = False
            if not seen:
                writer.writerow([code,"","no captures"])
                ok = False
    return int(not ok)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dat",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--size",type=int,default=25)
    p.add_argument("--batch",type=int)
    for flag in ("sessions","profiles","reader"):
        p.add_argument("--"+flag,type=Path)
    args = p.parse_args()
    if args.size<1 or (args.batch is not None and args.batch<1):
        p.error("batch and size must be positive")
    if any((args.sessions,args.profiles,args.reader)) and not all((args.sessions,args.profiles,args.reader,args.batch)):
        p.error("replay needs --batch, --sessions, --profiles and --reader")
    sys.exit(run(args))
