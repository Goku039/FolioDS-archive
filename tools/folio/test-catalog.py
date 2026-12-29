"""Offline, synthetic guide and input-playback checks."""
from hashlib import sha1
from io import BytesIO
from pathlib import Path
import tempfile
import json
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import capture_batch as cb
import personal_books as books
from hashlib import sha256
import faq_catalog as faq
import video_references as video
from wiki_routes import ds_text


class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.url = faq.FAQ+'/ds/123-a/faqs'
        self.text = ('<h3>Full Game Guides</h3><li data-platform="DS">'
                     '<a href="/ds/123-a/faqs/12">Game guide</a></li>')
        self.rows = [dict(Code=c,**{'GameFAQs DS guide listings':self.url,'Current guide':'missing'})
                     for c in ('TEST','TESP')]
        self.review = dict(codes=['TEST','TESP'],source=self.url+'/12',
                           review='original DS main route',
                           pages=[['Start','Step A','Step B','Step C'],['End','D','E','F']])

    def test_platform(self):
        for original,replacement,result in [
                ('"DS"','"PS3"','other release'),('123-a','124-b','other release'),
                ('Full Game Guides','Maps','other DS material'),
                ('Game guide','Guide (French)','translation only'),
                ('data-platform','invalid','unclassified')]:
            r = faq.classify(self.url,self.text.replace(original,replacement))
            self.assertEqual((r['status'],r['full']),(result,[]))

    def test_packs(self):
        index = {self.url:faq.classify(self.url,self.text)}
        out = self.root/'new'
        for bad in [dict(codes=['FAIL']),dict(review=''),dict(source=self.url+'/11'),
                    dict(pages=[['Start','A','B','C'],['End','D','E','F\n# live TEST-0']])]:
            with self.assertRaises(ValueError):
                faq.compile_routes(self.rows,index,[dict(self.review,**bad)],out)
            self.assertFalse(out.exists())
        with self.assertRaises(ValueError):
            faq.compile_routes(self.rows,index,[self.review,self.review],out)
        self.assertFalse(out.exists())
        faq.compile_routes(self.rows,index,[self.review],out)
        self.assertTrue((out/'TEST.walk').read_text().startswith('# codes TEST TESP\n'))
        with self.assertRaises(ValueError):
            faq.compile_routes(self.rows,index,[self.review],out)

    def test_frames(self):
        from PIL import Image
        row = dict(SHA1='A'*40,MD5='B'*32,Frames=8,Code='TEST')
        movie = self.root/'3.bk2'
        (self.root/'session.txt').write_text('A'*40+'\n8\n3.bk2\n')
        before = self.root/'000000003-before.png'
        after = self.root/'000000003-after.png'
        with (self.root/'000000003.ram').open('wb') as f:
            f.truncate(4<<20)
            f.seek(0x3ffe0c)
            f.write(b'TEST')
        def check(rev):
            cb.validate_capture(self.root,row,movie,[3],bytes([rev]))
        Image.new('RGB',(256,384)).save(before)
        with self.assertRaises(FileNotFoundError):
            check(0)
        Image.new('RGB',(256,384)).save(after)
        check(0)
        with self.assertRaises(ValueError):
            check(1)

    def test_ds_controls(self):
        self.assertEqual(ds_text('{{control|{{snes|L}}|{{psx|T}}|{{ds|Y}}|touch}}'),'Y')
        self.assertEqual(ds_text('{{ctcontrol|{{ct/i|Tonic}}|{{ct/i|Potion}}}}'),'Potion')
        box = '{{Chrono Trigger/Boss\n|name=Old\n|dsname=New\n|text=Use fire.\n}}'
        self.assertEqual(ds_text(box).strip(),'=== New ===\nUse fire.')
        with self.assertRaises(ValueError):
            ds_text(box.replace('text=', 'extra='))

    def test_video_leads(self):
        pool = [dict(Code='TEST',Title='Moon')]
        items = [dict(identifier='ds',title='Nintendo DS Longplay [010] Moon (US)'),
                 dict(identifier='other',title='Nintendo DS Longplay [099] Another Moon')]
        url = 'https://www.youtube.com/watch?v=0123456789A'
        pub = dict(submissionId=1,systemCode='DS',title='DS Moon',frames=100,urls=[url])
        row = dict(Submission='1',Code='TEST',Status='Published',Superseded='',Frames='100',URL='input')
        matches = video.references(pool,items,[pub],[row])
        self.assertEqual({r[2] for r in matches},{video.IA+'details/ds',url})
        for mod in [dict(systemCode='GBA'),dict(obsoletedById=2),dict(frames=101)]:
            self.assertFalse(video.references(pool,[],[dict(pub,**mod)],[row]))
        with self.assertRaises(ValueError):
            list(video.frames('ds',dict(metadata=dict(identifier='other'))))
        files = [dict(format='Thumbnail',name=f'ds.thumbs/m_{i:06}.jpg',sha1=str(i))
                 for i in reversed(range(10))]
        picked = list(video.frames('ds',dict(metadata=dict(identifier='ds'),files=files)))
        self.assertEqual([h for _,h in picked],['1','5','9'])

    def test_private_staging(self):
        folder = self.root/'companions/nds/books'
        folder.mkdir(parents=True)
        data = books.encode('TEST',[('Intro','Follow the bridge.')])
        path = folder/'TEST.book'
        path.write_bytes(data)
        row = dict(code='TEST',file=path.name,sha256=sha256(data).hexdigest(),pages=1)
        index = self.root/'records.json'
        index.write_text(json.dumps([row]))
        self.assertEqual(books.private_files(self.root),{'usr/share/banana/companions/nds/books/TEST.book':data})
        for bad in [dict(file='../TEST.book'),dict(pages=2),dict(code='TESP'),dict(sha256='0'*64)]:
            index.write_text(json.dumps([dict(row,**bad)]))
            with self.assertRaises(ValueError):
                books.private_files(self.root)
        index.write_text(json.dumps([row,row]))
        with self.assertRaises(ValueError):
            books.private_files(self.root)

    def test_private_text(self):
        src = self.root/'guide.txt'
        src.write_text('Chapter 1\n'+'A route with | and a switch. '*12000+'\nEnding and credits.')
        rec = dict(codes=['TEST','TESP'],file=str(src),sha256=sha256(src.read_bytes()).hexdigest())
        out = self.root/'private'
        books.compile_books([rec],out)
        for code in rec['codes']:
            header,*pages = (out/'companions/nds/books'/(code+'.book')).read_text().splitlines()
            self.assertGreater(len(pages),1024)
            self.assertEqual(header,f'FOLIO1 {code} {len(pages)}')
            self.assertEqual(' '.join(p.split('|',1)[1] for p in pages),books.clean(src.read_text()))
        for bad in [dict(sha256='0'*64),dict(codes=['../x']),dict(codes=['TEST','TEST'])]:
            with self.assertRaises((ValueError,FileExistsError)):
                books.compile_books([dict(rec,**bad)],self.root/'reject')
            self.assertFalse((self.root/'reject').exists())

    def test_recording(self):
        game = self.root/'local.nds'
        game.write_bytes(bytes(12)+b'TEST'+bytes(16))
        row = dict(Submission='3',Code='TEST',Emulator='BizHawk 2.11',SHA1=sha1(game.read_bytes()).hexdigest().upper(),
                   MD5='F'*32,Format='bk2',Start='Power on',Flags='',Frames='8',
                   SyncListed='yes',Status='Published',Superseded='')
        def movie(extra='',file=None):
            raw = BytesIO()
            with ZipFile(raw,'w') as z:
                z.writestr('Header.txt','Platform NDS\nSHA1 '+row['SHA1']+'\nCore MelonDS\nemuVersion Version 2.11\n'+extra)
                z.writestr('Input Log.txt','[Input]\n'+'|a|\n'*8+'[/Input]\n')
                if file:
                    z.writestr(file,'unexpected')
            return raw.getvalue()
        for raw in [movie('StartsFromSavestate True'),movie('StartsFromSaveRam True'),movie(file='script.lua')]:
            with self.assertRaises(ValueError):
                cb.movie_bytes(raw)
        (self.root/'3.bk2').write_bytes(movie())
        path = cb.obtain(row,self.root,False)
        for change in [dict(Frames='7'),dict(SHA1='B'*40),dict(Emulator='BizHawk 2.10'),
                       dict(Flags='modified'),dict(Status='Rejected'),dict(SyncListed='no')]:
            with self.assertRaises(ValueError):
                cb.obtain(dict(row,**change),self.root,False)
        (self.root/'other.NDS').write_bytes(game.read_bytes()+b'different')
        (self.root/'link.nds').symlink_to(game)
        matches = cb.local_games(self.root,[row])
        self.assertEqual(matches,{('TEST',row['SHA1']):str(game)})
        self.assertEqual(cb.capture_frames(row,{},2),[3,6])
        for bad in [[],[2],[True],[7],[5,3],[3,4],[3,3],['3']]:
            with self.assertRaises(ValueError):
                cb.capture_frames(row,{'frames':{'3':bad}},2)
        exact = cb.capture_frames(row,{'frames':{'3':[4]}},2)
        self.assertIn('local schedule = {4}',cb.script_for(self.root,exact))
        cfg = dict(games={'TEST':str(game)},players={row['Emulator']:str(game)})
        with patch.object(cb.subprocess,'run') as launch:
            with self.assertRaises(ValueError):
                cb.playback(dict(row,SHA1='F'*40),path,cfg,self.root/'bad',2)
            launch.assert_not_called()
            with self.assertRaises(FileNotFoundError):
                cb.playback(row,path,cfg,self.root/'good',2)
            launch.assert_called_once()
            self.assertEqual(game.read_bytes(),bytes(12)+b'TEST'+bytes(16))


if __name__=='__main__':
    unittest.main()
