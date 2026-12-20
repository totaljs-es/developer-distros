# The TotalDesktop apps for apt and pacman

The apps of [TotalDesktop](https://github.com/totaljs-es/totaljs-desktop) as packages of apt and pacman, for amd64/x86_64 and arm64/aarch64, in a
repository of their own: **https://totaljs-es.github.io/totaldesktop-repo**, served by GitHub Pages from the repository `totaljs-es/totaldesktop-repo`.
It is not the repository of the distros because of its size (about 640 MB, and a site of GitHub Pages holds 1 GB). It is signed with the same key,
and the package `totaljs-developer-release` (1.0.10 and later) adds it as a second source, so on the Total.js Developer Distros:

```bash
sudo apt install total-sql      # Ubuntu
sudo pacman -Sy total-sql       # Arch
```

None of them is installed with the editions: each person installs what they want.

| File | What it does |
|---|---|
| `apps.json` | Exactly what the repository serves: for each app, its release and the `.deb` of amd64 and arm64 with their SHA-256. `epoch` raises the version that apt sees (TotalMail has `1`: the old `total-mail` 1.0.0 had a higher number). `transitional` are empty packages that bring in the one that takes their place (`total-js-code` → `total-code`). |
| `update.py` | Brings `apps.json` to the latest releases (`<app>-v<version>` with Linux packages), reading their `SHA256SUMS.txt`. Needs `gh`. |
| `build.py` | Builds and signs the repository in `build/totaldesktop-repo`. The `.deb` are checked and served as they are; for pacman, the same files become packages of Arch, with the dependencies of `arch/depends.map`. |
| `publish.sh` | Prepares the site in `build/totaldesktop-pages`; with `--push` it replaces what is published (one commit with no history: the releases already keep every version). |

## A new version of an app

```bash
tools/desktop-apps/update.py               # or: update.py totalsql
git diff tools/desktop-apps/apps.json      # what changes
tools/desktop-apps/build.py                # signs with the key of Total.js on this computer
tools/desktop-apps/publish.sh --push
```

Then commit `apps.json`. A dependency that is not in `arch/depends.map` stops `build.py`: add its name in Arch there.
`TOTALJS_REPO_GNUPGHOME` and `TOTALJS_REPO_KEY` change the key, as in `tools/package-repo/build.sh` (a throwaway key, to try it).

The first time, the repository `totaljs-es/totaldesktop-repo` has to exist, with *Pages* serving the branch `main` from `/`.
