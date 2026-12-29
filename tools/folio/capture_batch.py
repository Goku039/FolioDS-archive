"""Acquire DS input movies and collect evidence in separate disposable playbacks."""
import argparse
import csv
from hashlib import sha1
from io import BytesIO
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

HERE = Path(__file__).resolve().parent
inspect = runpy.run_path(str(HERE/'replay-sources.py'))['inspect_bk2']
LIMIT = 32*1024*1024


def eligible(row):
    return (row['Status']=='Published' and row['SyncListed']=='yes' and not row['Flags']
            and not row['Superseded'] and row['Start']=='Power on' and row['Format']=='bk2'
            and re.fullmatch(r'[A-Z0-9]{4}',row['Code']) and row['Submission'].isdecimal()
            and re.fullmatch('[A-F0-9]{40}',row['SHA1']) and 0<int(row['Frames'])<=10000000)


def movie_bytes(raw):
    if len(raw)>LIMIT:
        raise ValueError('movie limit')
    with ZipFile(BytesIO(raw)) as z:
        members = z.infolist()
        if len(members)==1 and members[0].filename.lower().endswith('.bk2'):
            if members[0].file_size>LIMIT:
                raise ValueError('nested movie limit')
            raw = z.read(members[0])
    with ZipFile(BytesIO(raw)) as z:
        allowed = {'Header.txt','Comments.txt','Subtitles.txt','SyncSettings.json','Input Log.txt',
                   'BizState 1.0','BizVersion.txt'}
        if (len(z.namelist())!=len(set(z.namelist())) or set(z.namelist())-allowed
                or sum(m.file_size for m in z.infolist())>LIMIT or 'Header.txt' not in z.namelist()):
            raise ValueError('unexpected movie content')
        for line in z.read('Header.txt').decode('utf-8-sig').splitlines():
            if line.startswith(('StartsFromSavestate ','StartsFromSaveRam ')) and line.split()[-1].lower() not in ('false','0'):
                raise ValueError('not a cold start')
    return raw


def obtain(row, cache, fetch):
    if not eligible(row):
        raise ValueError('not eligible')
    dest = cache/(row['Submission']+'.bk2')
    if not dest.exists():
        if not fetch:
            raise FileNotFoundError(dest)
        url = f"https://tasvideos.org/{row['Submission']}S?handler=Download"
        with urlopen(Request(url,headers={'User-Agent':'FolioDS/1.0 DS replay research'}),timeout=25) as response:
            raw = movie_bytes(response.read(LIMIT+1))
        with tempfile.NamedTemporaryFile(dir=cache) as tmp:
            tmp.write(raw)
            tmp.flush()
            inspect(Path(tmp.name),dict(row,Frames=int(row['Frames'])))
            with dest.open('xb') as out:
                out.write(raw)
        time.sleep(1)
    if dest.is_symlink() or dest.stat().st_size>LIMIT:
        raise ValueError('unexpected movie path')
    movie_bytes(dest.read_bytes())
    info = inspect(dest,dict(row,Frames=int(row['Frames'])))
    if info['core']!='MelonDS' or info['version']!='Version '+re.sub('(?i)^bizhawk ', '', row['Emulator']):
        raise ValueError('unexpected core or emulator version')
    return dest


def acquire(rows,cache,fetch):
    cache.mkdir(mode=0o700,parents=True,exist_ok=True)
    for row in rows:
        if not eligible(row):
            continue
        try:
            yield row,obtain(row,cache,fetch)
        except (OSError,URLError,ValueError,BadZipFile,KeyError,IndexError) as e:
            print(row['Submission'],type(e).__name__,str(e) if isinstance(e,ValueError) else 'unavailable')
            yield row,None


def plan(references,replays):
    with references.open(encoding='utf-8-sig') as src:
        codes = {r['Code'] for r in csv.DictReader(src) if r['GameFAQs DS guide listings']}
    with replays.open(encoding='utf-8-sig') as src:
        return [r for r in csv.DictReader(src) if r['Code'] in codes]


def validate_capture(folder, row, movie, frames, revision):
    from PIL import Image
    identity,length,name = (folder/'session.txt').read_text().splitlines()
    if (identity not in (row['SHA1'],row['MD5']) or name!=movie.name or
            length!=str(row['Frames']) or len(list(folder.glob('*.ram')))!=len(frames)):
        raise ValueError('unexpected playback session')
    for frame in frames:
        prefix = f'{frame:09d}'
        memory = folder/(prefix+'.ram')
        if memory.is_symlink() or memory.stat().st_size!=4194304:
            raise ValueError('invalid RAM size')
        with memory.open('rb') as f:
            f.seek(0x3ffe0c)
            code = f.read(4)
            f.seek(0x3ffe1e)
            if code!=row['Code'].encode('ascii') or f.read(1)!=revision:
                raise ValueError('unexpected in-memory game code')
        for suffix in ('-before.png','-after.png'):
            with Image.open(folder/(prefix+suffix)) as picture:
                if picture.format!='PNG' or picture.width*picture.height>4194304:
                    raise ValueError('invalid screenshot')
                picture.load()


def local_games(folder, rows):
    """Match private local cartridges to input movies without trusting filenames."""
    wanted = {(r['Code'],r['SHA1']) for r in rows if eligible(r)}
    if not folder.is_dir():
        raise ValueError('missing game directory')
    found = {}
    for base, _, names in os.walk(folder,followlinks=False):
        for name in sorted(names):
            path = Path(base)/name
            if (path.suffix.lower()!='.nds' or path.is_symlink() or not path.is_file()
                    or not 32<=path.stat().st_size<=536870912):
                continue
            with path.open('rb') as src:
                header = src.read(32)
                code = header[12:16].decode('ascii','replace')
                if not any(c==code for c,_ in wanted):
                    continue
                digest = sha1(header)
                for block in iter(lambda:src.read(1024**2),b''):
                    digest.update(block)
            key = (code,digest.hexdigest().upper())
            if key in wanted:
                found.setdefault(key,str(path.resolve()))
    return found


def capture_frames(row, config, count):
    # Movie frame numbers only. A video timestamp may include edits or intro frames.
    total = int(row['Frames'])
    if type(count)!=int or not 1<=count<=64:
        raise ValueError('invalid capture count')
    frames = config.get('frames',{}).get(row['Submission'])
    if frames is None:
        step = (total-2)//count
        frames = [step*i for i in range(1,count+1)]
    if (not isinstance(frames,list) or not 1<=len(frames)<=64
            or any(type(f)!=int or not 3<=f<total-1 for f in frames)
            or any(b-a<3 for a,b in zip(frames,frames[1:]))):
        raise ValueError('invalid capture schedule')
    return frames


def script_for(folder, frames):
    template = (HERE/'replay-capture.lua').read_text()
    code = template.replace('"REPLACE_WITH_ABSOLUTE_DIRECTORY/"',json.dumps(str(folder)+'/'),1)
    return code.replace('local schedule = nil','local schedule = {'+','.join(map(str,frames))+'}',1)


def playback(row, movie, config, root, count):
    # The executable paths come only from a trusted local config.
    frames = capture_frames(row,config,count)
    local_game = config.get('matches',{}).get((row['Code'],row['SHA1'])) or config.get('games',{}).get(row['Code'])
    if not local_game:
        return 'needs local game'
    if row['Emulator'] not in config['players']:
        return 'needs pinned player'
    game = Path(local_game).resolve(strict=True)
    player = Path(config['players'][row['Emulator']]).resolve(strict=True)
    if not game.is_file() or game.suffix.lower()!='.nds' or game.stat().st_size>536870912:
        raise ValueError('invalid local game')
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    if shutil.disk_usage(root).free < game.stat().st_size+len(frames)*12*1024**2+128*1024**2:
        raise ValueError('insufficient scratch space')
    folder = root.resolve()/row['Submission']
    folder.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        tmp = Path(scratch)
        rom = tmp/(row['Code']+'.nds')
        shutil.copyfile(game,rom)
        digest = sha1()
        with rom.open('rb') as src:
            header = src.read(32)
            src.seek(0)
            for chunk in iter(lambda:src.read(1024**2),b''):
                digest.update(chunk)
        if len(header)!=32 or header[12:16]!=row['Code'].encode() or digest.hexdigest().upper()!=row['SHA1']:
            raise ValueError('local game mismatch')
        if not str(folder).isascii():
            raise ValueError('use an ASCII scratch path')
        script = script_for(folder,frames)
        lua = tmp/'collect.lua'
        lua.write_text(script+'\nclient.exit()\n')
        local = tmp/movie.name
        shutil.copyfile(movie,local)
        subprocess.run([str(player),'--config='+str(tmp/'config.ini'),'--movie='+str(local),
                        '--lua='+str(lua),str(rom)],cwd=tmp,check=True,timeout=21600,
                       env=dict(os.environ,HOME=scratch,XDG_CONFIG_HOME=scratch,XDG_DATA_HOME=scratch))
        validate_capture(folder,row,local,frames,header[30:31])
    return 'captured, requires review'


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ('references','replays','cache','report'):
        cli.add_argument(arg,type=Path)
    cli.add_argument('--fetch',action='store_true')
    cli.add_argument('--library',type=Path,help='local .nds tree for exact edition discovery')
    cli.add_argument('--play',type=Path,help='trusted local games and dedicated emulator paths')
    cli.add_argument('--out',type=Path)
    cli.add_argument('--count',type=int,default=32)
    args = cli.parse_args()
    if bool(args.play)!=bool(args.out):
        cli.error('--play and --out must be used together')
    config = json.loads(args.play.read_text()) if args.play else None
    rows = plan(args.references,args.replays)
    if args.library:
        if config is None:
            cli.error('--library requires --play and --out')
        config['matches'] = local_games(args.library,rows)
    with args.report.open('x',newline='',encoding='utf8') as file:
        w = csv.writer(file)
        w.writerow(['Code','Submission','Emulator','Frames','Result','URL'])
        for r,movie in acquire(rows,args.cache,args.fetch):
            result = 'input checked, not played' if movie else 'unavailable or rejected'
            if movie and config is not None:
                try:
                    result = playback(r,movie,config,args.out,args.count)
                except (OSError,ValueError,subprocess.SubprocessError) as exc:
                    result = 'blocked: '+(str(exc) if isinstance(exc,ValueError) else type(exc).__name__)
            w.writerow([r['Code'],r['Submission'],r['Emulator'],r['Frames'],result,r['URL']])
            file.flush()


if __name__=='__main__':
    main()
