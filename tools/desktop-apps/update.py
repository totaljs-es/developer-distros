#!/usr/bin/env python3
"""Brings tools/desktop-apps/apps.json up to the latest releases of the TotalDesktop apps.

    tools/desktop-apps/update.py            # every app: the newest <app>-v<version> release that has Linux packages
    tools/desktop-apps/update.py totalsql   # only these apps

It reads the releases of totaljs-es/totaljs-desktop with `gh`, takes the .deb of amd64 and arm64 and their sums from the
SHA256SUMS.txt of the release, and writes them in apps.json, which says exactly which files the repository serves.
build.py checks every file against these sums. The name of the package of a new app is read from its .deb (it is downloaded
to the cache once); the others keep what apps.json says, and so does an epoch.
"""
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIST = HERE / 'apps.json'
CACHE = ROOT / 'build' / 'desktop-apps-cache'
REPOSITORY = 'totaljs-es/totaljs-desktop'
TAG = re.compile(r'^([a-z0-9]+)-v(\d+)\.(\d+)\.(\d+)$')
ARCHES = ('amd64', 'arm64')

sys.path.insert(0, str(HERE))
from debs import download, control_of  # noqa: E402


def releases():
    out = subprocess.check_output(['gh', 'api', '--paginate', f'repos/{REPOSITORY}/releases?per_page=100',
                                   '--jq', '.[] | {tag: .tag_name, draft, prerelease, assets: [.assets[].name]}'])
    return [json.loads(line) for line in out.decode().splitlines() if line.strip()]


def newest(all_releases):
    best = {}
    for release in all_releases:
        match = TAG.match(release['tag'])
        if not match or release['draft'] or release['prerelease']:
            continue
        app, version = match.group(1), tuple(int(n) for n in match.groups()[1:])
        debs = {arch: [a for a in release['assets'] if a.endswith(f'-linux-{arch}.deb')] for arch in ARCHES}
        if not all(len(debs[arch]) == 1 for arch in ARCHES) or 'SHA256SUMS.txt' not in release['assets']:
            continue
        if app not in best or version > best[app][0]:
            best[app] = (version, release['tag'], {arch: debs[arch][0] for arch in ARCHES})
    return best


def sums(tag):
    with urlopen(f'https://github.com/{REPOSITORY}/releases/download/{tag}/SHA256SUMS.txt') as response:
        text = response.read().decode()
    result = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and re.fullmatch(r'[0-9a-f]{64}', parts[0]):
            result[parts[1].lstrip('*')] = parts[0]
    return result


def main(only):
    data = json.loads(LIST.read_text()) if LIST.exists() else {'apps': [], 'transitional': []}
    known = {app['id']: app for app in data['apps']}
    for app, (version, tag, assets) in sorted(newest(releases()).items()):
        if only and app not in only:
            continue
        checksums = sums(tag)
        files = {}
        for arch, asset in assets.items():
            if asset not in checksums:
                sys.exit(f'{tag}: {asset} is not in SHA256SUMS.txt')
            files[arch] = {'asset': asset, 'sha256': checksums[asset]}
        entry = known.get(app, {'id': app})
        entry.update({'release': tag, 'version': '.'.join(map(str, version)), 'files': files})
        if 'package' not in entry:
            path = download(REPOSITORY, tag, files['amd64']['asset'], files['amd64']['sha256'], CACHE)
            entry['package'] = control_of(path)['Package']
        if known.get(app) is not entry:
            data['apps'].append(entry)
        known[app] = entry
        print(f'{entry["package"]:<14} {entry["version"]:<8} {tag}')
    data['apps'].sort(key=lambda app: app['id'])
    LIST.write_text(json.dumps(data, indent=2) + '\n')


if __name__ == '__main__':
    main(set(sys.argv[1:]))
