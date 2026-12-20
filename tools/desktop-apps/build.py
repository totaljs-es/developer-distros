#!/usr/bin/env python3
"""Builds the repository of the TotalDesktop apps, for apt and for pacman, signed with the key of the Total.js Developer repository.

    tools/desktop-apps/build.py        # writes build/totaldesktop-repo (TOTALDESKTOP_OUT changes it)

The files are the .deb that the releases of totaljs-es/totaljs-desktop publish, exactly the ones that apps.json names (update.py
writes it): every one is checked against its SHA-256 before it is used. For apt they are served as they are, except where apps.json
gives an epoch (the version is rewritten in the control, nothing else). For pacman the same files become packages of Arch: the
files of the .deb, a .PKGINFO, and the dependencies translated with arch/depends.map.

The key is the one of tools/package-repo/build.sh: TOTALJS_REPO_GNUPGHOME and TOTALJS_REPO_KEY change it (a throwaway key, to try it).
The result is published with tools/desktop-apps/publish.sh. Layout:

    ubuntu/dists/stable/{InRelease,Release,Release.gpg}, ubuntu/dists/stable/main/binary-{amd64,arm64}/Packages(.gz)
    ubuntu/pool/main/t/<package>/<package>_<version>_<arch>.deb
    arch/{x86_64,aarch64}/totaldesktop.db(.tar.gz)(.sig), arch/<arch>/<package>-<version>-1-<arch>.pkg.tar.zst(.sig)
"""
import gzip
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from debs import control_text, download, fields, member, sha256  # noqa: E402

LIST = HERE / 'apps.json'
CACHE = ROOT / 'build' / 'desktop-apps-cache'
OUT = Path(os.environ.get('TOTALDESKTOP_OUT', ROOT / 'build' / 'totaldesktop-repo'))
GNUPGHOME = os.environ.get('TOTALJS_REPO_GNUPGHOME', str(Path.home() / '.config/totaljs/repository-signing'))
KEY = os.environ.get('TOTALJS_REPO_KEY', '95454694523B8D18A376F7D5D722BA35C8427B40')
REPOSITORY = 'totaljs-es/totaljs-desktop'
SUITE = 'stable'
PACMAN = {'amd64': 'x86_64', 'arm64': 'aarch64'}
DATABASE = 'totaldesktop'
PACKAGER = 'Total.js <repository@totaljs.com>'
URL = 'https://github.com/totaljs-es/totaljs-desktop'
NOW = int(os.environ.get('SOURCE_DATE_EPOCH', time.time()))
# the tars of a .deb are GNU and have no file of the Finder: the dpkg of Ubuntu rejects the PAX headers of BSD tar
TAR = ['bsdtar', '--no-xattrs', '--uid', '0', '--gid', '0', '--uname', 'root', '--gname', 'root']
if '--no-mac-metadata' in subprocess.run(['bsdtar', '--help'], capture_output=True, text=True).stdout + \
        subprocess.run(['bsdtar', '--help'], capture_output=True, text=True).stderr:
    TAR.append('--no-mac-metadata')
ENV = {**os.environ, 'COPYFILE_DISABLE': '1', 'GNUPGHOME': GNUPGHOME}


def run(*args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, env=ENV, **kwargs)


def sign(path):
    run('gpg', '--batch', '--yes', '--local-user', KEY, '--detach-sign', '--output', f'{path}.sig', path)


def depends_map():
    table = {}
    for line in (ROOT / 'arch' / 'depends.map').read_text().splitlines():
        parts = line.split('#', 1)[0].split()
        if parts:
            table[parts[0]] = [] if parts[1:] == ['-'] else parts[1:]
    return table


def pacman_depends(text, table, name):
    result = []
    for item in filter(None, (i.strip() for i in text.replace('\n', ' ').split(','))):
        dep = item.split('|')[0].split('(')[0].strip()
        if dep not in table:
            raise SystemExit(f'{name}: the dependency "{dep}" is not in arch/depends.map: add it')
        result += [n for n in table[dep] if n not in result]
    return result


def deb_from(parts, destination):
    """A .deb from its three members (debian-binary first: dpkg reads them in this order)."""
    run(*TAR, '--format=ar', '-cf', destination, *parts[1:], cwd=parts[0])


def with_epoch(source, destination, version):
    """The same .deb with another Version in its control: the data is not touched."""
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        run('bsdtar', '-xf', source, '-C', work)
        control_tar, data_tar = member(source, 'control.tar'), member(source, 'data.tar')
        inside = work / 'control'
        inside.mkdir()
        run('bsdtar', '-xf', work / control_tar, '-C', inside)
        text = (inside / 'control').read_text()
        lines = [f'Version: {version}' if line.startswith('Version:') else line for line in text.splitlines()]
        (inside / 'control').write_text('\n'.join(lines) + '\n')
        (work / control_tar).unlink()
        run(*TAR, '--format', 'gnutar', '-czf', work / 'control.tar.gz', '-C', inside, '.')
        deb_from([work, 'debian-binary', 'control.tar.gz', data_tar], destination)


def transitional(item, destination):
    """An empty package whose only job is to bring in the one that takes its place."""
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        (work / 'debian-binary').write_text('2.0\n')
        control = (f'Package: {item["package"]}\nVersion: {item["version"]}\nArchitecture: all\nMaintainer: {PACKAGER}\n'
                   f'Installed-Size: 0\nDepends: {item["depends"]}\nSection: oldlibs\nPriority: optional\n'
                   f'Description: {item["description"]}\n')
        (work / 'c').mkdir()
        (work / 'c' / 'control').write_text(control)
        (work / 'd').mkdir()
        run(*TAR, '--format', 'gnutar', '-czf', work / 'control.tar.gz', '-C', work / 'c', '.')
        run(*TAR, '--format', 'gnutar', '-czf', work / 'data.tar.gz', '-C', work / 'd', '.')
        deb_from([work, 'debian-binary', 'control.tar.gz', 'data.tar.gz'], destination)


def stanza(deb, relative):
    return f'{control_text(deb)}\nFilename: {relative}\nSize: {deb.stat().st_size}\nSHA256: {sha256(deb)}'


def pacman_package(deb, control, arch, table, directory):
    """The files of the .deb as a package of Arch, and the entry of the database for it."""
    name, version = control['Package'], control['Version'].split(':')[-1] + '-1'
    filename = f'{name}-{version}-{arch}.pkg.tar.zst'
    summary = control.get('Description', name).splitlines()[0].strip()
    depends = pacman_depends(control.get('Depends', ''), table, name)
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        data = subprocess.check_output(['bsdtar', '-xOf', str(deb), member(deb, 'data.tar')])
        subprocess.run(['bsdtar', '-xf', '-', '-C', str(root)], input=data, check=True)
        size = sum(p.lstat().st_size for p in root.rglob('*') if p.is_file() and not p.is_symlink())
        info = [f'pkgname = {name}', f'pkgbase = {name}', f'pkgver = {version}', f'pkgdesc = {summary}', f'url = {URL}',
                f'builddate = {NOW}', f'packager = {PACKAGER}', f'size = {size}', f'arch = {arch}', 'license = custom',
                *[f'depend = {d}' for d in depends]]
        (root / '.PKGINFO').write_text('\n'.join(info) + '\n')
        top = sorted(p.name for p in root.iterdir() if p.name != '.PKGINFO')
        # the list of the files with their sums, as makepkg writes it: `pacman -Qkk` checks an installed package against it
        run(*TAR, '-czf', root / '.MTREE', '--format=mtree',
            '--options=!all,use-set,type,uid,gid,mode,time,size,md5,sha256,link', '.PKGINFO', *top, cwd=root)
        # .PKGINFO first and at that exact path: pacman 7 does not see it as ./.PKGINFO
        tar = subprocess.Popen([*TAR, '-cf', '-', '.PKGINFO', '.MTREE', *top], cwd=root, stdout=subprocess.PIPE, env=ENV)
        run('zstd', '-19', '-q', '-f', '-o', directory / filename, stdin=tar.stdout)
        if tar.wait():
            raise SystemExit(f'{filename}: bsdtar failed')
    package = directory / filename
    sign(package)
    desc = {'FILENAME': filename, 'NAME': name, 'BASE': name, 'VERSION': version, 'DESC': summary,
            'CSIZE': package.stat().st_size, 'ISIZE': size, 'SHA256SUM': sha256(package), 'URL': URL, 'LICENSE': 'custom',
            'ARCH': arch, 'BUILDDATE': NOW, 'PACKAGER': PACKAGER, 'DEPENDS': '\n'.join(depends)}
    return f'{name}-{version}', ''.join(f'%{k}%\n{v}\n\n' for k, v in desc.items() if v != '')


def database(directory, entries):
    db = directory / f'{DATABASE}.db.tar.gz'
    with tarfile.open(db, 'w:gz', format=tarfile.GNU_FORMAT) as tar:
        for folder, desc in sorted(entries):
            for path, content in ((folder, None), (f'{folder}/desc', desc.encode())):
                info = tarfile.TarInfo(path)
                info.mtime = NOW
                if content is None:
                    info.type, info.mode = tarfile.DIRTYPE, 0o755
                    tar.addfile(info)
                else:
                    info.size, info.mode = len(content), 0o644
                    tar.addfile(info, io.BytesIO(content))
    # pacman asks for <name>.db: a copy, because the site is made of plain files
    shutil.copyfile(db, directory / f'{DATABASE}.db')
    sign(db)
    sign(directory / f'{DATABASE}.db')


def release(dists, arches):
    lines = ['Origin: Total.js', 'Label: TotalDesktop', f'Suite: {SUITE}', f'Codename: {SUITE}',
             'Date: ' + time.strftime('%a, %d %b %Y %H:%M:%S UTC', time.gmtime(NOW)),
             f'Architectures: {" ".join(arches)}', 'Components: main',
             'Description: The TotalDesktop apps for the Total.js Developer Distros', 'SHA256:']
    for arch in arches:
        for name in ('Packages', 'Packages.gz'):
            path = dists / 'main' / f'binary-{arch}' / name
            lines.append(f' {sha256(path)} {path.stat().st_size} main/binary-{arch}/{name}')
    (dists / 'Release').write_text('\n'.join(lines) + '\n')
    run('gpg', '--batch', '--yes', '--local-user', KEY, '--armor', '--detach-sign', '--output', dists / 'Release.gpg', dists / 'Release')
    run('gpg', '--batch', '--yes', '--local-user', KEY, '--clearsign', '--output', dists / 'InRelease', dists / 'Release')


def main():
    for command in ('bsdtar', 'zstd', 'gpg'):
        if not shutil.which(command):
            raise SystemExit(f'Missing command: {command}')
    if subprocess.run(['gpg', '--batch', '--list-secret-keys', KEY], capture_output=True, env=ENV).returncode:
        raise SystemExit(f'the key {KEY} is not in {GNUPGHOME}')
    data = json.loads(LIST.read_text())
    table = depends_map()
    if OUT.exists():
        shutil.rmtree(OUT)
    pool, dists = OUT / 'ubuntu' / 'pool' / 'main' / 't', OUT / 'ubuntu' / 'dists' / SUITE
    indexes = {arch: [] for arch in PACMAN}
    dbs = {arch: [] for arch in PACMAN.values()}

    for app in data['apps']:
        name, version = app['package'], app['version']
        full = f'{app["epoch"]}:{version}' if app.get('epoch') else version
        for arch, file in app['files'].items():
            source = download(REPOSITORY, app['release'], file['asset'], file['sha256'], CACHE)
            control = fields(control_text(source))
            if (control.get('Package'), control.get('Version'), control.get('Architecture')) != (name, version, arch):
                raise SystemExit(f'{file["asset"]}: its control says {control.get("Package")} {control.get("Version")} '
                                 f'{control.get("Architecture")}, apps.json says {name} {version} {arch}')
            destination = pool / name / f'{name}_{version}_{arch}.deb'
            destination.parent.mkdir(parents=True, exist_ok=True)
            if full != version:
                with_epoch(source, destination, full)
            else:
                shutil.copyfile(source, destination)
            indexes[arch].append(stanza(destination, destination.relative_to(OUT / 'ubuntu')))
            directory = OUT / 'arch' / PACMAN[arch]
            directory.mkdir(parents=True, exist_ok=True)
            dbs[PACMAN[arch]].append(pacman_package(source, control, PACMAN[arch], table, directory))
            print(f'{name:<14} {full:<10} {arch}')

    for item in data.get('transitional', []):
        destination = pool / item['package'] / f'{item["package"]}_{item["version"]}_all.deb'
        destination.parent.mkdir(parents=True, exist_ok=True)
        transitional(item, destination)
        for arch in indexes:
            indexes[arch].append(stanza(destination, destination.relative_to(OUT / 'ubuntu')))
        print(f'{item["package"]:<14} {item["version"]:<10} all (takes the user to {item["depends"]})')

    for arch, stanzas in indexes.items():
        directory = dists / 'main' / f'binary-{arch}'
        directory.mkdir(parents=True)
        text = '\n\n'.join(stanzas) + '\n'
        (directory / 'Packages').write_text(text)
        (directory / 'Packages.gz').write_bytes(gzip.compress(text.encode(), 9, mtime=0))
    release(dists, list(indexes))
    for arch, entries in dbs.items():
        database(OUT / 'arch' / arch, entries)
    run('gpg', '--batch', '--yes', '--output', OUT / 'totaljs-developer.gpg', '--export', KEY)
    print(f'[totaldesktop] {len(data["apps"])} apps in {OUT}')


if __name__ == '__main__':
    main()
