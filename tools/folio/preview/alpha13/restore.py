"""Rebuild a local 1.3.3 HTML preview with live vector and pixel drawings."""
from pathlib import Path
import json
import sys

def restore(text, art):
    def swap(s, left, right, replacement):
        start = s.index(left)
        end = s.index(right, start)
        return s[:start] + replacement + s[end:]
    prefix = '\nObject.assign(png,'
    pos = text.index(prefix) + len(prefix)
    end = text.index(');\n', pos)
    data = json.loads(text[pos:end])
    data = {k:v for k,v in data.items() if not k.startswith(('boot','ref'))}
    text = text[:pos]+json.dumps(data, separators=(',',':'))+text[end:]
    text = swap(text, 'function ref(c,id,','function grid(c,','')
    text = swap(text, 'function badge(c,name,','function help(name,',art+'\n')
    text = swap(text, 'function bootFrame(){\n const t=elapsed(),n=', 'function drawLibrary()', '')
    text = text.replace('set(U);ref(U,5,0,0,256,192,0,0,256,192,true)','languageIntro()')
    text = text.replace('ref(D,5,170,136,43,15,x+26,y+8)',"japanese(D,x+26,y+9,'日本語')")
    assert 'ref(c,' not in text
    return text

if __name__ == '__main__':
    source, dest = map(Path,sys.argv[1:])
    dest.write_text(restore(source.read_text(),Path(__file__).with_name('classic-art.js').read_text()))
