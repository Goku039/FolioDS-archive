"""Synthetic metadata and negative tests for bulk compilation. No games or service."""
import csv
from pathlib import Path
import tempfile
import unittest

from route_compiler import ROUTES, STAGES, audit, compile_route, discover


class Routes(unittest.TestCase):
    def test_discover(self):
        entries = []
        for i,stage in enumerate(STAGES):
            for name,value in [('No',1),('Perfect',101)]:
                idx = len(entries)
                entries.append(f'cheat{idx}_desc = "World {stage} {name} Score"\n'
                               f'cheat{idx}_code = "2{0x0200abcd+i:07X}+{value:08X}"')
        data = '\n'.join(entries)
        self.assertEqual(list(discover(data)),[('Scores',0x0200abcd)])
        for bad in (data.replace('00000065','00000064'),data+'\n'+entries[1],
                    '\n'.join(entries[:-1]),data.replace('5-Extra','5-Secret')):
            self.assertFalse(list(discover(bad)))

    def test_missing_facts(self):
        for code,kind,prefix in [('ASCE','Zones','zone|'),('AYWE','Scores','stage|'),
                                 ('AY9E','Stars','missions|'),('AY9E','Stars','circuit|')]:
            text = (ROUTES/(code+'.route')).read_text('ascii')
            lines = text.splitlines()
            lines.remove(next(l for l in lines if l.startswith(prefix)))
            with self.assertRaises(ValueError):
                compile_route('\n'.join(lines),{code+'-0':(kind,0x0200abcd)})
            _,generated = compile_route(text,{code+'-0':(kind,0x0200abcd)})
            self.assertEqual(generated.count('# live '),1)
            self.assertEqual(generated.split('# live ')[1].splitlines()[0],code+'-0')

    def test_title_never_activates_a_reader(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = 'Mario  Sonic at the Olympic Games (USA)'
            (root/(name+'.cht')).write_text('cheat0_desc = "Stage 1"')
            inv = root/'inventory.csv'
            inv.write_text('Batch,Code,Title,Guide,Reader revisions,Records\n'
                           '1,FICT,Test,missing,,Mario & Sonic at the Olympic Games (USA) (En)\n'
                           '2,FAKE,Test,missing,,Mario & Sonic at the Olympic Games (USA) (Rev 1)\n')
            out = root/'audit.csv'
            audit(inv,root,out,{})
            with out.open(encoding='utf-8-sig') as f:
                a,b = list(csv.DictReader(f))
            self.assertEqual(a['Database name leads'],name)
            self.assertEqual(b['Database name leads'],'')
            self.assertTrue(all(not r['Reader revisions'] and not r['Recognized tables'] for r in (a,b)))


if __name__=='__main__':
    unittest.main()
