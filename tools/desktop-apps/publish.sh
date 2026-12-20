#!/usr/bin/env bash
# publish.sh - puts the repository that build.py made into totaljs-es/totaldesktop-repo, whose GitHub Pages serves it.
#
#   tools/desktop-apps/build.py            # signs with the key of Total.js on this computer
#   tools/desktop-apps/publish.sh          # prepares build/totaldesktop-pages and shows what would be published
#   tools/desktop-apps/publish.sh --push   # and replaces what is published
#
# The site has only binary files that the releases of TotalDesktop already keep, so its history is worth nothing and only makes the
# repository grow: every publication is a single commit with no history, pushed with force over the branch main.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SITE="${TOTALDESKTOP_OUT:-${ROOT}/build/totaldesktop-repo}"
PAGES="${ROOT}/build/totaldesktop-pages"
REMOTE="${TOTALDESKTOP_REMOTE:-https://github.com/totaljs-es/totaldesktop-repo.git}"
URL="${TOTALDESKTOP_URL:-https://totaljs-es.github.io/totaldesktop-repo}"

[ -f "${SITE}/ubuntu/dists/stable/InRelease" ] || { echo "No signed repository in ${SITE}: run tools/desktop-apps/build.py first" >&2; exit 1; }
for arch in x86_64 aarch64; do
  [ -f "${SITE}/arch/${arch}/totaldesktop.db.sig" ] || { echo "No signed database of pacman in ${SITE}/arch/${arch}" >&2; exit 1; }
done

rm -rf "${PAGES}"
mkdir -p "${PAGES}"
cp -R "${SITE}/." "${PAGES}/"
touch "${PAGES}/.nojekyll"
python3 - "${SITE}" "${PAGES}/index.html" "${URL}" <<'PY'
import html, sys
site, out, url = sys.argv[1:4]
apps = []
for block in open(site + '/ubuntu/dists/stable/main/binary-amd64/Packages').read().strip().split('\n\n'):
    fields = dict(line.split(': ', 1) for line in block.split('\n') if ': ' in line and not line.startswith(' '))
    if fields.get('Section') != 'oldlibs':
        apps.append(fields)
rows = ''.join('<tr><td><code>%s</code></td><td>%s</td><td>%s</td></tr>\n' % (
    html.escape(a['Package']), html.escape(a['Version'].split(':')[-1]), html.escape(a['Description'])) for a in apps)
page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TotalDesktop apps for Linux: apt and pacman</title>
<style>
:root {{ color-scheme: dark light; }}
body {{ font: 16px/1.5 system-ui, sans-serif; max-width: 860px; margin: 40px auto; padding: 0 20px; }}
code, pre {{ font: 14px ui-monospace, monospace; }}
pre {{ padding: 12px 14px; border: 1px solid #8884; border-radius: 8px; overflow-x: auto; }}
table {{ border-collapse: collapse; width: 100%; }}
td {{ padding: 6px 10px 6px 0; border-bottom: 1px solid #8883; vertical-align: top; }}
</style>
</head>
<body>
<h1>TotalDesktop apps for Linux</h1>
<p>The apps of <a href="https://github.com/totaljs-es/totaljs-desktop">TotalDesktop</a> as packages of apt (Ubuntu, Debian) and pacman (Arch),
for amd64/x86_64 and arm64/aarch64. On the <a href="https://totaljs-es.github.io/developer-distros/">Total.js Developer Distros</a> this source is already there:</p>
<pre>sudo apt install total-sql      # Ubuntu
sudo pacman -Sy total-sql       # Arch</pre>
<h2>Apps</h2>
<table>
{rows}</table>
<p>The packages and the indexes are signed with the key of the Total.js Developer repository, <a href="totaljs-developer.gpg">totaljs-developer.gpg</a>.
Source for apt: <code>{html.escape(url)}/ubuntu stable main</code>. Server for pacman: <code>{html.escape(url)}/arch/$arch</code>.</p>
</body>
</html>
"""
open(out, 'w').write(page)
PY

cd "${PAGES}"
git init -q -b main
git add -A
git -c user.name="$(git -C "${ROOT}" config user.name)" -c user.email="$(git -C "${ROOT}" config user.email)" \
  commit -q -m "TotalDesktop apps for apt and pacman"
du -sh "${PAGES}" | awk '{print "[totaldesktop] " $1 " in " $2}'
if [ "${1:-}" = --push ]; then
  git push --force "${REMOTE}" main
  echo "[totaldesktop] published: ${URL}"
else
  echo "[totaldesktop] not pushed: run it again with --push"
fi
