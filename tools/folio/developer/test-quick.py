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
        self.assertIn('test -s',guest.check)
        self.assertIn('frames shown',guest.check)
        self.assertIn('folio_color = 2',guest.seed)
        with self.assertRaises(SystemExit):
            guest.main('drastic','root=PARTLABEL=banana-root-b')


if __name__=='__main__':
    unittest.main()
