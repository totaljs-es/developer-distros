# Installation tests of 1.0.1 on amd64 — 2026-12-20 and 2026-12-21

Hyper-V on Windows 11, generation 2 (UEFI), Secure Boot off, 4 virtual CPUs and an empty 40 GiB disk. Every installation went through the graphical installer, erased the disk and then started from it with the ISO removed.

| Image | Edition | Memory |
| --- | --- | --- |
| `totaljs-arch-amd64.iso`, commit `0843052` (published as 1.0.1) | Desktop, Server | 6 GiB |
| `totaljs-ubuntu-amd64.iso`, commit `1146aee` (candidate, not published) | Desktop, Server | 4 GiB |
| `totaljs-ubuntu-amd64.iso`, commit `1bc8b75` (published as 1.0.1) | Desktop, Server | 4 GiB |

Checked on all of them:

- No failed units, and the login: SSH with the password of the installer, and the graphical one on Desktop.
- Code, Flow, PostgreSQL, pgAdmin and the proxy are running, and Total.js Center, Code, Flow and pgAdmin answer over HTTPS with a certificate that the system trusts. pgAdmin needs about a minute after the first start; until then it answers 502.
- The repository of the TotalDesktop apps is there. TotalSQL was installed with pacman on both editions of Arch, and with apt on the Desktop candidate of Ubuntu.

Found and fixed:

- The Ubuntu installer left the base packages as they were on the day of the release: 29 updates pending on Desktop and 43 on Server, most of them security ones (`openssl`, `sudo`). The installer now applies them: the published image leaves none pending in either edition.

Not covered: arm64, starting with the BIOS, Secure Boot, and hardware.
