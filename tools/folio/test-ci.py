"""Check Folio's GitHub job graph and exercise the actual candidate shell gates offline."""
import json
import os
from pathlib import Path
import subprocess
import yaml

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
assert jobs['endurance']['strategy']['matrix']['mode'] == ['extended', 'soak']
assert jobs['endurance']['if'] == 'inputs.extended'
assert any('test-stress.py ui/banana-ui smoke' in s.get('run','') for s in jobs['source']['steps'])
long_gate = jobs['require-extended']
assert set(long_gate['needs']) == {'source', 'endurance'}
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
for source_result in ('success', 'skipped', 'cancelled', 'failure'):
    for endurance in ('success', 'skipped', 'cancelled', 'failure'):
        exercise(long_gate['steps'][0]['run'], dict(SOURCE=source_result, ENDURANCE=endurance),
                 source_result == endurance == 'success')
print('PASS Plus job graph, local and CI targets, 29 candidate and 16 endurance outcomes')
