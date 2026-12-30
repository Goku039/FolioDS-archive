"""Exercise the Plus cache, clean retry, and backend selection without a board."""
import hashlib
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest

here = Path(__file__).resolve().parent
cache = runpy.run_path(str(here/'ci-cache.py'))


class PlusTests(unittest.TestCase):
    def test_key(self):
        def key(name, version, image='a'):
            return cache['key'](f'100644 blob {version}\t{name}\0'.encode(), image)
        for name in (*cache['TEST_ONLY'], 'ui/src/main.cpp','ui/rnds/RndsUI.cpp','VERSION',
                     'tools/folio/test-ci.py', 'tools/folio/test-ds-pad.c'):
            self.assertEqual(key(name, 1), key(name, 2))
        self.assertTrue({'ui/src/bcomp.c', 'ui/src/bcomp.h', 'ui/src/bovl.c', 'ui/src/bovl.h'}
                        <= cache['SHARED'])
        for name in (*cache['SHARED'],
                     'tools/folio/unpack.c', 'tools/folio/developer/ci-build.sh',
                     'tools/folio/developer/ci-cache.py', 'tools/folio/developer/ci.Dockerfile',
                     'buildroot/external.mk', 'buildroot/package/test-demo/test-demo.mk',
                     'tools/folio/test-package.mk', 'tools/folio/test-folder/runtime.c',
                     'system/bananad/main.c', 'ui/Makefile', 'Makefile', '.github/workflows/ci.yml',
                     '.github/workflows/folio-dependencies.yml', '.github/actions/plus-deps/action.yml'):
            self.assertNotEqual(key(name, 1), key(name, 2))
        self.assertNotEqual(key('VERSION',1),key('VERSION',1,'b'))

    def test_cartridge_scan_change(self):
        # CI #83 through #88 changed only launcher code, docs and host tests.
        # Adding or removing a test must be as safe as editing one.
        paths = ('docs/FOLIO-NATIVE.md', 'tools/folio/test-card-scans.py',
                 'tools/folio/test-stress.py', 'tools/folio/test-visual-path.py',
                 'ui/src/folio_pages.inc', 'ui/src/folio_scrape.inc', 'ui/src/folio_settings.inc',
                 'ui/src/scrape.cpp', 'ui/src/settings.cpp', 'ui/tests/folio.py')
        def snapshot(version, mode='100644'):
            records = [f'{mode} blob fixed\tbuildroot/external.mk\0']
            if version:
                records.extend(f'100644 blob {version}\t{name}\0' for name in paths)
            return cache['key'](''.join(records).encode(), 'same-container')
        self.assertEqual(snapshot(1), snapshot(2))
        self.assertEqual(snapshot(1), snapshot(None))
        self.assertNotEqual(snapshot(1), snapshot(1, '100755'))

    def test_manifest_compatibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'images').mkdir()
            (root/'Makefile').touch()
            (root/'.config').write_bytes(b'a')
            (root/'.folio-deps').write_bytes(b'not part of the manifest')
            (root/'images/Image').write_bytes(b'01234567' * 65537)
            (root/'images/.folio-deps').write_bytes(b'nested')
            (root/'link').symlink_to('images/Image')
            (root/'unicode ä').write_bytes(b'z')
            ref = hashlib.sha256(b'inputs')
            # Original manifest format, with a depth-first walk and each file
            # independently hashed, including nested files named like the seal.
            for name in ('.config','Makefile','images','images/.folio-deps',
                         'images/Image','link','unicode ä'):
                path = root/name
                ref.update(os.fsencode(name)+b'\0'+str(path.lstat().st_mode).encode()+b'\0')
                if path.is_symlink():
                    ref.update(b'images/Image\0')
                elif path.is_file():
                    ref.update(hashlib.sha256(path.read_bytes()).digest())
            self.assertEqual(cache['tree'](root, 'inputs'), ref.hexdigest())
            os.mkfifo(root/'special')
            with self.assertRaises(ValueError):
                cache['tree'](root, 'inputs')

    def test_clean_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/'tools/folio/developer'
            path.mkdir(parents=True)
            shutil.copy(here/'ci-cache.py',path)
            tree=root/'output/rgds-plus'
            (root/'Makefile').write_text("""folio-ci-deps-rgds-plus:
	@test ! -e output/rgds-plus
	@mkdir -p output/rgds-plus/images
	@cd output/rgds-plus && touch .config Makefile images/Image && ln -s images/Image kernel
rgds-plus:
	@echo attempt >> attempts
	@test ! -f output/rgds-plus/bad
	@touch packaged
""")
            output=root/'outputs'
            summary=root/'summary'
            def run(mode='deps', **opts):
                env=dict(os.environ, GITHUB_ACTIONS='true', RUNNER_TEMP=tmp, GITHUB_WORKSPACE=tmp,
                         GITHUB_STEP_SUMMARY=str(summary),
                         GITHUB_OUTPUT=str(output), FOLIO_CONTAINER='no', FOLIO_DEPS_KEY='fixture', **opts)
                return subprocess.run(['bash',here/'ci-build.sh',mode],cwd=root,env=env,
                                      capture_output=True,text=True)
            def deps(warm, reason):
                output.write_text('')
                summary.write_text('')
                result=run()
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(output.read_text().strip(),'warm='+warm)
                self.assertIn(reason,summary.read_text())
            deps('no', 'Cache miss')
            deps('yes', 'Cache hit verified')
            self.assertFalse(cache['valid'](tree,'different'))
            for mutation in ('content','mode','link','missing','extra','final','marker'):
                kernel=tree/'images/Image'
                if mutation=='content': kernel.write_bytes(b'damaged')
                if mutation=='mode': kernel.chmod(0o700)
                if mutation=='link':
                    (tree/'kernel').unlink()
                    (tree/'kernel').symlink_to('Makefile')
                if mutation=='missing': (tree/'.config').unlink()
                if mutation=='extra': (tree/'other').touch()
                if mutation=='marker': (tree/'.folio-deps').unlink()
                if mutation=='final': (tree/'images/rootfs.squashfs').touch()
                deps('no', 'Restored files failed verification')
            (tree/'bad').touch()
            self.assertNotEqual(run('image',FOLIO_WARM='no').returncode,0)
            self.assertEqual(run('image',FOLIO_WARM='yes').returncode,0)
            self.assertIn('Retrying from scratch',summary.read_text())
            self.assertEqual(len((root/'attempts').read_text().splitlines()),3)
            self.assertTrue((root/'packaged').exists())

    def test_acceleration(self):
        probe=(here.parent/'qemu-backend.sh').read_text()+'\nqemu_backend\n'
        for arch,device,status,request,expected in (
                ('x86_64',True,0,'auto','tcg'), ('aarch64',False,0,'auto','tcg'),
                ('aarch64',True,1,'auto','tcg'), ('aarch64',True,0,'auto','kvm'),
                ('aarch64',True,0,'tcg','tcg'), ('aarch64',False,0,'kvm',None),
                ('aarch64',True,0,'invalid',None)):
            program=f'uname() {{ echo {arch}; }}\ntimeout() {{ cat >/dev/null; return {status}; }}\n'
            program+=probe.replace('/dev/kvm','/dev/null' if device else '/nonexistent/folio-kvm')
            result=subprocess.run(['sh','-ec',program],capture_output=True,text=True,
                                  env=dict(os.environ,FOLIO_QEMU_ACCEL=request))
            if expected:
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertIn('backend '+expected,result.stdout)
            else:
                self.assertNotEqual(result.returncode,0)

    def test_boot_evidence(self):
        system = ['UI wrote and verified slot B', 'fourth: trial confirmed',
                  'fifth: trial confirmed', 'BananaDS Test.resume.mst: OK',
                  'BananaDS Test.resume.mst: OK', 'qemu boot test: 84 passed, 0 failed (test)']
        controls = ['PASS SuperDrastic controller '+name for name in ('select','resume','menu')]
        controls.append('PASS all three SuperDrastic controller exits, setup copy unchanged')
        def run(lane, lines, status=0):
            with tempfile.TemporaryDirectory() as tmp:
                child = 'printf "%s" "$LOG"; exit "$RESULT"'
                env = dict(os.environ, FOLIO_PAD_TESTS=lane, FOLIO_RAM_CARD='off',
                           LOG='\n'.join(lines)+'\n', RESULT=str(status))
                return subprocess.run(['bash',here/'boot-run.sh','sh','-c',child],
                                      cwd=tmp, env=env, capture_output=True).returncode
        for lane, lines in [('controls', controls), ('system', system)]:
            self.assertEqual(run(lane,lines),0)
            self.assertNotEqual(run(lane,lines,1),0)
            for i in range(len(lines)):
                self.assertNotEqual(run(lane,lines[:i]+lines[i+1:]),0)
        self.assertNotEqual(run('system',system[:-1]+[system[-1].replace('84','83')]),0)
        self.assertNotEqual(run('system',system[:-1]+[system[-1].replace('0 failed','1 failed')]),0)
        self.assertNotEqual(run('invalid',controls+system),0)

    def test_controller_worker(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            scripts=root/'tools/folio'
            scripts.mkdir(parents=True)
            shutil.copy(here.parent/'pad-worker.sh',scripts)
            (root/'tools/qemu-lib.sh').write_text('CARD=$OUT/copy; cp "$IMG" "$CARD"\n')
            for name in ('emulator-vm.sh','setup-vm.sh'):
                (scripts/name).touch()
            (scripts/'superdrastic-pad.sh').write_text('pad_exit() { echo "$1"; test "$1" != "$FAIL"; }\n')
            for name in ('banana-rgds-plus.setup','ssh-key','test-ds-pad'):
                (root/name).write_text('fixture')
            (root/'test-ds-pad').chmod(0o700)
            for failure in ('','select','resume','menu'):
                result=subprocess.run(['sh',scripts/'pad-worker.sh',root],env=dict(os.environ,FAIL=failure),
                                      capture_output=True,text=True)
                self.assertEqual(result.returncode==0,not failure,result.stderr)
                if not failure:
                    self.assertEqual(result.stdout.splitlines()[:3],['select','resume','menu'])


if __name__=='__main__':
    unittest.main()
