"""Run with Python Playwright and Chromium, a disposable full BananaOS card image and the Alpha 1.1 download."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from tempfile import TemporaryDirectory
from struct import pack
import sys
import shutil
sd, fw = (Path(s).resolve() for s in sys.argv[1:])
html = Path(__file__).with_name('preflight.html').resolve()
with sync_playwright() as pl, TemporaryDirectory() as tmp:
    br=pl.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
    page=br.new_page(viewport={'width':960,'height':920})
    errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.on('request',lambda req:errors.append(req.url) if req.url!='http://127.0.0.1/preflight.html' else None)
    page.route('**/*',lambda route:route.abort())
    page.route('http://127.0.0.1/preflight.html',lambda route:route.fulfill(path=str(html)))
    page.goto('http://127.0.0.1/preflight.html')
    def check(inp,what,out,css):
        page.locator('#'+inp).set_input_files(str(what))
        page.wait_for_function('id=>document.getElementById(id).className.length>0',arg=out,timeout=15000)
        got=page.locator('#'+out)
        print(what.name,got.inner_text()[:105],flush=True)
        assert got.get_attribute('class')==css
    tmp=Path(tmp)
    corrupt=tmp/'bad.img'
    with sd.open('rb') as f, corrupt.open('wb') as g:
        g.write(f.read(16*1024));g.truncate(2 * 1024**3)
        g.seek(1024);g.write(b'\0'*128)
    check('disk',corrupt,'layout','bad')
    check('disk',fw,'layout','bad')
    check('disk',sd,'layout','ok')
    src=tmp/'original'/'Test.dsv';src.parent.mkdir()
    save=bytes(range(256))*2048
    src.write_bytes(save+bytes(86)+pack('<I',len(save))+bytes(16)+b'|-DESMUME SAVE-|')
    page.locator('#source').set_input_files(str(src))
    for i,(name,data,css) in enumerate([
        ('Test.dsv',b'x'*300,'bad'),('Test.dsv',b'x'*512,'bad'),('Wrong.dsv',src.read_bytes(),'bad'),
        ('Test.dsv',save+bytes(106)+b'|-DESMUME SAVE-|','bad'),('Test.sav',save,'warn'),('Test.sav',b'a'*len(save),'bad'),('Test.dsv',src.read_bytes(),'ok')]):
        copy=tmp/str(i)/name;copy.parent.mkdir();copy.write_bytes(data)
        check('copy',copy,'match',css)
    wrong=tmp/'bad.img.gz'
    with wrong.open('wb') as g:g.truncate(fw.stat().st_size)
    check('firmware',src,'hash','bad')
    check('firmware',wrong,'hash','bad')
    check('firmware',fw,'hash','ok')
    for w in [360,640,960]:
        page.set_viewport_size({'width':w,'height':920})
        assert page.evaluate('document.body.scrollWidth <= innerWidth')
    page.get_by_text('Clear selections').click()
    page.wait_for_load_state()
    assert not page.locator('#source').input_value()
    assert not errors,errors
    print('PASS checks, responsive layout, no remote requests')
    br.close()
