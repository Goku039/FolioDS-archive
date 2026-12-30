"""Bind downloaded public CI images to their successful image job and reviewed inputs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

card = 'banana-rgds-plus.img.gz'
record = 'folio-ci-image.json'
harness = {'tools/folio/qemu-backend.sh','tools/qemu-boot.sh','tools/qemu-lib.sh','tools/folio/setup-vm.sh','tools/folio/emulator-vm.sh',
           'tools/folio/pad-worker.sh','tools/folio/superdrastic-pad.sh','tools/folio/test-ds-pad.c'}


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def digest(path):
    require(path.is_file() and not path.is_symlink(), 'Missing or unsafe image')
    with path.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()


def check_source(run, jobs, repo, branch, run_id):
    require(run['id'] == int(run_id) and run['path'] == '.github/workflows/ci.yml'
            and run['event'] in ('workflow_dispatch','push') and run['head_branch'] == branch
            and run['head_repository']['full_name'] == repo, 'Wrong workflow, fork or branch')
    require(run['status'] == 'completed', 'Wait for the original run to finish')
    require(any(j['name']=='image (rgds-plus)' and j['conclusion']=='success'
                and j['head_sha']==run['head_sha'] for j in jobs), 'No successful Plus image job')
    return run['head_sha']


def check_changes(base, head):
    require(subprocess.call(['git','merge-base','--is-ancestor',base,head])==0,
            'Image must be from this revision or an ancestor')
    files = subprocess.check_output(['git','diff','--no-renames','--name-only','-z',base,head]).decode()
    require(set(files.split('\0')) - {''} <= harness,
            'Changes outside the boot harness require a fresh image')


def metadata(directory, sha, run_id):
    return dict(sha=sha, run_id=str(run_id), board='rgds-plus', sha256=digest(directory/card))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['write','verify','retest'])
    parser.add_argument('directory',type=Path)
    args = parser.parse_args()
    sha = os.environ['GITHUB_SHA']
    run_id = os.environ['GITHUB_RUN_ID']
    if args.mode == 'retest':
        repo = os.environ['GITHUB_REPOSITORY']
        run_id = os.environ['RETEST']
        require(re.fullmatch('[1-9][0-9]{0,18}',run_id), 'Invalid run ID')
        def fetch(suffix):
            return json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/actions/runs/{run_id}'+suffix]))
        previous = check_source(fetch(''),fetch('/jobs?per_page=100')['jobs'],repo,
                                os.environ['GITHUB_REF_NAME'],run_id)
        check_changes(previous,sha)
        sha = previous
    evidence = metadata(args.directory,sha,run_id)
    path = args.directory/record
    if args.mode == 'write':
        with path.open('x') as f:
            json.dump(evidence,f,sort_keys=True)
    else:
        require(path.is_file() and not path.is_symlink() and json.loads(path.read_text()) == evidence,
                'Image digest or originating run mismatch')
    print(args.mode, json.dumps(evidence))


if __name__ == '__main__':
    main()
