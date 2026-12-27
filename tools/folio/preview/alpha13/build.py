"""Build the offline Alpha 1.3 walkthrough using local, user-provided reference assets."""
from pathlib import Path
import base64, json, sys, re
here = Path(__file__).resolve().parent
def read(n): return (here/n).read_text()
def encode(f): return base64.b64encode(f.read_bytes()).decode()
source, dest = map(Path, sys.argv[1:])
old = source.read_text()
font = old.split('data:font/ttf;base64,', 1)[1].split(')',1)[0]
fixtures = old.split('<script>\n',1)[1].split('\n',1)[0]
assert fixtures.startswith('const original=')
# The original reference frames are no longer needed.
refs = {}
for name in ('page-icon','orchard-top','orchard-bottom'):
    refs[name]=encode(here/(name+'.png'))
refs['sprite-favorite']=encode(here/'favorite.png')
html=read('../index.html').replace('@shell',read('../shell.html')).replace('@style',read('../shell.css'))
html=html.replace('1.2.1','1.3.11').replace('</style>',read('preview.css')+'</style>')
html=html[:html.index('<nav ')] + read('controls.html') + html[html.index('</aside>'):]
js=read('../menus.js') + '\n' + read('../walkthrough.js') + '\n' + read('classic.js').replace('// @controls',read('controls.js')).replace('// @folio-settings',read('device.js')).replace('// @setup',read('setup.js')).replace('// @home',read('home.js')).replace('// @download',read('download.js'))
for module in ('classic-art','cards','library','per-game','local-files','companion'):
    js=js.replace('// @'+module,read(module+'.js'))
js=js.replace("draw('clock/s-'+two(d.getSeconds()),40,120,240,240);",'')
html=html.replace('<title>', '<!--\n'+(here.parent.parent.parent.parent/'LICENSE').read_text()+'\n-->\n<title>')
html=html.replace('@fontdata',font).replace('@data',re.sub(r'Alpha (?:1\.2\.1|1\.[34](?:\.\d+)?) for','Alpha 1.3.11 for',fixtures)+'\nObject.assign(png,'+json.dumps(refs,separators=(',',':'))+');')
dest.write_text(html.replace('@js',js.replace('Alpha 1.2.1','Alpha 1.3.11')))
