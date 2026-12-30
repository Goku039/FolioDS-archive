"""Exercise the incremental builder using a disposable launcher and scraper."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

source = Path(__file__).with_name('dev-build.py')
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    tool = root/'tools/folio/dev-build.py'
    tool.parent.mkdir(parents=True)
    shutil.copyfile(source, tool)
    ui = root/'ui'
    src = ui/'src'
    src.mkdir(parents=True)
    cache = root/'cache'
    build = cache/'host/ui'
    (ui/'Makefile').write_text("""-include app.d scrape.d
%.o: src/%.cpp
	$(CXX) $(CXXFLAGS) -MMD -MP -c $< -o $@
banana-ui: app.o
	$(CXX) $^ -o $@
banana-scrape: scrape.o
	$(CXX) $^ -o $@
""")
    (src/'app.cpp').write_text('#include "value.h"\nint main(){return VALUE;}\n')
    (src/'scrape.cpp').write_text('int main(){return 0;}\n')
    header = src/'value.h'
    header.write_text('#define VALUE 1\n')

    def run(passed=True, sdk='v1'):
        env=dict(os.environ, FOLIO_DEV_CACHE=str(cache), FOLIO_SDK_ID=sdk, UI_INC='-Isrc')
        p = subprocess.run(['python3', tool, 'host'], env=env, capture_output=True, text=True)
        assert (p.returncode == 0) == passed, p.stderr
        assert (cache/'host/ready.json').exists() == passed

    run()
    def times():
        return [(build/name).stat().st_mtime_ns for name in ('app.o','scrape.o')]
    initial=times()
    run()
    assert times()==initial
    header.write_text('#define VALUE 2\n')
    os.utime(header,(1,1))
    run()
    one=times()
    assert one[0]!=initial[0] and one[1]==initial[1]
    assert subprocess.run([build/'banana-ui']).returncode==2
    run(sdk='v2')
    assert all(a!=b for a,b in zip(one,times()))
    header.write_text('#error Broken fixture\n')
    run(False, sdk='v2')
    header.write_text('#define VALUE 3\n')
    run(sdk='v2')
    assert subprocess.run([build/'banana-ui']).returncode==3
    print('PASS no-op, changed header with old timestamp, SDK change, failed build, recovery')
