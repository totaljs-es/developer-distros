# Installation tests of 1.0.1 — 2026-12-20 and 2026-12-21

## amd64

Hyper-V on Windows 11, generation 2 (UEFI), Secure Boot off, 4 virtual CPUs and an empty 40 GiB disk. Every installation went through the graphical installer, erased the disk and then started from it with the ISO removed.

| Image | Edition | Memory |
| --- | --- | --- |
| `totaljs-arch-amd64.iso`, commit `0843052` (published as 1.0.1) | Desktop, Server | 6 GiB |
| `totaljs-ubuntu-amd64.iso`, commit `1146aee` (candidate, not published) | Desktop, Server | 4 GiB |
| `totaljs-ubuntu-amd64.iso`, commit `1bc8b75` (published as 1.0.1) | Desktop, Server | 4 GiB |

Checked on all of them:

- No failed units, and the login: SSH with the password of the installer, and the graphical one on Desktop.
- Code, Flow, PostgreSQL, pgAdmin and the proxy are running, and Total.js Center, Code, Flow and pgAdmin answer over HTTPS with a certificate that the system trusts. pgAdmin needs about a minute after the first start; until then it answers 502.
- The repository of the TotalDesktop apps is there. TotalSQL was installed with pacman on Arch Server, and with apt on the Desktop candidate of Ubuntu.

Found and fixed:

- The Ubuntu installer left the base packages as they were on the day of the release: 29 updates pending on Desktop and 43 on Server, most of them security ones (`openssl`, `sudo`). The installer now applies them: the published image leaves none pending in either edition.

## arm64

QEMU 11.2 with HVF on a Mac with an Apple M3 (`virt` machine, UEFI, virtio disk, network and screen), 3 virtual CPUs, 4 GiB of memory and an empty 40 GiB disk. Two installations ran at the same time, with the published images: `totaljs-ubuntu-arm64.iso` and `totaljs-arch-arm64.iso`, Desktop and Server of each.

The four systems start from the disk without the ISO and passed the checks above, with no pending updates. TotalSQL was installed on all of them, with apt or pacman.

Found; the fixes are not in the 1.0.1 images:

- The first installation of Arch Server stopped in `pacstrap`, while Desktop was installing at the same time. The same image installed correctly on the second try. The log of the failure was not kept, so its cause is not known; that installer runs `pacstrap` only once, and any failed download stops it. It now tries the pacman downloads up to four times and writes each failure in its log. Checked on arm64 with that module in the live system and a mirror that refused the first four packages: two tries failed, the third one finished the installation, and the system started from the disk.
- The login window of Arch Desktop is light instead of dark: the theme that it asks for, Adwaita-dark, is in `gnome-themes-extra`, which was not installed. `totaljs-openbox` 1.0.2-2 depends on it, and an installed system receives it with its next update.

## Not covered

Installing with the BIOS on amd64, Secure Boot, UTM with Apple Virtualization, and hardware.
