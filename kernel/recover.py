#!/usr/bin/env python3
"""Recover a complete kernel bundle only from a trusted matching main build."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import policy

REPO=os.environ.get('REPO','soltros/ubuntu_packages')
WORKFLOW='kernel-build.yml'


def api(path):
    return json.loads(subprocess.check_output(['gh','api',f'repos/{REPO}/{path}'],text=True))


def trusted(run):
    return (run.get('event') in ('push','workflow_dispatch')
            and run.get('head_branch')=='main'
            and (run.get('head_repository') or {}).get('full_name')==REPO
            and run.get('path')=='.github/workflows/'+WORKFLOW
            and run.get('conclusion') in ('success','failure'))


def matches_recipe(sha):
    # Compare every build-defining file (including the original config) at the
    # build's trusted commit with the currently checked-out main tree.
    for path in policy.INPUTS:
        local=subprocess.check_output(['git','rev-parse','HEAD:'+path],cwd=policy.ROOT,text=True).strip()
        if api(f'contents/{path}?ref={sha}')['sha']!=local:
            return False
    return True


def installed(directory,suite):
    wanted=policy.identity(suite)
    entries={p.name:policy.deb_fields(p) for p in directory.glob('*.deb')}
    for name in wanted[2]:
        if not any(x.get('Package')==name and x.get('Version')==wanted[1] and x.get('Architecture')=='amd64'
                   and (name!=policy.META or x.get('Depends')==policy.expected_dependencies(suite))
                   for x in entries.values()):
            return False
    return True


def retain_two(directory,suite):
    """Keep two complete versioned Soltros kernel generations, never stock kernels."""
    suffix=f'-soltros-{suite}'
    groups={}
    for deb in directory.glob('*.deb'):
        info=policy.deb_fields(deb)
        name=info['Package']
        if not name.endswith(suffix) or info.get('Architecture')!='amd64':
            continue
        for kind in ('image','headers'):
            prefix='linux-'+kind+'-'
            if name.startswith(prefix):
                release=name[len(prefix):-len(suffix)]
                try:
                    key=policy.version_key(release)
                except ValueError:
                    continue
                groups.setdefault(key,{})[kind]=deb
    complete=sorted((key for key,group in groups.items() if set(group)=={'image','headers'}),reverse=True)
    # Do not drop the active pair if a newer bundle could not be installed.
    active=policy.version_key(policy.pin())
    if active not in complete:
        return
    keep={active}
    keep.update(key for key in complete[:2] if key<=active)
    if len(keep)<2:
        previous=next((key for key in complete if key<active),None)
        if previous:
            keep.add(previous)
    for key,group in groups.items():
        if key<active and key not in keep:
            for deb in group.values():
                deb.unlink()


def recover(directory,suite):
    directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    if installed(directory,suite):
        retain_two(directory,suite)
        return
    name=f'kernel-debs-{suite}'
    runs=api(f'actions/workflows/{WORKFLOW}/runs?branch=main&per_page=12')['workflow_runs']
    for run in runs:
        if not trusted(run):
            continue
        artifacts=api(f"actions/runs/{run['id']}/artifacts?per_page=100")['artifacts']
        if not any(a['name']==name and not a['expired'] for a in artifacts):
            continue
        jobs=api(f"actions/runs/{run['id']}/jobs?per_page=100")['jobs']
        expected=f"build ({policy.suites()[suite]}, {suite})"
        if not any(j['name']==expected and j['conclusion']=='success' for j in jobs):
            continue
        if not matches_recipe(run['head_sha']):
            continue
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(['gh','run','download',str(run['id']),'--repo',REPO,'--name',name,'--dir',folder],check=True)
            debs=policy.validate_bundle(folder,suite)
            # Do not remove the existing set until the complete replacement is validated.
            # Never downgrade a metapackage if a stale pin is accidentally introduced.
            target=policy.identity(suite)[1]
            old_meta=[]
            for old in directory.glob('*.deb'):
                info=policy.deb_fields(old)
                if info['Package'] in debs:
                    if subprocess.run(['dpkg','--compare-versions',info['Version'],'gt',target]).returncode==0:
                        raise ValueError('Refusing to downgrade '+info['Package'])
                    old_meta.append(old)
            for old in old_meta:
                old.unlink()
            for deb in debs.values():
                shutil.copy2(deb,directory/deb.name)
            retain_two(directory,suite)
            print(f'Recovered complete {suite} kernel bundle from trusted run {run["id"]}',flush=True)
            return
    print(f'{suite}: no trusted matching kernel bundle yet; preserving published kernels',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--suite',required=True,choices=policy.suites())
    args=parser.parse_args()
    recover(args.directory,args.suite)
