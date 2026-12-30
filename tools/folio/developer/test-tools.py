"""Fault injection for the developer tools. No board, keys or real cards."""
import json
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import re
import tempfile
from unittest import TestCase, main, mock

from PIL import Image
import incremental
import visual

here = Path(__file__).resolve().parent


class Checks(TestCase):
    def setUp(self):
        storage = tempfile.TemporaryDirectory()
        self.addCleanup(storage.cleanup)
        self.root = Path(storage.name)

    def test_frames(self):
        a, b = (self.root/x for x in ('a','b'))
        a.mkdir()
        for w, name in [(640,'return2-bot'),(1024,'x00-top')]:
            Image.new('RGB',(w,w*3//4),'#898989').save(a/f'{w}-{name}.png')
        shutil.copytree(a,b)
        # A missing bottom panel and a one-pixel flash in a single top frame.
        (b/'640-return2-bot.png').unlink()
        with Image.open(a/'1024-x00-top.png') as image:
            image.putpixel((42,23),(137,137,136))
            image.save(b/'1024-x00-top.png')
        with mock.patch.object(visual,'expected',return_value={'640-return2-bot.png','1024-x00-top.png'}):
            self.assertTrue(visual.compare(a,b,self.root/'bad'))
            diff=json.loads((self.root/'bad/results.json').read_text())['differences']
            self.assertEqual(len(diff),2)
            self.assertEqual(diff['1024-x00-top.png']['pixels'],1)
            self.assertTrue(visual.compare(b,b,self.root/'both-missing'))
            self.assertFalse(visual.compare(a,a,self.root/'good'))

    def test_receiver(self):
        root = self.root
        def write(name, text=''):
            (root/name).write_text(text)
        script = (here/'folio-dev').read_text().replace('$(id -u)','0')
        for key,path in [('R',root),('board',root/'board'),('version',root/'version'),
                         ('trial',root/'trial'),('stock',Path('/proc/self/exe').resolve())]:
            script = re.sub('^'+key+'=.*$',key+'="'+str(path)+'"',script,flags=re.M)
        write('receiver',script)
        write('version','local')
        write('boot-ok',str(os.getpid()))
        write('data-ready')
        write('board','rgds')
        def call(success,*args, data=b''):
            result = subprocess.run(['sh',root/'receiver',*args],input=data,capture_output=True,timeout=8)
            self.assertEqual(result.returncode==0,success,(args,result.stderr))
        call(False,'enable')
        write('board','rgds-plus')
        call(False,'put','local','bad')
        call(True,'enable')
        for name in ('trial','launch','data-failed','folio-recovery','game.pid'):
            write(name)
            call(False,'enable')
            (root/name).unlink()
        call(False,'put','wrong','bad')
        fake = b'\x7fELF\x02\x01'+bytes(12)+b'\xb7\0'
        digest = hashlib.sha256(fake).hexdigest()
        call(False,'put','local',digest,data=fake+b'corrupt')
        call(False,'put','local',hashlib.sha256(b'abc').hexdigest(),data=b'abc')
        with (root/'dev/incoming').open('wb') as f:
            f.truncate(33554433)
        call(False,'apply','local',digest)
        self.assertFalse((root/'dev-request').exists())
        self.assertFalse((root/'dev/incoming').exists())
        call(True,'off')
        self.assertFalse((root/'dev/enabled').exists())
        call(False,'put','local',digest,data=fake)

    def test_snapshot_guard(self):
        image = self.root/'test.img.gz'
        image.write_bytes(b'test image')
        snapshot = self.root/'snapshot'
        snapshot.mkdir()
        for i, code in enumerate(['0'*64, hashlib.sha256(image.read_bytes()).hexdigest()]):
            (snapshot/'image.sha256').write_text(code+'\n')
            (snapshot/'setup.qcow2').write_bytes(b'tampered')
            (snapshot/'setup.sha256').write_text('0'*64+'  setup.qcow2\n')
            out = self.root/str(i)
            result = subprocess.run([here.parent/'qemu-snapshot.sh', 'test', image, snapshot, out],
                                    timeout=5, capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(b'Different source image' if i==0 else b'setup.qcow2: FAILED',
                          result.stdout+result.stderr)
            self.assertFalse((out/'card.img').exists())

    def test_incremental(self):
        repo = self.root/'source'
        repo.mkdir()
        (repo/'ui/src').mkdir(parents=True)
        cache = self.root/'cache'
        def git(*args):
            return subprocess.check_output(['git',*args],cwd=repo,text=True).strip()
        git('init','-q')
        def commit(path):
            (repo/path).write_text('change')
            git('add',path)
            git('-c','user.email=test@example.invalid','-c','user.name=Test','commit','-qm','fixture')
            return git('rev-parse','HEAD')
        (repo/'Makefile').write_text('rgds-plus banana-ui-dirclean-rgds-plus:\n'
             '\t@mkdir -p $(BANANA_BUILD_ROOT)/out/rgds-plus/images\n'
             '\t@touch $(BANANA_BUILD_ROOT)/out/rgds-plus/.config\n'
             '\t@echo $@ >> $(BANANA_BUILD_ROOT)/calls\n'
             '\t@echo fixture | gzip > $(BANANA_BUILD_ROOT)/out/rgds-plus/images/banana-rgds-plus.img.gz\n')
        git('add','Makefile')
        with mock.patch.object(incremental,'repo',repo):
            first = commit('ui/src/demo.cpp')
            incremental.run(cache,first,True)
            incremental.run(cache,first,True)
            incremental.run(cache,commit('ui/src/next.h'),True)
            self.assertEqual((cache/'calls').read_text().splitlines(),
                             ['rgds-plus','banana-ui-dirclean-rgds-plus','rgds-plus'])
            with self.assertRaisesRegex(SystemExit, 'SuperDrastic'):
                incremental.plan({'checkout':str(repo)}, {'checkout':str(repo)}, ['ui/src/bcomp.c'])
            with self.assertRaises(SystemExit):
                incremental.run(cache,commit('config'),True)
            (cache/'incomplete').touch()
            with self.assertRaises(SystemExit):
                incremental.run(cache,git('rev-parse','HEAD'),True)


if __name__ == '__main__':
    main()
