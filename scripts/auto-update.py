#!/usr/bin/env python3
"""Refresh checksum-pinned binary recipes using the existing upstream scan."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
AUTO = frozenset(('brave', 'chatgpt', 'codex', 'lichii', 'recomplauncher',
                  'sharpemu', 'waterfox', 'vacuumtube', 'fresh', 'bitwarden',
                  'zettlr', 'discord', 'silo', 'browseros', 'addwater', 'hideout', 'xemu', 'xenia', 'quick-settings-tray'))
SHA256 = re.compile(r'^[a-f0-9]{64}$')


def get_json(url):
    headers = {'User-Agent': 'soltros-ubuntu-autoupdate',
               'Accept': 'application/vnd.github+json'}
    if url.startswith('https://api.github.com/') and os.getenv('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers),
                                timeout=40) as response:
        return json.load(response)


def hash_download(url, deb_name=None, version=None, arch=None):
    """Hash the real download, and verify package identity where applicable."""
    with tempfile.NamedTemporaryFile(suffix='.deb' if deb_name else '.bin') as temp:
        sha = hashlib.sha256()
        req = urllib.request.Request(url,
                                     headers={'User-Agent': 'soltros-ubuntu-autoupdate'})
        with urllib.request.urlopen(req, timeout=180) as response:
            if not response.geturl().startswith('https://'):
                raise ValueError('Non-HTTPS download redirect')
            while chunk := response.read(1024 * 1024):
                sha.update(chunk)
                temp.write(chunk)
        temp.flush()
        if deb_name:
            control = subprocess.check_output(
                ['dpkg-deb', '-f', temp.name], text=True)
            fields = dict(line.split(': ', 1) for line in control.splitlines()
                          if ': ' in line and not line[0].isspace())
            actual = [fields.get('Package'), fields.get('Version'),
                      fields.get('Architecture')]
            if actual != [deb_name, version, arch]:
                raise ValueError('Upstream DEB metadata mismatch: ' + repr(actual))
        return sha.hexdigest()


def assets_for(track, latest, tag_override=None, release_id=None):
    tag = tag_override or track.get('prefix', '') + latest
    base = 'https://api.github.com/repos/' + track['repo'] + '/releases/'
    if release_id is not None:
        if type(release_id) is not int or release_id <= 0:
            raise ValueError('Invalid release ID')
        # Release IDs avoid ambiguous URL routing when a Git tag contains '/'.
        release = get_json(base + str(release_id))
    else:
        release = get_json(base + 'tags/' + urllib.parse.quote(tag, safe=''))
    if release['tag_name'] != tag or release.get('draft'):
        raise ValueError('Release tag mismatch')
    if release.get('prerelease') and track['kind'] != 'prerelease':
        raise ValueError('Unexpected prerelease')
    return {asset['name']: asset for asset in release.get('assets', [])}


def update_one(name, p, row):
    latest, current = row['latest'], p.get('upstream_version', p['version'])
    if p['kind'] in ('meson', 'dub', 'xemu', 'xenia', 'extension'):
        track = p['track']
        ref = latest if track['kind'] == 'commit' else track.get('prefix', '') + latest
        commit = get_json('https://api.github.com/repos/' + track['repo'] + '/commits/' + urllib.parse.quote(ref, safe=''))
        sha = commit['sha']
        if not re.fullmatch(r'[a-f0-9]{40}', sha):
            raise ValueError('Invalid upstream commit')
        result = dict(p, rev=sha)
        if track['kind'] == 'commit':
            stamp = re.sub(r'[^0-9]', '', commit['commit']['committer']['date'])[:14]
            base = p['version'].split('+git')[0].split('~git')[0]
            result['version'] = base + '+git' + stamp + '.' + sha[:7]
        else:
            result['version'] = latest
        subprocess.run(['dpkg', '--validate-version', result['version']], check=True)
        subprocess.run(['dpkg', '--compare-versions', result['version'], 'gt', p['version']], check=True)
        return result
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._~+-]*', latest) or latest == current:
        raise ValueError('Invalid new version')
    track = p['track']
    kind = track['kind']
    if kind not in ('release', 'prerelease', 'release_asset', 'chatgpt', 'discord'):
        raise ValueError('Unsupported tracking kind')
    if p['kind'] not in ('deb', 'archive', 'appdir'):
        raise ValueError('Source build requires review')
    assets = {}
    if name == 'chatgpt':
        urls = {arch: ('https://persistent.oaistatic.com/codex-app-prod/linux/deb/'
                        'pool/main/c/chatgpt/chatgpt_' + latest + '_' + arch + '.deb')
                for arch in p['architectures']}
    elif name == 'discord':
        url = row.get('url', '')
        if not url.startswith('https://stable.dl2.discordapp.net/distro/app/stable/linux/x64/'):
            raise ValueError('Unexpected Discord download host')
        urls = {'amd64': url}
    else:
        tag_override = None
        release_id = None
        if kind == 'release_asset':
            source = row.get('url', '')
            prefix = 'https://github.com/' + track['repo'] + '/releases/download/'
            if not source.startswith(prefix):
                raise ValueError('Missing trusted release asset link')
            # The asset filename is the final component; the tag can contain
            # slashes (e.g. browserclaw/v0.54.0.7), escaped or unescaped.
            rest = source[len(prefix):]
            if '/' not in rest:
                raise ValueError('Missing release tag or filename')
            tag_override = urllib.parse.unquote(rest.rsplit('/', 1)[0])
            if not tag_override or not tag_override.startswith(track.get('tag_prefix', '')):
                raise ValueError('Unexpected release tag')
            if row.get('release_tag', tag_override) != tag_override:
                raise ValueError('Release tag does not match scanned asset URL')
            release_id = row.get('release_id')
        # Waterfox distributes Linux tarballs on its CDN, not GitHub release assets.
        if name != 'waterfox':
            assets = assets_for(track, latest, tag_override, release_id)
        urls = {}
        for arch, old in p['downloads'].items():
            previous = old['url']
            if name == 'waterfox':
                new = previous.replace('/' + current + '/', '/' + latest + '/').replace(
                    'waterfox-' + current + '.tar.bz2', 'waterfox-' + latest + '.tar.bz2')
                if previous == new or not new.startswith('https://cdn.waterfox.com/'):
                    raise ValueError('Waterfox URL format changed')
                urls[arch] = new
                continue
            filename = urllib.parse.unquote(urllib.parse.urlsplit(previous).path.rsplit('/', 1)[-1])
            new_name = filename.replace(current, latest)
            if kind == 'release_asset' and arch == 'amd64':
                new_name = urllib.parse.unquote(
                    urllib.parse.urlsplit(row['url']).path.rsplit('/', 1)[-1])
            asset = assets.get(new_name)
            if not asset:
                raise ValueError('Expected asset absent: ' + new_name)
            new = asset['browser_download_url']
            prefix = 'https://github.com/' + track['repo'] + '/releases/download/'
            if not new.startswith(prefix):
                raise ValueError('Unexpected release asset host')
            if kind == 'release_asset' and arch == 'amd64' and new != row['url']:
                raise ValueError('Release asset changed since scan')
            urls[arch] = new
    if set(urls) != set(p['architectures']):
        raise ValueError('Missing architecture download')
    result = json.loads(json.dumps(p))
    result['version'] = latest
    for arch, url in urls.items():
        filename = urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit('/', 1)[-1])
        digest = assets.get(filename, {}).get('digest', '')
        digest = digest[7:] if digest and digest.startswith('sha256:') else ''
        if name == 'browseros':
            with tempfile.NamedTemporaryFile(suffix='.deb') as temp:
                subprocess.run(['curl', '-fLsS', '--proto', '=https', '--proto-redir', '=https', '--max-time', '600', '-o', temp.name, url], check=True)
                package, version, architecture = [subprocess.check_output(['dpkg-deb', '-f', temp.name, field], text=True).strip() for field in ('Package', 'Version', 'Architecture')]
                if (package, architecture) != (p['deb_name'], arch):
                    raise ValueError('BrowserOS package identity changed')
                subprocess.run(['dpkg', '--compare-versions', version, 'gt', p['version']], check=True)
                with open(temp.name, 'rb') as stream:
                    actual_digest = hashlib.file_digest(stream, 'sha256').hexdigest()
                if digest and digest != actual_digest:
                    raise ValueError('BrowserOS digest mismatch')
                digest = actual_digest
                result['version'] = version
                result['upstream_version'] = latest
        if not SHA256.fullmatch(digest):
            deb = p.get('upstream_deb_name', p.get('deb_name', name)) if p['kind'] == 'deb' else None
            digest = hash_download(url, deb_name=deb, version=latest, arch=arch)
        result['downloads'][arch] = {'url': url, 'sha256': digest}
    return result


def apply(packages, rows):
    changed, failures = [], []
    for row in rows:
        name = row['package']
        if row['status'] != 'update' or name not in AUTO or name not in packages:
            continue
        try:
            packages[name] = update_one(name, packages[name], row)
            changed.append(name)
        except Exception as exc:
            failures.append(name + ': ' + str(exc))
    return changed, failures


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', type=Path, default=ROOT / 'packages.json')
    ap.add_argument('--report', type=Path, default=ROOT / 'update-report.json')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    packages = json.loads(args.manifest.read_text())
    rows = json.loads(args.report.read_text())
    for row in rows:
        if row['status'] == 'error':
            print('Upstream check failed; retaining existing pin:', row['package'], flush=True)
    changed, failures = apply(packages, rows)
    for failure in failures:
        print('Manual review required:', failure, flush=True)
    print('Updated:', ', '.join(changed) or '(none)', flush=True)
    if changed and not args.dry_run:
        args.manifest.write_text(json.dumps(packages, indent=2) + '\n')
    if os.getenv('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
            output.write('attention=' + str(bool(failures) or any(row['status'] == 'error' for row in rows)).lower() + '\n')
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
            summary.write('## Package updater\n\nUpdated: ' +
                          (', '.join(changed) or 'none') + '\n\n')
            if failures:
                summary.write('Manual review: ' + '; '.join(failures) + '\n')


if __name__ == '__main__':
    main()
