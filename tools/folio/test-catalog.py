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


    def test_state_inventory(self):
        import state_archive as sa
        import csv
        import hashlib
        import struct
        import zlib
        from zipfile import ZipFile
        ram = bytearray(4194304)
        ram[0x3ffe0c:0x3ffe10] = b'ABCD'
        mem = struct.pack('<4sII',b'WRAM',1,len(ram))+ram
        gpu = struct.pack('<I',1)+bytes(196640)
        raw = (struct.pack('<II',4,len(mem))+mem+
               struct.pack('<II',7,len(gpu))+gpu+struct.pack('<I',0xffffffff))
        packed = zlib.compress(raw)
        blob = b'DeSmuME SState\0\0'+struct.pack('<4I',11,90400,len(raw),len(packed))+packed
        with ZipFile(self.root/'test.zip','w') as z:
            z.writestr('slot.ds1',blob)
            z.writestr('../test.ds10',blob)
            z.writestr('bad.ds2',b'x'*100)
            z.writestr('other.txt','ignored')
        path = self.root/'test.zip'
        meta = (path.stat().st_size,hashlib.sha1(path.read_bytes()).hexdigest(),3)
        with patch.dict(sa.ARCHIVES,{'test.zip':meta},clear=True):
            sa.review(self.root,{'ABCD'},self.root/'results')
            with (self.root/'results/states.csv').open() as src:
                rows = list(csv.DictReader(src))
            self.assertEqual([r['slot'] for r in rows],['1','10','2'])
            self.assertEqual(rows[0]['status'],'uniform screen')
            self.assertEqual(rows[1]['duplicate'],rows[0]['state'])
            self.assertTrue(rows[2]['status'].startswith('rejected'))
            self.assertFalse((self.root/'test.ds10').exists())
            self.assertEqual(next(sa.scan([('x.ds0',blob)],set(),{}))['status'],'outside English queue')
            sa.ARCHIVES['test.zip'] = (meta[0],'0'*40,3)
            with self.assertRaisesRegex(ValueError,'checksum'):
                sa.review(self.root,{'ABCD'},self.root/'wrong')
            self.assertFalse((self.root/'wrong/states.csv').exists())

    def test_archive_resume(self):
        import state_archive as sa
        import hashlib
        data = b'resume'
        meta = (len(data),hashlib.sha1(data).hexdigest(),1)
        part = self.root/'file.zip.part'
        part.write_bytes(data[:2])
        with patch.dict(sa.ARCHIVES,{'file.zip':meta},clear=True), patch('urllib.request.urlopen') as read:
            stream = read.return_value.__enter__.return_value
            stream.url = 'https://archive.org/example'
            stream.headers = {'Content-Range':'bytes 0-5/6'}
            with self.assertRaisesRegex(ValueError,'range'):
                sa.acquire(self.root)
            self.assertEqual(part.read_bytes(),data[:2])
            stream.headers = {'Content-Range':'bytes 2-5/6'}
            stream.read.return_value = data[2:]
            sa.acquire(self.root)
            self.assertEqual((self.root/'file.zip').read_bytes(),data)
            read.reset_mock()
            sa.acquire(self.root)
            read.assert_not_called()

    def test_counter_survey(self):
        import community_evidence as ce
        from PIL import Image
        import csv
        labels = {}
        image = Image.new('RGB',(256,384))
        with (self.root/'evidence.csv').open('w') as out:
            writer = csv.writer(out)
            writer.writerow(('fingerprint','code','frames','status','screen','identity'))
            for value in [1,41,39]:
                ram = bytes(123)+bytes([value])+bytes(4194304-124)
                key = sha256(ram).hexdigest()
                (self.root/(key+'.ram')).write_bytes(ram)
                image.save(self.root/(key+'.png'))
                labels[key] = value
                writer.writerow((key,'TEST','','review required',sha256(image.tobytes()).hexdigest(),'rev 0'))
        self.assertEqual(ce.survey(self.root,labels),[123])
        with self.assertRaises(ValueError):
            ce.survey(self.root,{key:39})
        image.putpixel((0,0),(255,0,0))
        image.save(self.root/(key+'.png'))
        with self.assertRaises(ValueError):
            ce.survey(self.root,labels)
        (self.root/(key+'.ram')).write_bytes(bytes(4194304))
        with self.assertRaises(ValueError):
            ce.survey(self.root,labels)

    def test_public_pairs(self):
        import struct
        import zlib
        import community_evidence as ce
        pack = struct.pack
        ram = bytearray(4194304)
        ram[0x3ffe0c:0x3ffe10] = b'TEST'
        ram[0x3ffe1e] = 1
        mem = pack('<4sII',b'WRAM',1,len(ram))+ram
        pixels = b'\x1f\x00'*98304
        gpu = pack('<I',1)+pixels+bytes(32)
        def chunk(num, data):
            return pack('<II',num,len(data))+data
        def state(raw, offset=0):
            data = zlib.compress(raw)
            return b'DeSmuME SState\0\0'+pack('<4I',12,90600,len(raw)+offset,len(data))+data
        end = pack('<I',0xffffffff)
        raw = chunk(4,mem)+chunk(7,gpu)+end
        blob = state(raw)
        self.assertEqual(ce.pair(blob,{'TEST'}),('TEST',1,90600,ram,pixels))
        self.assertEqual(ce.preview(pixels).getpixel((0,383)),(255,0,0))
        with self.assertRaises(ValueError):
            ce.pair(blob,{'TESP'})
        for bad in (blob[:-1], blob+b'x', state(raw,-1), state(raw,1),
                    state(raw[:-4]), state(chunk(4,mem)+raw),
                    state(chunk(4,mem+mem)+chunk(7,gpu)+end),
                    state(chunk(4,mem)+chunk(7,gpu[:-1])+end)):
            with self.assertRaises(ValueError):
                ce.pair(bad,{'TEST'})
        items = [('one',None,'TEST',len(blob)),('two',None,'TEST',len(blob))]
        rows = list(ce.audit(items,lambda *_:blob,{}, {'TEST'},self.root))
        self.assertEqual(rows[1]['duplicate'],'one')
        self.assertEqual(len(list(self.root.glob('*.ram'))),1)

    def test_community_matches(self):
        import community_evidence as ce
        import gzip
        raw = b'version 1\nromSerial NTR-TEST-USA\nromChecksum 1234ABCD\n|...|\n'
        index = {('TEST','1234ABCD'):{('TEST','F'*40)}}
        self.assertEqual(ce.movie(gzip.compress(raw),index,1)[0],'TEST')
        for change in (b'savestate xxx\n',b'sram x\n',b'binary 1\n',b'version 1\n'):
            with self.assertRaises(ValueError):
                ce.movie(change+raw,index)
        for args in [(raw,index,2),(raw,{},1),(raw.replace(b'TEST',b'TESP'),index,1)]:
            with self.assertRaises(ValueError):
                ce.movie(*args)
        index[('TEST','1234ABCD')].add(('TEST','0'*40))
        with self.assertRaises(ValueError):
            ce.movie(raw,index)
        for key in ('A'*32,'B'*40):
            buf = BytesIO()
            with ZipFile(buf,'w') as z:
                z.writestr('Header.txt','Platform NDS\nCore MelonDS\nSHA1 '+key+'\n')
                z.writestr('Input Log.txt','|...|\n')
            self.assertEqual(ce.movie(buf.getvalue(),{key:{('ABCD','B'*40)}},1)[0],'ABCD')

    def test_archive_sources(self):
        import community_evidence as ce
        url = ce.ARCHIVE+'DeSmuME%200.9.6%20saves.zip/Game%2Ftest.ds1'
        page = '<a href="'+url[6:]+'">Game/test.ds1</a> <td id="size">127</tr>'
        self.assertEqual(list(ce.members(page)),[(url,'Game/test.ds1',127)])
        for bad in (page.replace('archive.org','example.org'),page.replace('Game','..'),
                    page.replace('.ds1','.nds'),page.replace('127','99999999')):
            self.assertEqual(list(ce.members(bad)),[])
        with patch.object(ce,'urlopen') as net:
            with self.assertRaises(FileNotFoundError):
                ce.obtain(self.root,url,False)
            net.assert_not_called()


if __name__=='__main__':
    unittest.main()
