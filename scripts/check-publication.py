#!/usr/bin/env python3
"""Keep update issues open until the exact pinned versions reach signed APT."""
import json
import os
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
URL='https://github.com/soltros/ubuntu_packages/releases/download/apt-stonking/Packages'


def expected(packages, suite='stonking'):
    result={}
    for name,p in packages.items():
        if suite not in p.get('supported_suites', [suite]):
            continue
        version=p['version']
        if p['kind']!='deb' or name=='brave' or p.get('repackage'):
            version+='-'+p.get('revision','1soltros1')+'~'+suite
        result[p.get('deb_name',name)]=version
    return result


def published_versions(index):
    published={}
    for paragraph in index.split('\n\n'):
        fields={}
        for line in paragraph.splitlines():
            if line and not line[0].isspace() and ': ' in line:
                key,value=line.split(': ',1);fields[key]=value
        if fields.get('Architecture') in ['amd64','all']:
            published.setdefault(fields.get('Package'),set()).add(fields.get('Version'))
    return published


def missing_versions(packages,index,suite='stonking'):
    published=published_versions(index)
    return [f'{name}={version}' for name,version in expected(packages,suite).items() if version not in published.get(name,set())]


def optimized_version(pin, suite):
    return pin['version'].split('~')[0]+'~'+suite


def optimized_present(pin, index, suite):
    return optimized_version(pin, suite) in published_versions(index).get('xemu-perf', set())


if __name__=='__main__':
    packages=json.loads((ROOT/'packages.json').read_text())
    pin=json.loads((ROOT/'experiments/xemu/package.json').read_text())
    ready=True
    optimized_ready=True
    for suite in json.loads((ROOT/'scripts/suites.json').read_text()):
        try:
            url=URL.replace('apt-stonking', 'apt-'+suite)
            with urllib.request.urlopen(url,timeout=30) as response:index=response.read().decode()
            missing=missing_versions(packages,index,suite)
            ready=ready and not missing
            print(suite+(': published pins match.' if not missing else ': waiting for '+', '.join(missing)))
            if not optimized_present(pin,index,suite):
                optimized_ready=False
                print(suite+': waiting for xemu-perf='+optimized_version(pin,suite))
        except OSError as error:
            ready=False
            optimized_ready=False
            print(suite+': cannot confirm publication: '+str(error))
    if os.environ.get('GITHUB_OUTPUT'):
        with Path(os.environ['GITHUB_OUTPUT']).open('a') as stream:
            stream.write('ready='+str(ready).lower()+'\n')
            stream.write('optimized_ready='+str(optimized_ready).lower()+'\n')
