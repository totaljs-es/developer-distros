"""What update.py and build.py share: downloading a released .deb once, checked, and reading its control."""
import hashlib
import subprocess
from pathlib import Path
from urllib.request import urlretrieve


def sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def download(repository, tag, asset, expected, cache):
    """The file of the release in the cache, downloaded only if it is not there; its sum has to be the expected one."""
    path = Path(cache) / tag / asset
    if not path.exists() or sha256(path) != expected:
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(path.suffix + '.part')
        urlretrieve(f'https://github.com/{repository}/releases/download/{tag}/{asset}', partial)
        partial.replace(path)
    if sha256(path) != expected:
        raise SystemExit(f'{asset}: its SHA-256 is not the one of apps.json')
    return path


def members(deb):
    return subprocess.check_output(['bsdtar', '-tf', str(deb)]).decode().split()


def member(deb, prefix):
    names = [name for name in members(deb) if name.startswith(prefix)]
    if len(names) != 1:
        raise SystemExit(f'{deb}: no single {prefix}* inside')
    return names[0]


def control_text(deb):
    controls = subprocess.check_output(['bsdtar', '-xOf', str(deb), member(deb, 'control.tar')])
    inside = subprocess.check_output(['bsdtar', '-tf', '-'], input=controls).decode().split()
    name = next(n for n in inside if n.lstrip('./') == 'control')
    return subprocess.check_output(['bsdtar', '-xOf', '-', name], input=controls).decode().strip()


def fields(stanza):
    result, key = {}, None
    for line in stanza.splitlines():
        if line[:1] in (' ', '\t'):
            if key:
                result[key] += '\n' + line
        elif ': ' in line or line.endswith(':'):
            key, _, value = line.partition(':')
            result[key] = value.strip()
    return result


def control_of(deb):
    return fields(control_text(deb))
