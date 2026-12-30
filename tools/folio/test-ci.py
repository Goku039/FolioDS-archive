"""Check Folio's GitHub job graph and exercise the actual candidate shell gates offline."""
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import yaml
from stress_plan import NAVIGATION, WIDTHS, REPLAY_WORKERS, replay_range

repo = Path(__file__).resolve().parents[2]


def workflow(name):
    f = repo/'.github'/'workflows'/name
    return yaml.load(f.read_text(), Loader=yaml.BaseLoader)


def exercise(script, env, expect):
    output = subprocess.run(['bash', '-eo', 'pipefail', '-c', script],
                            env=dict(os.environ, **env), capture_output=True, text=True)
    assert (output.returncode == 0) == expect, (env, output.stdout, output.stderr)


ci = workflow('ci.yml')['jobs']
source = workflow('folio-source-checks.yml')
assert 'push' not in source['on']  # one source job per push via CI
assert source['on']['workflow_call']['inputs']['extended']['default'] == 'false'
assert 'inputs.image' in ci['folio-regression']['with']['extended']
assert 'needs' not in ci['image']
assert ci['boot']['needs'] == 'image'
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
assert jobs['endurance']['strategy']['matrix']['mode'] == ['soak', *NAVIGATION]
assert jobs['endurance']['strategy']['fail-fast']=='false'
assert WIDTHS==(640,1024)
for w in WIDTHS:
    assert [i for width,span in NAVIGATION.values() if width==w for i in span]==list(range(50))
workers=[int(x) for x in jobs['replay']['strategy']['matrix']['worker']]
assert workers==list(range(REPLAY_WORKERS))
assert [i for worker in workers for i in replay_range(worker)]==list(replay_range(0,1))==list(range(720))
assert 'inputs.replay' in jobs['replay']['if']
assert 'replay' not in jobs['endurance']['if']
assert jobs['endurance']['if'] == 'inputs.extended'
assert any('test-stress.py ui/banana-ui smoke' in s.get('run','') for s in jobs['source']['steps'])
long_gate = jobs['require-extended']
assert set(long_gate['needs']) == {'source', 'sanitizer', 'endurance'}
assert long_gate['steps'][0]['env'] == {
    name.upper(): '${{ needs.' + name + '.result }}' for name in long_gate['needs']
}
for triggered in (ci['image']['if'], ci['boot']['if'], ci['candidate']['if'],
                  ci['folio-regression']['with']['extended']):
    assert "github.event_name == 'push' && startsWith(github.ref, 'refs/heads/folio/candidate/')" in triggered
assert 'inputs.retest' not in ci['candidate']['if']
assert 'inputs.retest' in ci['boot']['if'] and "needs.image.result == 'success'" in ci['boot']['if']
assert any('ci-image.py write' in s.get('run','') for s in ci['image']['steps'])
boot_steps = [s.get('run','') for s in ci['boot']['steps']]
verify = next(i for i,s in enumerate(boot_steps) if 'ci-image.py verify' in s and 'ci-image.py retest' in s)
assert verify < next(i for i,s in enumerate(boot_steps) if 'qemu-boot.sh' in s)
assert long_gate['if'] == 'always() && inputs.extended'
gate = ci['candidate']
required = {'checks', 'sync', 'studio', 'platform', 'folio-regression', 'image', 'boot'}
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
for results in product(outcomes, repeat=3):
    env = dict(zip(('SOURCE', 'SANITIZER', 'ENDURANCE'), results))
    exercise(long_gate['steps'][0]['run'], env, all(r == 'success' for r in results))
print('PASS Plus job graph, local and CI targets, 29 candidate and 64 endurance outcomes')
