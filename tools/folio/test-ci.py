"""Check Folio's GitHub job graph and exercise the actual candidate shell gates offline."""
from itertools import product
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import yaml
from developer import candidate
from stress_plan import NAVIGATION, WIDTHS, REPLAY_WORKERS, replay_range

repo = Path(__file__).resolve().parents[2]


def workflow(name):
    f = repo/'.github'/'workflows'/name
    return yaml.load(f.read_text(), Loader=yaml.BaseLoader)


def exercise(script, env, expect, cwd=None):
    output = subprocess.run(['bash', '-eo', 'pipefail', '-c', script],
                            cwd=cwd, env=dict(os.environ, **env), capture_output=True, text=True)
    assert (output.returncode == 0) == expect, (env, output.stdout, output.stderr)


ci = workflow('ci.yml')['jobs']
source = workflow('folio-source-checks.yml')
assert 'push' not in source['on']  # one source job per push via CI
assert source['on']['workflow_call']['inputs']['extended']['default'] == 'false'
assert 'inputs.image' in ci['folio-regression']['with']['extended']
assert 'needs' not in ci['image']
assert set(ci['boot']['needs']) == {'image','boot-host'}
assert ci['boot-host']['strategy']['matrix']['host'] == ['ubuntu-24.04','ubuntu-24.04-arm']
assert "needs.boot-host.result == 'success'" in ci['boot']['if']
assert ci['boot']['strategy']['matrix']['lane'] == ['system','controls']
assert ci['boot']['strategy']['fail-fast'] == 'false'
for name in ('image', 'boot'):
    assert ci[name]['strategy']['matrix']['board'] == ['rgds-plus']
    assert "github.event_name == 'workflow_dispatch' && inputs.image" in ci[name]['if']
assert ci['sync']['strategy']['matrix']['suite'] == ['sync', 'sync-slots']
assert ci['sync']['strategy']['fail-fast'] == 'false'
assert any(step.get('run') == 'make test-ci-ui' for step in ci['checks']['steps'])
assert any(step.get('run') == 'ui/tests/${{ matrix.suite }}.sh' for step in ci['sync']['steps'])
for target, expected in [('test', 'ui/tests/run.sh'), ('test-ci-ui', 'ui/tests/run.sh --ci-ui')]:
    lines = subprocess.check_output(['make', '-n', '-o', 'ui', target], cwd=repo, text=True).splitlines()
    assert [line for line in lines if line.startswith('ui/tests/run.sh')] == [expected]
jobs = source['jobs']
assert jobs['endurance']['strategy']['matrix']['mode'] == list(NAVIGATION)
assert jobs['endurance']['strategy']['fail-fast']=='false'
assert WIDTHS==(640,1024)
for w in WIDTHS:
    assert [i for width,span in NAVIGATION.values() if width==w for i in span]==list(range(50))
workers=[int(x) for x in jobs['replay']['strategy']['matrix']['worker']]
assert workers==list(range(REPLAY_WORKERS))
assert [i for worker in workers for i in replay_range(worker)]==list(replay_range(0,1))==list(range(720))
assert jobs['renderer']['if'] == "inputs.extended || (github.event_name == 'workflow_dispatch' && inputs.replay)"
assert jobs['replay']['needs'] == 'renderer' and 'if' not in jobs['replay']
assert jobs['replay']['strategy']['fail-fast'] == 'false'
worker_step = jobs['replay']['steps'][-1]
assert worker_step['name'] == candidate.replay_step
assert 'if' not in worker_step and 'continue-on-error' not in worker_step
assert worker_step['env']['DIGEST'] == '${{ needs.renderer.outputs.sha256 }}'
assert worker_step['run'].index('sha256sum -c -') < worker_step['run'].index('test-stress.py replay-bin/banana-ui replay-${{ matrix.worker }}')
# Exercise the actual checksum command without installing packages or starting a renderer.
verify_renderer = worker_step['run'].split('chmod +x', 1)[0]
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'replay-bin/banana-ui'
    binary.parent.mkdir()
    binary.write_bytes(b'renderer')
    digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    exercise(verify_renderer, {'DIGEST':digest}, True, tmp)
    exercise(verify_renderer, {'DIGEST':''}, False, tmp)
    binary.write_bytes(b'renderer!')
    exercise(verify_renderer, {'DIGEST':digest}, False, tmp)
    binary.unlink()
    exercise(verify_renderer, {'DIGEST':digest}, False, tmp)
assert jobs['leaks']['if'] == 'inputs.extended'
assert 'tools/folio/test-launcher-leaks.sh' in jobs['leaks']['steps'][-1]['run']
assert 'replay' not in jobs['endurance']['if']
assert jobs['endurance']['if'] == 'inputs.extended'
assert any('test-stress.py ui/banana-ui smoke' in s.get('run','') for s in jobs['source']['steps'])
long_gate = jobs['require-extended']
assert set(long_gate['needs']) == {'source', 'sanitizer', 'endurance', 'leaks', 'renderer', 'replay'}
assert long_gate['steps'][0]['env'] == {
    name.upper(): '${{ needs.' + name + '.result }}' for name in long_gate['needs']
}
for triggered in (ci['image']['if'], ci['boot']['if'], ci['candidate']['if'],
                  ci['folio-regression']['with']['extended']):
    assert "github.event_name == 'push' && startsWith(github.ref, 'refs/heads/folio/candidate/')" in triggered
assert 'inputs.retest' not in ci['candidate']['if']
assert 'inputs.retest' in ci['boot']['if'] and "needs.image.result == 'success'" in ci['boot']['if']
image_steps = ci['image']['steps']
def position(fragment):
    return next(i for i,s in enumerate(image_steps) if fragment in s.get('run',''))

restore, save = [i for i,s in enumerate(image_steps) if s.get('with',{}).get('path') == 'output/rgds-plus']
assert image_steps[restore]['uses'].startswith('actions/cache/restore@')
assert image_steps[save]['uses'].startswith('actions/cache/save@')
assert 'restore-keys' not in image_steps[restore]['with']
assert image_steps[restore]['with']['key'] == image_steps[save]['with']['key']
assert position('ci-build.sh tools') < restore < position('ci-build.sh deps') < save
required_checks = [position(s) for s in ('ci-build.sh image', 'ci-build.sh slots',
                                         'check-artifact-exec.sh', 'ci-image.py write')]
assert save < min(required_checks) and required_checks == sorted(required_checks)
for i in required_checks:
    assert 'if' not in image_steps[i] and 'continue-on-error' not in image_steps[i]

# Exercise the actual fan-out, including failures from early and late workers.
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    images = root/'output/rgds-plus/images'
    images.mkdir(parents=True)
    (root/'tools').mkdir()
    (root/'tools/check-artifact-exec.sh').write_text(
        'touch "$GITHUB_WORKSPACE/seen/${1#./}"\ntest "${1#./}" != "$FAIL"\n')
    script = image_steps[required_checks[2]]['run']
    files = ['rootfs.squashfs', 'banana-rgds-plus-1.update.tar',
             'banana-rgds-plus.img.gz', 'additional.img']
    for name in files:
        (images/name).touch()
    for failure in ['', *files]:
        (root/'seen').mkdir(exist_ok=True)
        exercise(script, {'GITHUB_WORKSPACE': tmp, 'FAIL': failure}, not failure, root)
        assert sorted(p.name for p in (root/'seen').iterdir()) == sorted(files)
        for name in files:
            (root/'seen'/name).unlink()
    for missing in files[:3]:
        (images/missing).unlink()
        exercise(script, {'GITHUB_WORKSPACE': tmp, 'FAIL': ''}, False, root)
        (images/missing).touch()

boot_step = next(s for s in ci['boot']['steps'] if 'qemu-boot.sh' in s.get('run',''))
assert boot_step['env']['FOLIO_PAD_TESTS'] == '${{ matrix.lane }}'
assert 'boot-run.sh sh tools/qemu-boot.sh' in boot_step['run']
assert 'continue-on-error' not in boot_step and 'if' not in boot_step
boot_steps = [s.get('run','') for s in ci['boot']['steps']]
verify = next(i for i,s in enumerate(boot_steps) if 'ci-image.py verify' in s and 'ci-image.py retest' in s)
assert verify < next(i for i,s in enumerate(boot_steps) if 'qemu-boot.sh' in s)
assert long_gate['if'] == 'always() && inputs.extended'
gate = ci['candidate']
required = {'checks', 'sync', 'studio', 'platform', 'folio-regression', 'image', 'boot-host', 'boot'}
assert set(gate['needs']) == required and 'always()' in gate['if']
script = gate['steps'][0]['run']


def check(results, passed):
    exercise(script, {'RESULTS': json.dumps({job: {'result': result} for job, result in results.items()})}, passed)


good = dict.fromkeys(required, 'success')
check(good, True)
for job in required:
    check({k: v for k, v in good.items() if k != job}, False)
    for outcome in ('skipped', 'cancelled', 'failure'):
        check({**good, job: outcome}, False)
outcomes = ('success', 'skipped', 'cancelled', 'failure')
names = tuple(long_gate['steps'][0]['env'])
for results in product(outcomes, repeat=len(names)):
    env = dict(zip(names, results))
    exercise(long_gate['steps'][0]['run'], env, all(r == 'success' for r in results))
print('PASS Plus job graph, local and CI targets, 33 candidate and',
      len(outcomes)**len(names), 'endurance outcomes')
