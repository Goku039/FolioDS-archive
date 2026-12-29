"""Exercise machine-derived structures and licensed text import without a network."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from source_tables import discover, generate, compile_all
from wiki_routes import book, screens, sections, REV, LICENSE
import walks


def example(addresses,labels=('Chapter 1','Chapter 2','Chapter 3'),values=(0,8,9)):
    lines = []
    for i,(label,value) in enumerate(zip(labels,values)):
        code = '+'.join(f'{address:08X}+{value:08X}' for address in addresses[i])
        lines.append(f'cheat{i}_desc = "{label}"\ncheat{i}_code = "{code}"')
    return '\n'.join(lines)


class Inference(unittest.TestCase):
    def test_fields(self):
        for tag,width in [(0,4),(1,2),(2,1)]:
            address = tag<<28 | 0x02001000
            table, = discover(example([(address,)]*3))
            self.assertEqual(table.width,width)
            mapping = dict(zip(table.labels,['','Two','Three']))
            text = generate('TSTP-1',table,mapping)
            self.assertIn(f'field 02001000 -1 {width} ',text)
            self.assertIn('page Three 9\n',text)
            self.assertNotIn('page Two 0',text)
            for bad in [replace(table,addresses=(0x02400000,)),replace(table,values=(0,8,8)),
                        replace(table,values=(0,8,2**(width*8))),replace(table,kind='array')]:
                with self.assertRaises(ValueError):
                    generate('TSTP-1',bad,mapping)
            for bad in [{},dict.fromkeys(table.labels,'One')]:
                with self.assertRaises(ValueError):
                    generate('TSTP-1',table,bad)
            with self.assertRaises(ValueError):
                generate('TSTP-256',table,mapping)

    def test_mirror_and_array(self):
        text = example([(0x02001000,0x02001004)]*3)
        table, = discover(text)
        self.assertEqual(table.kind,'mirror')
        mapping = dict(zip(table.labels,['','Two','Three']))
        self.assertIn('page Two 8 8\n',generate('TSTP-1',table,mapping))
        self.assertFalse(list(discover(text.replace('02001004+00000009','02001004+00000008'))))
        self.assertFalse(list(discover('cheat9_desc = "Battle Background"\n'+text)))
        self.assertFalse(list(discover(example([(0x02400000,)]*3))))
        array, = discover(example([(0x02001000+i*8,) for i in range(3)]))
        self.assertEqual(array.kind,'array')
        with self.assertRaises(ValueError):
            generate('TSTP-1',array,mapping)

    def test_changed_source(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            text = example([(0x02001000,)]*3)
            table, = discover(text)
            mapping = dict(zip(table.labels,['','Two','Three']))
            (p/'tables.json').write_text(json.dumps([dict(version='TSTP-0',record='Test',
                                                            table=vars(table),mapping=mapping)]))
            (p/'Test.cht').write_text(text)
            (p/'TSTP.walk').write_text('# live TSTP-0\n# selection\nTwo|a|b|c|d\nThree|a|e|f|g\n')
            compile_all(p,p,True,p)
            (p/'Test.cht').write_text(text.replace('Chapter 3','Stage 3'))
            with self.assertRaises(ValueError):
                compile_all(p,p,True,p)

    def test_text_format(self):
        paragraph = 'Go to the east gate. Tap the lock with the stylus. '*18
        lines = [part for page in screens(paragraph) for part in page]
        self.assertTrue(all(0<len(x)<=76 for x in lines))
        self.assertEqual(' '.join(lines),paragraph.strip())
        body = '{{Header Nav}}\n==Start==\nUse {{ds|A}} by [[Gate|the door]].\n== NES differences ==\nGaps.'
        self.assertEqual(list(sections(body,'Room')),[('Start','Use A by the door.')])
        with self.assertRaises(ValueError):
            list(sections('[[unclosed','Room'))
        page = dict(title='City/Gate',revisions=[dict(revid=42,slots={'main':{'*':body}})])
        spec = dict(codes=['TSTP'],title='City',scope='Gate',first='Open the gate.',chapters=[dict(revision=42,name='Gate')])
        text = book(spec,{42:page})
        self.assertIn(LICENSE,text)
        self.assertIn(REV+'42',text)
        with self.assertRaises(ValueError):
            book(spec,{42:dict(page,title='Another/Gate')})

    def test_bundled_chapters(self):
        for spec in json.loads((walks.route_compiler.ROUTES/'chapters.json').read_text()):
            path = walks.packs/(spec['codes'][0]+'.walk')
            data = path.read_text('ascii')
            self.assertIn('StrategyWiki contributors',data)
            self.assertIn(LICENSE,data)
            self.assertEqual([l[9:] for l in data.splitlines() if l.startswith('# source '+REV)],
                             [REV+str(c['revision']) for c in spec['chapters']])
            self.assertEqual(walks.parse(path)[0],spec['codes'])


if __name__=='__main__':
    unittest.main()
