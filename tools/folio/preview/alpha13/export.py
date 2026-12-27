"""Bake the preview's independent drawing layers for the software renderer."""
import argparse
import base64
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent


def part(file, start='', end=''):
    data = (HERE / (file + '.js')).read_text()
    return data[data.index(start):data.index(end) if end else None]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('font', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    code = '\n'.join([
        '''let U,D;
        const clamp=n=>Math.max(0,Math.min(1,n)),accent=()=>'#62849b';
        function rect(c,x,y,w,h,col){c.fillStyle=col;c.fillRect(x,y,w,h)}
        function clock(){}''',
        part('../menus', 'const font=', 'function para('),
        part('classic', 'const categories=', 'const homes='),
        part('classic', 'const set=', 'function cursor('),
        part('classic', 'function help(', 'function clock('),
        part('controls', 'const glyphs=', '// The legacy'),
        part('device', 'const swatches=', 'const branchIndex'),
        part('device', 'function osHelp(', 'function positions('),
        part('home'), part('classic-art'), part('export')
    ])
    font = base64.b64encode(args.font.read_bytes()).decode()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        page = browser.new_page()
        page.set_content('<style>@font-face{font-family:BIOS;src:url(data:font/ttf;base64,' + font + ')}</style>')
        page.add_script_tag(content=code)
        images = page.evaluate("async()=>{await document.fonts.load('14px BIOS');return emit()}")
        browser.close()
    args.output.mkdir(parents=True, exist_ok=True)
    for key, value in images.items():
        (args.output / (key + '.png')).write_bytes(base64.b64decode(value))


if __name__ == '__main__':
    main()
