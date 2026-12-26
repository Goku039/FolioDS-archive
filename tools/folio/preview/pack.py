"""Pack a self-contained local walkthrough from firmware captures and a settings export."""
import base64
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
def write_page(theme_font, embedded, dest):
    def read(name):
        return (here/name).read_text()
    html = read('index.html').replace('@shell', read('shell.html')).replace('@style', read('shell.css'))
    html = html.replace('@fontdata', theme_font).replace('@data', embedded)
    dest.write_text(html.replace('@js', read('menus.js') + '\n' + read('walkthrough.js')))

# Reuse the shipped fixtures when iterating on browser controls without a cross build.
if len(sys.argv) == 3:
    source, dest = map(Path, sys.argv[1:])
    old = source.read_text()
    font = old.split('data:font/ttf;base64,', 1)[1].split(')', 1)[0]
    fixtures = old.split('<script>\n', 1)[1].split('\n', 1)[0]
    assert fixtures.startswith('const original=') and ' wav=' in fixtures
    if '"ds-top-base"' not in fixtures:
        sys.exit('Use the DS Original preview or repack from fresh captures and a theme folder.')
    write_page(font, fixtures, dest)
    sys.exit(0)

theme, frames, table, dest = map(Path, sys.argv[1:])
def enc(path):
    return base64.b64encode(path.read_bytes()).decode()
def js(value):
    return json.dumps(value, separators=(',', ':')).replace('<', r'\u003c')
items = {}
for line in table.read_text().splitlines():
    icon, section, k, label, kind, at, help_text, sub, summary, *opts = line.split('\t')[:-1]
    if k == 'theme':
        opts, at = ['Folio DS Blue'], 0
    if k == 'about':
        help_text = 'Folio DS Alpha 1.2.1 for the RG DS Plus. Based on BananaOS 0.8.1.'
    items.setdefault(section, []).append(dict(icon=icon, k=k, label=label, kind=int(kind),
        at=int(at), help=help_text, sub=sub, summary=summary, opts=opts))
names = ['fav', 'recent', 'recent2']
for prefix, count in [('g', 6), ('b', 7), ('h', 4), ('game', 5), ('pause', 7)]:
    names.extend(prefix + str(i) for i in range(count))
png = {f'{n}-{s}': enc(frames / f'{n}-{s}.png') for n in names for s in ('top', 'bot')}
png.update({'sprite-' + p.stem: enc(p) for p in (theme/'hardware').glob('*.png')})
layers = ['top-base', 'topbar-wifi', 'topbar-wifi-offline', 'topbar-ds-original',
          'battery-user/level-08', 'calendar-focus', 'calendar-row6-overlay']
for hand, count, digits in [('h', 72, 3), ('m', 60, 2), ('s', 60, 2)]:
    layers.extend(f'clock/{hand}-{i:0{digits}d}' for i in range(count))
png.update({'ds-' + name: enc(theme/(name + '.png')) for name in layers})
wav = {p.stem: enc(p) for p in (theme/'sounds').glob('*.wav')}
write_page(enc(theme/'fonts/Nintendo-DS-BIOS.ttf'),
           f'const original={js(items)}, png={js(png)}, wav={js(wav)};', dest)
print(len(items), 'settings sections,', sum(map(len, items.values())), 'rows')
