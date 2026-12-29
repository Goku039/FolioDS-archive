"""Exercise machine-derived structures and licensed text import without a network."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from source_tables import discover, generate, compile_all
from wiki_routes import book, screens, sections, REV, LICENSE
import walks
import source_references as refs
from quest_routes import quests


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

    def test_index(self):
        # A title entry, a different edition and a Q&A page are not guides.
        rows = '<tr><td><a href="/ds/123-first">A &amp; B</a></td>'
        rows += '<td><a href="/ds/123-first/faqs">Guides</a></td></tr>'
        self.assertEqual(list(refs.faq_rows(rows)),[('/ds/123-first/faqs','A & B')])
        for bad in [rows.replace('/ds/','/gba/'),rows.replace('first/faqs','other/faqs'),
                    rows.replace('faqs','answers')]:
            self.assertFalse(list(refs.faq_rows(bad)))
        self.assertEqual(list(refs.super_rows('<a href="/guides/a/">Title</a>')),[('/guides/a/','Title')])
        self.assertFalse(list(refs.ign_rows({'results':{'bindings':[{'link':{'value':'../bad'}}]}})))

    def test_unlocks(self):
        table, = discover(example([(0x22001000+i*20,) for i in range(3)],
                         labels=[f'Chapter {i} Unlocked' for i in range(2,5)],values=(1,1,1)))
        mapping = dict(zip(table.labels,['C2','C3','C4']))
        text = generate('TSTP-1',table,mapping,'chapter-unlocks')
        self.assertIn('page C3 1 1 0',text)
        self.assertNotIn('page C2 0 0 0',text)
        for bad in [replace(table,addresses=(0x02001000,0x02001014,0x02001029)),
                    replace(table,values=(1,2,1)),replace(table,width=4),replace(table,labels=table.labels[::-1])]:
            with self.assertRaises(ValueError):
                generate('TSTP-1',bad,mapping,'chapter-unlocks')
        self.assertFalse(list(discover('cheat9_desc = "Item Slot 1 Mod Codes"\n'+
                         example([(0x02001000,)]*3,labels=['Map A','Map B','Map C']))))

    def test_quests(self):
        text = (walks.route_compiler.ROUTES/'YAAE.quests').read_text()
        content = quests(text)
        self.assertEqual(content.count('|Quest / '),186)  # 185 rounds plus index
        self.assertIn('ZA|Quest / A-5|Break all 3 yellow blocks.',content)
        self.assertIn("ZVprime|Quest / V'-5|Free Artemis",content)
        self.assertIn('Quest / Iota-5|Defeat the Machine Alien.',content)
        self.assertNotIn("W'-5",content)
        for bad in [text.replace('A-1','B-1',1),text.replace('45|s','0|s',1),
                    text.replace('Artemis','Neith'),text.split('Iota-5')[0]]:
            with self.assertRaises(ValueError):
                quests(bad)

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
