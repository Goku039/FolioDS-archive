"""Reject invalid use of the fast path without building a real firmware."""
import gzip
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import quick

ci=runpy.run_path(str(quick.here/'ci-image.py'))


class FastChecks(unittest.TestCase):
    def setUp(self):
        store=tempfile.TemporaryDirectory()
        self.addCleanup(store.cleanup)
        self.root=Path(store.name)

    def test_archive_and_raw(self):
        folder=self.root/'dist'
        folder.mkdir()
        image=folder/'FolioDS-Developer-RG-DS-Plus.img.gz'
        checker=folder/'Check-Folio.html'
        checker.write_text('fixture')
        image.write_bytes(gzip.compress(b'fake card'))
        hashes=quick.hashes(image)
        (folder/(image.name+'.sha256')).write_text(hashes['compressed']+'  '+image.name)
        data=dict(inputs='A',hashes=hashes,checker=quick.digest(checker))
        def record():
            (self.root/'manifest.json').write_text(json.dumps(data))
        record()
        quick.verify(self.root,'A')
        with self.assertRaises(RuntimeError):
            quick.verify(self.root,'B')
        data['hashes']['raw']='wrong'
        record()
        with self.assertRaises(RuntimeError):
            quick.verify(self.root,'A')
        image.write_bytes(image.read_bytes()[:-3])
        with self.assertRaises(EOFError):
            quick.verify(self.root,'A')

    def test_ci_manifest(self):
        tool=quick.here/'ci-image.py'
        image=self.root/ci['card']
        image.write_bytes(b'test')
        def invoke(action, sha='a'*40):
            return subprocess.run([sys.executable,tool,action,self.root],capture_output=True,
                env=dict(os.environ,GITHUB_SHA=sha,GITHUB_RUN_ID='901')).returncode
        self.assertEqual(invoke('write'),0)
        self.assertEqual(invoke('verify'),0)
        self.assertNotEqual(invoke('verify','b'*40),0)
        image.write_bytes(b'changed')
        self.assertNotEqual(invoke('verify'),0)

    def test_origin(self):
        run=dict(id=77,path='.github/workflows/ci.yml',head_branch='folio/a',head_sha='d'*40,
                 event='workflow_dispatch',head_repository=dict(full_name='owner/project'),status='completed')
        job=dict(name='image (rgds-plus)',conclusion='success',head_sha=run['head_sha'])
        def check(run,job):
            return ci['check_source'](run,[job],'owner/project','folio/a','77')
        self.assertEqual(check(run,job),run['head_sha'])
        for invalid in [dict(event='pull_request'),dict(id=39),dict(head_branch='main'),
                        dict(head_repository=dict(full_name='another/fork')),dict(status='in_progress')]:
            with self.assertRaises(SystemExit):
                check({**run,**invalid},job)
        for invalid in [dict(name='image (rgds)'),dict(head_sha='f'*40),
                        dict(conclusion='skipped'),dict(conclusion='failure')]:
            with self.assertRaises(SystemExit):
                check(run,{**job,**invalid})

    def test_harness_allowlist(self):
        with mock.patch('subprocess.call',return_value=0), mock.patch('subprocess.check_output') as diff:
            diff.return_value=b'tools/qemu-boot.sh\0tools/folio/emulator-vm.sh\0'
            ci['check_changes']('base','head')
            for path in ['ui/src/main.cpp','system/rootfs/etc/banana/version','VERSION',
                         '.github/workflows/ci.yml','tools/test-roms/ds2dtest.nds']:
                diff.return_value=path.encode()+b'\0'
                with self.assertRaises(SystemExit):
                    ci['check_changes']('base','head')
        with mock.patch('subprocess.call',return_value=1):
            with self.assertRaises(SystemExit):
                ci['check_changes']('base','head')

    def test_guest_failure(self):
        import guest
        for n in (0,1):
            probe=guest.devices.replace('[ -b ', '[ -f ').replace('/dev/', './')
            for dev in ('mmcblk0','mmcblk1',f'mmcblk{n}p4'):
                (self.root/dev).touch()
            def run():
                return subprocess.run(['sh','-ec','mount() { echo "$@"; }\n'+probe],
                                      cwd=self.root,text=True,capture_output=True,timeout=2)
            self.assertEqual(run().stdout.splitlines(),[
                f'-t exfat ./mmcblk{n}p4 /data', f'-t vfat -o ro ./mmcblk{1-n} /run/fixtures'])
            (self.root/f'mmcblk{1-n}p4').touch()
            self.assertNotEqual(run().returncode,0)
            (self.root/f'mmcblk{1-n}p4').unlink()
            (self.root/f'mmcblk{n}p4').unlink()
        self.assertIn('test -s',guest.check)
        self.assertIn('frames shown',guest.check)
        self.assertIn('folio_color = 2',guest.seed)
        with self.assertRaises(SystemExit):
            guest.main('drastic','root=PARTLABEL=banana-root-b')


    def test_previous_full_run(self):
        import candidate
        sha='1'*40
        run=dict(id=25,head_sha=sha,event='push',head_repository=dict(full_name=candidate.project),
                 path='.github/workflows/ci.yml',status='completed',conclusion='success')
        # Fast completion is valid. All eight workers must actually render.
        step=dict(name=candidate.replay_step,conclusion='success',
                  started_at='2026-01-01T00:00:00Z',completed_at='2026-01-01T00:09:00Z')
        jobs=[dict(name=name,head_sha=sha,run_id=25,conclusion='success',
                   steps=[step] if name in candidate.replay_jobs else [])
              for name in sorted(candidate.required)]
        self.assertFalse(any('soak' in name for name in candidate.required))
        self.assertTrue({'folio-regression / renderer','folio-regression / leaks',
                         *(f'folio-regression / replay ({i})' for i in range(8))} <= candidate.required)
        verdict=candidate.verdict
        self.assertEqual(verdict(run,jobs,sha),'verified')
        self.assertEqual(verdict(run,jobs,'2'*40),'unrelated')
        self.assertEqual(verdict(dict(run,status='in_progress'),jobs,sha),'pending')
        self.assertEqual(verdict(dict(run,conclusion='failure'),jobs,sha),'failed')
        for i,job in enumerate(jobs):
            self.assertEqual(verdict(run,jobs[:i]+jobs[i+1:],sha),'incomplete')
            for change in [dict(conclusion='skipped'),dict(head_sha='0'*40),dict(run_id=24)]:
                other=jobs.copy()
                other[i]=dict(job,**change)
                self.assertNotEqual(verdict(run,other,sha),'verified')
            if job['name'] in candidate.replay_jobs:
                for steps in (None, [], [dict(step,conclusion='skipped')], [dict(step,name='Other')]):
                    other=jobs.copy()
                    other[i]=dict(job,steps=steps)
                    self.assertEqual(verdict(run,other,sha),'incomplete')

    def test_child_isolation(self):
        # Use a fake VM to verify concurrency, independent scratch and failure
        # propagation even when the other emulator succeeds.
        folder=self.root/'developer'
        folder.mkdir()
        tool=folder/'parallel-vm.sh'
        tool.write_bytes((quick.here/'parallel-vm.sh').read_bytes())
        card=self.root/'test.img.gz'
        card.write_bytes(b'synthetic')
        fixture=self.root/'qemu-snapshot.sh'
        fixture.write_text("""#!/bin/sh
set -eu
mkdir "$4"
if [ "$1" = create ]; then mkdir "$3"; echo ready >"$3/done"; exit 0; fi
test -s "$3/done"
echo "$1" >"$4/probe.log"
other=drastic
[ "$1" != drastic ] || other=bananads
for i in 1 2 3 4 5 6 7 8 9 10; do
    if [ -e "$4/../$other/probe.log" ]; then
        [ "$1" != "$BROKEN" ] || exit 1
        exit 0
    fi
    sleep .1
done
exit 1
""")
        fixture.chmod(0o700)
        for broken in ('none','drastic','bananads'):
            out=self.root/broken
            p=subprocess.run(['bash',tool,card,out,self.root/'setup'],
                             capture_output=True,env=dict(os.environ,BROKEN=broken),timeout=8)
            self.assertEqual(p.returncode==0,broken=='none',p.stderr)
            self.assertEqual(b'PASS development' in p.stdout,broken=='none')
            for branch in ('drastic','bananads'):
                self.assertEqual((out/branch/'probe.log').read_text().strip(),branch)


if __name__=='__main__':
    unittest.main()
