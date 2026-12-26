#!/usr/bin/env python3
"""Stable-only kernel.org discovery, package identity and publication checks."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / 'kernel'
FEED = 'https://www.kernel.org/releases.json'
INDEX = 'https://github.com/soltros/ubuntu_packages/releases/download/apt-{suite}/Packages'
META = 'linux-soltros-stable'
VERSION = re.compile(r'[0-9]+\.[0-9]+\.[0-9]+\Z')
INPUTS = ('kernel/pin.json', 'kernel/recipe.json', 'kernel/elementary-amd64.config',
          'kernel/desktop.config', 'kernel/policy.py', 'kernel/build.sh', '.github/workflows/kernel-build.yml', 'scripts/suites.json')


def suites():
    return json.loads((ROOT/'scripts/suites.json').read_text())


def version_key(version):
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        raise ValueError('Expected an upstream stable X.Y.Z version')
    return tuple(map(int, version.split('.')))


def urls(version):
    major = version_key(version)[0]
    base = f'https://cdn.kernel.org/pub/linux/kernel/v{major}.x/linux-{version}'
    return base+'.tar.xz', base+'.tar.sign'


def latest_stable(feed):
    candidates = []
    for release in feed['releases']:
        if release.get('moniker') != 'stable' or release.get('iseol') is not False:
            continue
        version = release['version']
        source, signature = urls(version)
        if (release.get('source'), release.get('pgp')) != (source, signature):
            raise ValueError('Unexpected kernel.org stable source/signature URL')
        candidates.append(version)
    if not candidates:
        raise ValueError('kernel.org did not advertise an active stable release')
    return max(candidates, key=version_key)


def fetch(url):
    req=urllib.request.Request(url, headers={'User-Agent':'soltros-stable-kernel'})
    with urllib.request.urlopen(req, timeout=45) as response:
        return response.read()


def pin():
    version = json.loads((HERE/'pin.json').read_text())['version']
    version_key(version)
    return version


def recipe():
    value=json.loads((HERE/'recipe.json').read_text())
    if type(value['revision']) is not int or value['revision'] < 1:
        raise ValueError('Invalid kernel packaging revision')
    if hashlib.sha256((HERE/'elementary-amd64.config').read_bytes()).hexdigest() != value['config_sha256']:
        raise ValueError('Baseline config changed: review it, update its SHA256 and increment revision')
    if hashlib.sha256((HERE/'desktop.config').read_bytes()).hexdigest() != value['profile_sha256']:
        raise ValueError('Desktop profile changed: review it, update its SHA256 and increment revision')
    return value


def check_profile(config):
    # Do not silently lose selected features to renamed symbols or dependencies.
    settings = set(Path(config).read_text().splitlines())
    missing = []
    for line in (HERE/'desktop.config').read_text().splitlines():
        if line.startswith('CONFIG_') or line.startswith('# CONFIG_'):
            if line not in settings:
                missing.append(line)
    if missing:
        raise ValueError('Kconfig did not retain: ' + ', '.join(missing))


def identity(suite, version=None, revision=None):
    if suite not in suites():
        raise ValueError('Unknown Ubuntu suite')
    version = version or pin()
    version_key(version)
    revision = recipe()['revision'] if revision is None else revision
    if type(revision) is not int or revision < 1:
        raise ValueError('Invalid revision')
    release=f'{version}-soltros-{suite}'
    if revision > 1:
        release += f'-r{revision}'
    debversion=f'{version}-{revision}soltros1~{suite}'
    return release, debversion, (f'linux-image-{release}', f'linux-headers-{release}', META)


def fields(text):
    return dict(line.split(': ',1) for line in text.splitlines()
                if line and not line[0].isspace() and ': ' in line)


def expected_dependencies(suite):
    _, version, (image, headers, _) = identity(suite)
    return f'{image} (= {version}), {headers} (= {version}), initramfs-tools | linux-initramfs-tool, kmod'


def versions_present(index, suite):
    _, version, names=identity(suite)
    stanzas=[fields(s) for s in index.split('\n\n')]
    return all(any(x.get('Package')==name and x.get('Version')==version
                   and x.get('Architecture')=='amd64'
                   and (name != META or x.get('Depends') == expected_dependencies(suite))
                   for x in stanzas) for name in names)


def deb_fields(path):
    return fields(subprocess.check_output(['dpkg-deb','-f',str(path)],text=True))


def validate_bundle(directory, suite):
    release, version, names=identity(suite)
    found={}
    for path in Path(directory).rglob('*.deb'):
        info=deb_fields(path)
        name=info['Package']
        if name not in names or name in found or info.get('Architecture')!='amd64' or info.get('Version')!=version:
            raise ValueError(f'Unexpected kernel package: {path.name} ({info})')
        if path.stat().st_size >= 2_000_000_000:
            raise ValueError(f'Kernel DEB exceeds GitHub release asset limit: {path.name}')
        if name == META:
            if info.get('Depends') != expected_dependencies(suite):
                raise ValueError('Invalid tracking package dependencies')
        else:
            contents=subprocess.check_output(['dpkg-deb','--contents',str(path)],text=True)
            if '/certs/signing_key.pem' in contents:
                raise ValueError('Private module signing key must not be shipped')
            if name==names[0]:
                for required in (f'./boot/vmlinuz-{release}',f'./boot/config-{release}', f'/modules/{release}/'):
                    if required not in contents:
                        raise ValueError('Missing kernel payload: '+required)
            elif f'./usr/src/linux-headers-{release}/' not in contents:
                raise ValueError('Missing kernel headers')
        found[name]=path
    if set(found)!=set(names):
        raise ValueError('Incomplete kernel bundle: '+str(set(names)-set(found)))
    return found


def status():
    ready=True
    for suite in suites():
        try:
            ok=versions_present(fetch(INDEX.format(suite=suite)).decode(),suite)
        except (OSError,ValueError) as error:
            print(f'{suite}: cannot confirm kernel publication: {error}')
            ok=False
        if not ok:
            ready=False
        print(f'{suite}: kernel {pin()} '+('published' if ok else 'pending'))
    return ready


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('refresh')
    sub.add_parser('status')
    sub.add_parser('matrix')
    info=sub.add_parser('info');info.add_argument('suite')
    config=sub.add_parser('check-profile')
    config.add_argument('file',type=Path)
    audit=sub.add_parser('validate');audit.add_argument('directory',type=Path);audit.add_argument('suite')
    args=parser.parse_args()
    recipe()
    if args.action=='refresh':
        latest=latest_stable(json.loads(fetch(FEED)))
        current=pin()
        if version_key(latest)>version_key(current):
            (HERE/'pin.json').write_text(json.dumps({'version':latest},indent=2)+'\n')
            print(f'Updated stable kernel: {current} -> {latest}')
        else:
            print(f'Current stable pin: {current}; upstream stable: {latest} (never downgrade)')
    elif args.action=='status':
        ready=status()
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'],'a') as out:
                out.write('ready='+str(ready).lower()+'\n')
    elif args.action=='matrix':
        print(json.dumps({'include':[{'ubuntu':ubuntu,'suite':suite} for suite,ubuntu in suites().items()]}))
    elif args.action=='info':
        release, version, names=identity(args.suite)
        print(json.dumps({'upstream':pin(),'release':release,'version':version,'packages':names,
                          'source':urls(pin())[0],'pgp':urls(pin())[1],'depends':expected_dependencies(args.suite)}))
    elif args.action=='check-profile':
        check_profile(args.file)
    elif args.action=='validate':
        validate_bundle(args.directory,args.suite)
        print(f'{args.suite}: kernel bundle validated')


if __name__=='__main__':
    main()
