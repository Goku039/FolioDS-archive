"""Find existing full CI for a clean developer commit and avoid a duplicate dispatch."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from stress_plan import NAVIGATION, REPLAY_WORKERS

project='Goku039/FolioDS'
repo=Path(__file__).resolve().parents[3]
required={'checks','studio','platform','sync (sync)','sync (sync-slots)',
          'image (rgds-plus)','boot (rgds-plus)','folio-regression / source',
          'folio-regression / sanitizer',*(f'folio-regression / endurance ({mode})' for mode in NAVIGATION),
          'folio-regression / leaks','folio-regression / renderer',
          *(f'folio-regression / replay ({i})' for i in range(REPLAY_WORKERS)),
          'folio-regression / endurance (soak)','folio-regression / require-extended',
          'RG DS Plus candidate checks'}


def api(path):
    return json.loads(subprocess.check_output(['gh','api',f'repos/{project}/'+path]))


def git(*args):
    return subprocess.check_output(['git',*args],cwd=repo,text=True).strip()


def verdict(run, jobs, sha):
    if (run['head_sha']!=sha or run['head_repository']['full_name']!=project
            or run['path']!='.github/workflows/ci.yml'
            or run['event'] not in ('push','workflow_dispatch')):
        return 'unrelated'
    full = next((job for job in jobs if job['name']=='image (rgds-plus)'),None)
    if run['status']!='completed':
        return 'pending'
    if not full or full['conclusion']=='skipped':
        return 'incomplete'
    if run['conclusion']!='success':
        return 'failed'
    passed={job['name'] for job in jobs if job['conclusion']=='success'
            and job['head_sha']==sha and job['run_id']==run['id']}
    if not required <= passed:
        return 'incomplete'
    soak=next(job for job in jobs if job['name']=='folio-regression / endurance (soak)')
    for step in soak['steps']:
        if step['name']=='Exercise RG DS Plus launcher' and step['conclusion']=='success':
            elapsed=datetime.fromisoformat(step['completed_at'])-datetime.fromisoformat(step['started_at'])
            if elapsed.total_seconds()>=7200:
                return 'verified'
    return 'incomplete'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start',action='store_true',help='Dispatch a full run if none exists')
    args=parser.parse_args()
    sha=git('rev-parse','HEAD')
    if git('status','--porcelain'):
        raise SystemExit('Commit changes first')
    data=api('actions/workflows/ci.yml/runs?head_sha='+sha+'&per_page=100')
    if data['total_count']>len(data['workflow_runs']):
        raise SystemExit('Review run history manually')
    for run in data['workflow_runs']:
        if run['event'] not in ('push','workflow_dispatch'):
            continue
        jobs=api(f"actions/runs/{run['id']}/jobs?per_page=100")['jobs']
        result=verdict(run,jobs,sha)
        if result=='unrelated':
            continue
        if result=='verified':
            print('Full GitHub results already available for',sha,run['html_url'])
            print('Private image and device checks are separate.')
            return
        if result in ('failed','pending') or run['conclusion']!='success':
            raise SystemExit(f"Review {run['html_url']} before another run")
        if any(j['name']=='image (rgds-plus)' and j['conclusion']!='skipped' for j in jobs):
            raise SystemExit('Incomplete candidate evidence: '+run['html_url'])
    if not args.start:
        raise SystemExit('No completed full run found. No jobs started.')
    branch=git('branch','--show-current')
    if branch not in ('folio/ds-first-run','folio/developer-tools') and not branch.startswith('folio/candidate/'):
        raise SystemExit('Dispatch only from the Folio working, developer or candidate branches')
    if api('git/ref/heads/'+branch)['object']['sha']!=sha:
        raise SystemExit('Remote head differs from reviewed commit')
    subprocess.run(['gh','workflow','run','ci.yml','--repo',project,'--ref',branch,
                    '-f','image=true'],check=True)
    print('Requested full verification. Confirm the workflow SHA before using results.',sha)


if __name__=='__main__':
    main()
