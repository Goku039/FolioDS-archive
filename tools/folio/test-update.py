"""Fixture-only, loopback HTTPS and file-backed slots. Never touches block devices."""
import os, sys, shutil, tempfile, json, ssl, http.server, threading, subprocess, hashlib
from pathlib import Path
repo=Path(__file__).resolve().parents[2]
tools=repo/'system/rootfs/usr/libexec/banana'
work,package=map(lambda p:Path(p).resolve(),sys.argv[1:3])
interruptions = "--interruptions" in sys.argv[3:]
fixture = "--fixture" in sys.argv[3:]
version=(work/'meta/version').read_text().strip()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').digest()
class Server(http.server.SimpleHTTPRequestHandler):
    failure=0
    slow=False
    def do_GET(self):
        if self.failure:
            self.send_error(self.failure)
            return
        super().do_GET()
    def copyfile(self,source,outputfile):
        if self.slow and self.path.endswith('.tar'):
            import time
            try:
                while chunk:=source.read(65536):
                    outputfile.write(chunk)
                    time.sleep(.03)
            except (BrokenPipeError,ConnectionResetError,ssl.SSLError):
                pass
        else:
            try:
                super().copyfile(source,outputfile)
            except (BrokenPipeError,ConnectionResetError,ssl.SSLEOFError):
                # A cancelled download or an unsupported range closes the client.
                # The caller still checks exit status, length and digest.
                pass
    def log_message(self, *args):pass
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    boot=root/'boot'
    run=root/'run/banana'
    data=root/'data/banana'
    updates=data/'updates'
    sysfs=root/'sys/class'
    (sysfs/'power_supply/BAT').mkdir(parents=True)
    (sysfs/'power_supply/BAT/type').write_text('Battery\n')
    battery=sysfs/'power_supply/BAT/capacity'
    battery.write_text('85\n')
    (root/'dev').mkdir()
    (root/'proc').mkdir()
    (root/'proc/mounts').write_text('/dev/mmcblk0p1 /boot vfat ro,noatime 0 0\n/dev/mmcblk0p4 /data exfat rw,noatime 0 0\n')
    (root/'proc/cmdline').write_text('root=PARTLABEL=banana-root-a ro')
    (root/'bin').mkdir()
    shutil.copytree(work/'boot',boot)
    run.mkdir(parents=True)
    updates.mkdir(parents=True)
    (run/'slot').write_text('a\n')
    (run/'disk').write_text('/dev/mmcblk0\n')
    for i,slot in [(2,'a'),(3,'b')]:
        d=sysfs/f'block/mmcblk0p{i}'
        d.mkdir(parents=True)
        (d/'size').write_text('524288')
        (d/'uevent').write_text(f'PARTNAME=banana-root-{slot}\n')
        (root/f'dev/mmcblk0p{i}').write_bytes(slot.encode())
    dest=root/'dev/mmcblk0p3'
    (data.parent/'banana-save.sav').write_bytes(b'Folio')
    exe=root/'update'
    script=(tools/'update').read_text()
    # Redirect sysfs and partitions to regular files. Reject an unrecognised script.
    assert 'partition()' in script and '[ -b "$PART" ]' in script
    script=script.replace('/sys/class/',str(sysfs)+'/').replace('/proc/mounts',str(root/'proc/mounts')).replace('/proc/cmdline',str(root/'proc/cmdline'))
    script=script.replace('echo ${DISK}p',f'echo {root}${{DISK}}p').replace('[ -b "$PART" ]','[ -f "$PART" ]')
    script=script.replace('verify=/usr/libexec/banana/folio-unpack',f'verify={root}/bin/verify').replace('pub=/etc/banana/folio.pub',f'pub={work}/meta/folio.pub')
    assert 'echo ${DISK}p' not in script and 'if="$DIR/rootfs.squashfs" of="$PART"' in script
    exe.write_text(script)
    subprocess.run(['cc','-Wall','-Werror','-O2',repo/'tools/folio/unpack.c','-lcrypto','-o',root/'bin/verify'],check=True)
    # Local HTTPS stand-in for the two GitHub hosts, including the exact release paths.
    os.chdir(root)
    tag='v'+version
    release='Goku039/FolioDS/releases/download/'+tag
    sums='SHA256SUMS-rgds-plus.txt'
    (root/release).mkdir(parents=True)
    for f in (package.name,sums):(root/release/f).symlink_to(package.parent/f)
    def asset(name):
        return dict(size=(package.parent/name).stat().st_size,browser_download_url=f'https://github.com/{release}/{name}')
    feed=[dict(tag_name=tag,draft=False,prerelease=True,assets=[asset(package.name),asset(sums)],body='Folio DS update test')]
    api=root/'repos/Goku039/FolioDS/releases'
    api.parent.mkdir(parents=True)
    api.write_text(json.dumps(feed))
    subprocess.run(['openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:P-256','-nodes','-days','1','-subj','/CN=github.com','-addext','subjectAltName=DNS:github.com,DNS:api.github.com','-keyout','key.pem','-out','cert.pem'],stderr=subprocess.DEVNULL,check=True)
    httpd=http.server.ThreadingHTTPServer(('127.0.0.1',0),Server)
    tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain('cert.pem','key.pem')
    httpd.socket=tls.wrap_socket(httpd.socket,server_side=True)
    threading.Thread(target=httpd.serve_forever,daemon=True).start()
    opts=f'--noproxy github.com,api.github.com --cacert {root}/cert.pem --connect-to ::127.0.0.1:{httpd.server_port}'
    env=dict(os.environ,BANANA_BOOT=str(boot),BANANA_RUN=str(run),BANANA_DATA=str(data),BANANA_BOARD='rgds-plus',BANANA_VERSION='0.9.0-folio.0',BANANA_UPDATE_CURL=opts,BOOTGUARD_ROOT=str(root),BOOTGUARD_REBOOT='/bin/true',BOOTGUARD_WAIT='0')
    # use 1 as the simulated previous build for future versions
    if version.startswith('0.9.0-folio.'):
        env['BANANA_VERSION']='0.9.0-folio.'+str(int(version.rsplit('.',1)[1])-1)
    def run_cmd(*args,ok=True):
        x=subprocess.run(['sh',exe,*args],env=env,capture_output=True,text=True,timeout=90)
        assert (x.returncode==0)==ok,(args,x.stdout,x.stderr)
        return x.stdout+x.stderr
    (data/'settings.conf').write_text('update_repo = Bananalinux/BananaLinux\n')
    (updates/'.beta').write_text('unused')
    assert 'state=newer' in run_cmd('check')
    if fixture:
        import fcntl
        import re
        import time
        check = updates/'.check'
        settings=data/'settings.conf'
        good=check.read_text()
        assert 'repo=Goku039/FolioDS' in good and 'latest='+version in good
        old=env['BANANA_VERSION']
        env['BANANA_VERSION']=version
        assert 'state=current' in run_cmd('check')
        env['BANANA_VERSION']=old
        settings.write_text('update_prerelease = off\n')
        assert 'skipped_prerelease=1' in run_cmd('check')
        settings.write_text('update_daily = on\n')
        assert 'state=newer' in run_cmd('check','--daily')  # changed release preference
        assert not run_cmd('check','--daily')
        settings.write_text('update_daily = off\n')
        assert not run_cmd('check','--daily')
        settings.write_text('update_prerelease = off\n')
        assert 'release changed' in run_cmd('download',ok=False)
        settings.write_text('')
        env['BANANA_UPDATE_REUSE']='0'
        for mutation,reason in [
            (dict(assets=[dict(asset(package.name),size=size),asset(sums)]),'state=none')
            for size in (0,304087041)
        ] + [
            (dict(draft=True),'state=none'),(dict(tag_name=tag+'9'),'state=none'),
            (dict(assets=feed[0]['assets'][:1]),'skipped_no_sums=1'),
            (dict(assets=[dict(size=1,browser_download_url='https://github.com/'+release+'/banana-rgds-'+version+'.update.tar')]),'skipped_other_board=1'),
            (dict(assets=[dict(asset(package.name),browser_download_url='https://example.invalid/'+package.name),asset(sums)]),'state=none')]:
            api.write_text(json.dumps([dict(feed[0],**mutation)]))
            assert reason in run_cmd('check'),(reason,check.read_text())
        api.write_text(json.dumps(feed))
        assert 'state=newer' in run_cmd('check')
        Server.failure=429
        assert '60 checks' in run_cmd('check',ok=False) and 'last_state=newer' in check.read_text()
        settings.write_text('update_prerelease = off\n')
        run_cmd('check',ok=False)
        assert 'last_state=' not in check.read_text() and 'file=' not in check.read_text()
        settings.write_text('')
        Server.failure=0
        env.pop('BANANA_UPDATE_REUSE')
        assert 'state=newer' in run_cmd('check')
        sentinel=updates/'.partial'/'prior-partial'
        sentinel.parent.mkdir(exist_ok=True)
        sentinel.write_text('keep')
        for field in ('repo','url','sums','tag','board','file','size','current','prerelease_setting'):
            check.write_text(re.sub('^'+field+'=.*', field+'=unexpected',good,flags=re.M))
            run_cmd('download',ok=False)
            assert sentinel.read_text()=='keep'
        check.write_text(good)
        env['BANANA_UPDATE_FREE_KB']='2'
        assert 'not enough space' in run_cmd('download',ok=False)
        env.pop('BANANA_UPDATE_FREE_KB')
        # Partial files must never be listed as installable. Cancel a slow transfer.
        Server.slow=True
        partial=updates/'.partial'/package.name
        proc=subprocess.Popen(['sh',exe,'download'],env=env)
        try:
            for _ in range(150):
                if partial.exists() and partial.stat().st_size>0: break
                time.sleep(.04)
            assert partial.exists() and partial.stat().st_size
        finally:
            if proc.poll() is None: proc.terminate()
            proc.wait(timeout=10)
            Server.slow=False
        assert 'cancelled' in (run/'update-download').read_text() and not run_cmd('list').strip()
        print('PASS OTA repository, board, draft, version order, sums, rate limit, storage and cancel', flush=True)
    file=updates/package.name
    run_cmd('download')
    assert digest(file)==digest(package)
    print('PASS HTTPS discovery and download through local fixture, checksum and signature',flush=True)
    assert package.name in run_cmd('list')
    assert 'select a signed' in run_cmd('apply',updates/'nonfolio.update.tar',ok=False)
    battery.write_text('30')
    assert '40%' in run_cmd('apply',file,ok=False)
    battery.write_text('85')
    # A matching filename is not proof of origin. Try an unsigned file.
    file.rename(updates/'signed')
    file.write_bytes(b'not a signed update')
    assert 'invalid Folio' in run_cmd('apply',file,ok=False)
    file.unlink()
    (updates/'signed').rename(file)
    previous=env['BANANA_VERSION']
    env['BANANA_VERSION']=version
    assert 'select a newer' in run_cmd('apply',file,ok=False)
    env['BANANA_VERSION']=previous
    def flip():
        with file.open('r+b') as f:
            f.seek(13000000)
            val=f.read(1)[0]
            f.seek(-1,1); f.write(bytes([val^1]))
    flip()
    assert 'invalid Folio' in run_cmd('apply',file,ok=False)
    flip()
    assert dest.read_bytes()==b'b' and not (boot/'trial').exists()
    print('PASS unknown package, unsigned file, same version, low battery, and modified signed payload rejected before slot write',flush=True)
    if fixture:
        cfg=boot/'extlinux/extlinux.conf'
        text=cfg.read_text()
        def refused(reason):
            assert reason in run_cmd('apply',file,ok=False),reason
            assert dest.read_bytes()==b'b' and not (boot/'trial').exists()
            assert (root/'dev/mmcblk0p2').read_bytes()==b'a'
        for src,repl in [('/b/Image','/a/Image'),('root=PARTLABEL=banana-root-b','root=PARTLABEL=banana-root-a'),('/b/rk3568','/a/rk3568')]:
            cfg.write_text(text.replace(src,repl))
            refused('entry in extlinux')
        cfg.write_text(text)
        label=sysfs/'block/mmcblk0p3/uevent'
        label.write_text('PARTNAME=banana-data\n')
        refused('not banana-root-b')
        label.write_text('PARTNAME=banana-root-b\n')
        other=sysfs/'block/mmcblk2p2'
        other.mkdir()
        (other/'uevent').write_text('PARTNAME=banana-root-a\n')
        refused('another BananaOS card')
        assert 'another BananaOS card' in run_cmd('switch',ok=False)
        shutil.rmtree(other)
        for p,bad,why in [(run/'disk','unknown','another BananaOS card'),
                          (root/'proc/mounts','','read-only'),(root/'proc/cmdline','','boot arguments'),
                          (label.parent/'size','1',"doesn't fit")]:
            was=p.read_bytes()
            p.write_text(bad)
            refused(why)
            p.write_bytes(was)
        with (run/'update-apply.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            refused('already')
        print('PASS competing install, wrong mounts, labels, slot size, second card and boot config',flush=True)
        # A verified package can be selected in the native Update screen.
        launcher=repo/'ui/banana-ui'
        if launcher.exists():
            exe.chmod(0o700)
            (root/'roms').mkdir()
            script_ui='home nds; press start; row System sys_updates; press a; press a; upstate; press a; upstate; press b'
            def probe(width):
                result=subprocess.run([launcher,'--headless',str(root/'ui-'),'--size',f'{width}x{width*3//4}','--assets',repo/'ui/assets/rnds',
                    '--systems',repo/'system/rootfs/etc/banana/systems.conf','--roms',root/'roms','--data',data,'--script',script_ui],
                    env=dict(env,BANANA_UPDATE=str(exe)),capture_output=True,text=True,check=True,timeout=35)
                return '\n'.join(x for x in result.stderr.splitlines() if 'upstate' in x)
            for width in (640,1024):
                lines=probe(width)
                assert 'Install Folio DS '+version in lines and 'act "Confirm"' in lines,lines
            script_ui=script_ui.split('; upstate')[0]+'; upstate; press b'
            for field in ('repo','tag','current','board','channel','size','prerelease_setting','file'):
                check.write_text(re.sub('^'+field+'=.*',field+'=unexpected',good,flags=re.M))
                assert 'act "Check"' in probe(640),field
            check.write_text(good)
            assert dest.read_bytes()==b'b'
            print('PASS both native sizes, Install, Confirm, Back and stale cache rejection without writes')
    if interruptions:
        cfg=boot/'extlinux/extlinux.conf'
        active=root/'dev/mmcblk0p2'
        clean_cfg=cfg.read_bytes()
        def intact():
            assert active.read_bytes()==b'a'
            assert (data.parent/'banana-save.sav').read_bytes()==b'Folio'
        # Kill only the redirected fixture shell, after the indicated operation.
        cuts=[
            ('unpack', '    sync\n    DT=', '    kill -KILL $$\n'),
            ('middle of root', '        i=$((i + 1))', '        if [ "$i" = 5 ]; then kill -KILL $$; fi\n'),
            ('root verification', '    status "verifying"', '    kill -KILL $$\n'),
            ('boot files', '        [ "$(hash_of "$BOOT/$TO/$f")"', '        kill -KILL $$\n'),
            ('trial before switch', '    mv -f "$E.new" "$E" ||', '    kill -KILL $$\n'),
            ('switch before confirmation', '    [ "$(default_slot)" = "$1" ]', '    kill -KILL $$\n'),
        ]
        for name,anchor,injection in cuts:
            assert script.count(anchor)==1,anchor
            exe.write_text(script.replace(anchor,injection+anchor))
            result=subprocess.run(['sh',exe,'apply',file],env=env,capture_output=True,timeout=180)
            exe.write_text(script)
            assert result.returncode==-9,(name,result)
            intact()
            if name=='switch before confirmation':
                assert 'DEFAULT b' in cfg.read_text() and digest(dest)==digest(work/'payload/rootfs.squashfs')
                (run/'slot').write_text('b\n')
                subprocess.run(['sh',tools/'boot-guard','wait','b','a'],env=env,check=True)
                (run/'slot').write_text('a\n')
                assert 'DEFAULT a' in cfg.read_text() and not (boot/'trial').exists()
            else:
                assert cfg.read_bytes()==clean_cfg
                if name=='trial before switch':
                    assert (boot/'trial').read_text().strip()=='b a 0'
                    subprocess.run(['sh',tools/'boot-guard','early'],env=env,check=True)
                    assert not (boot/'trial').exists()
                elif name!='unpack':
                    assert not (boot/'b/folio-ready').exists()
                    assert 'no completed' in run_cmd('switch',ok=False)
                if name=='middle of root':
                    assert dest.stat().st_size==96*1024**2
            intact()
            print('PASS interrupted',name,'active slot and save intact',flush=True)
        # A cut leaves a full staging directory. Free space must be measured
        # after discarding the orphan, to allow a single retry on a tight card.
        assert (updates/'.unpack/rootfs.squashfs').exists()
        exe.write_text(script.replace('    free=$(df -Pk', '    df() { if [ -d "$UPDATES/.unpack" ]; then echo "fixture 0 0 1"; else command df "$@"; fi; }\n    free=$(df -Pk'))
    run_cmd('apply',file)
    exe.write_text(script)
    assert digest(dest)==digest(work/'payload/rootfs.squashfs')
    assert (root/'dev/mmcblk0p2').read_bytes()==b'a'
    assert (boot/'trial').read_text().strip()=='b a 0'
    cfg=boot/'extlinux/extlinux.conf'
    assert 'DEFAULT b' in cfg.read_text()
    assert 'restart first' in run_cmd('apply',file,ok=False)
    (run/'slot').write_text('b\n')
    subprocess.run(['sh',tools/'boot-guard','wait','b','a'],env=env,check=True)
    assert 'DEFAULT a' in cfg.read_text() and not (boot/'trial').exists()
    (run/'slot').write_text('a\n')
    run_cmd('switch')
    (run/'slot').write_text('b\n')
    (root/'proc/cmdline').write_text('root=PARTLABEL=banana-root-b ro')
    (run/'boot-ok').write_text(str(os.getpid()))
    (run/'data-ready').touch()
    env['BOOTGUARD_WAIT']='7'
    subprocess.run(['sh',tools/'boot-guard','wait','b','a'],env=env,check=True)
    assert 'DEFAULT b' in cfg.read_text() and not (boot/'trial').exists()
    run_cmd('switch')
    assert 'DEFAULT a' in cfg.read_text()
    assert (data.parent/'banana-save.sav').read_bytes()==b'Folio'
    httpd.shutdown()
    print('PASS verified slot B, active slot preserved, pending reboot lock, rollback on timeout, boot confirmation and manual switch')
