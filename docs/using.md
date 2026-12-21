# How to use Total.js Developer

## The addresses

Everything is reached by name. The names are answered by the computer itself, so they work from the moment it starts, with no setup.

| Address | What it is |
| --- | --- |
| `https://totaljs.developer` | **Total.js Center**: the state of the services, your projects and how to connect to the database |
| `https://code.totaljs.developer` | **Code**: the editor and the manager of your projects, in the browser |
| `https://flow.totaljs.developer` | **Flow**: programming with diagrams |
| `https://pgadmin.totaljs.developer` | **pgAdmin**: the database, in the browser |
| `https://<project>.totaljs.developer` | each project that you create in Code |

The first time the system starts, Code, Flow, PostgreSQL and pgAdmin download their images, which needs internet: if it is not there yet, each service tries again every 20 seconds until it works, so nothing has to be started by hand. Total.js Center shows the state of each service, and while the proxy has not started the Center button opens it at `http://127.0.0.1:8010`.

## Your projects

Your projects are in **`/www/www`**, one folder each. Create them in Code: each one gets its own address, `https://<project>.totaljs.developer`, and the
proxy serves it. What Code creates there belongs to the group `totaljs-developer` and the people of the group can change it, from Code or from the
terminal and your editor. The folders `/www/proxy`, `/www/code`, `/www/flow` and `/www/services` hold the configuration of the services themselves.

`/www` belongs to the group `totaljs-developer`. The first user that you create in the installer is in it, and in the group `docker`. To add another person:

```bash
sudo usermod -aG totaljs-developer,docker other-user
```

> The group `docker` can control Docker, which in practice is the same as being the administrator of the computer. Add only people that you trust.

### HTTPS

Every address opens with `https://` and no warning: Center, Code, Flow, pgAdmin and the ones of your projects. The buttons, the menu and the links of Total.js Center already use it.
The authority that signs the certificate is made on your machine, and the system, Node.js, Firefox and Chrome trust it, so `curl`, `git` and your own code can call `https://something.totaljs.developer` without changes.
Plain `http://` keeps working too, and is what the address uses until the certificate is there (the first minutes of a new system).

```bash
totaljs-https status      # the certificate and when it ends
totaljs-https renew       # a new one (it lasts 800 days, and an update of the package renews it when less than 60 days remain)
```

A system that was installed before HTTPS has to update `/www/proxy/docker-compose.yml` (the file is yours, so an update does not touch it): add the port `"443:443"`, the volume `./data/certs:/etc/nginx/certs:ro` and the variable `HTTPS_METHOD=noredirect`, and run `sudo systemctl restart totaljs-proxy`.
Chrome does not read the certificates of the system but its own store (`~/.pki/nssdb`): `totaljs-trust-ca` fills it at the start of every session. For any other browser, import `/usr/local/share/ca-certificates/totaljs-developer.crt` as an authority.

## The database

PostgreSQL runs in a container that is **not published** outside the computer: only the containers of your projects reach it, through the Docker network
`proxy`, at the host `postgres` and the port `5432`, with the user `totaljs` and no password.

```text
postgres://totaljs@postgres:5432/postgres
```

pgAdmin already knows it and connects without asking for a password. pgAdmin itself asks to sign in, because other computers of the network can
open it: its user is `admin@totaljs.developer`, and its password is made when the system is installed, different on each computer. It is in
`/www/services/postgres/.env`, which only the people of the group `totaljs-developer` can read:

```bash
cat /www/services/postgres/.env
```

To change the version of PostgreSQL or to publish its port, edit `/www/services/postgres/docker-compose.yml` and run
`sudo systemctl restart totaljs-postgres`.

## The services

Each service is a unit of systemd that starts at boot:

```bash
systemctl status totaljs-proxy totaljs-code totaljs-flow totaljs-postgres totaljs-center totaljs-dns
sudo systemctl restart totaljs-code
```

The Compose files are in `/www`. What you edit there stays: an update of the packages never overwrites the files that you changed.

### More services

Redis, Mailpit and MongoDB are there when you need them, off until you turn them on:

```bash
totaljs-service list
totaljs-service enable redis      # also: mailpit, mongodb
totaljs-service disable redis     # the data stays in its Docker volume
```

The projects reach them by name through the network `proxy`: `redis:6379`, `mongodb://mongodb:27017`, and for email SMTP `mailpit:1025` (no user, no password).
The emails that your projects send arrive in the inbox of Mailpit, at `https://mailpit.totaljs.developer`, and never leave the machine.
Each one has its Compose file in `/www/services/NAME`, to edit.

## Node.js and Total.js

Node.js (LTS) is installed for the whole system, with `total4` and `total5` as global packages and `npm`:

```bash
node --version
npm ls -g --depth=0
total5 --help          # the commands of Total.js 5 (also flow5), and total4 for Total.js 4
```

### Another version of Node.js

The one of the system is the default. **fnm** installs and changes versions for your user:

```bash
fnm install 22         # download Node.js 22
fnm use 22             # use it in this terminal
fnm default 22         # make it the one of every new terminal
fnm ls                 # the ones that you have
```

A folder with a `.node-version`, an `.nvmrc` or an `engines.node` in its `package.json` changes the version by itself when you enter it (`fnm install` in that folder gets it).
`pnpm` and `yarn` work too (they are downloaded the first time that you use them).

### The tools of the terminal

`psql` and `sqlite3`, the GitHub CLI (`gh`), `rg` (ripgrep), `fd`, `fzf`, `bat`, `http` (HTTPie), `jq`, `nvim`, `tmux`, `htop` and `git-lfs`. The limit of the files that a watcher can follow is raised
(524288), so a development server with reload does not stop with `ENOSPC`. To use `psql` against the database of the system, see *The database*.

## The desktop edition

| Keys | What it does |
| --- | --- |
| `Super + Enter` | Terminal |
| `Super + D` | Launcher of applications (type to search) |
| `Super + E` | Files |
| `Super + B` | Total.js Center in the browser |
| `Super + C` | Code in the browser |
| `Super + W` | Another wallpaper (`Alt + W` does the same: with the engine QEMU of UTM, `Cmd + W` closes the machine) |
| `Super + Space` | The menu of the desktop (also with the right button on the wallpaper) |
| `Alt + Tab` | Change of window |
| `Super + F` | Maximize or restore the window |
| `Super + Q` or `Alt + F4` | Close the window |
| `Super + 1` ... `4` | Go to the desktop 1 ... 4 (with `Shift`, send the window there) |
| `Print` | Screenshot, saved in `~/Pictures` (with `Alt`, of an area) |

The panel on the top has, from the left: the menu of the desktop (the mark of Total.js), the launcher of applications (the rocket), the terminal, the files and the browser (which opens Total.js Center), then the four desktops (the one that you are in is green; click on one to go to it, or use `Super + 1` to `4`), the list of windows, the trash (click to open it, right click to empty it), the tray (network and volume) and the clock.

The **widget** on the wallpaper is Conky. It starts with the session with the profile of the system (processor, memory, disk and network). To change it, use *Preferences → Desktop widget* in the menu of the desktop, or the command:

```bash
totaljs-conky system      # processor, memory and disk as rings, the network and the processes
totaljs-conky services    # Docker, the proxy, Code, Flow, PostgreSQL, Total.js Center and SSH
totaljs-conky compact     # a small card with the essentials, at the top right
totaljs-conky clock       # a large clock on the wallpaper, with no card
totaljs-conky hidden      # no widget
```

The one that you choose is kept for the next sessions. The profiles are in `~/.config/conky`: edit them or add your own, with the name `<profile>.conf`.

Wallpapers: there are twelve and a different one is chosen on each start. `totaljs-wallpaper pin` keeps the current one, `totaljs-wallpaper shuffle` goes back to a random one.

**Your own wallpaper:** *Preferences → Wallpaper → Choose wallpaper...* opens a grid with the twelve of the pack and your own, and what you pick is applied and kept for the next sessions. *Add an image...* copies a picture of yours to `~/Pictures/Wallpapers` (you can also drop images there), and `totaljs-wallpaper set FILE` does the same from the terminal. The look of windows and applications is changed with *Preferences → Appearance* (in the menu of the desktop).

The configuration of each person is in `~/.config` (`openbox`, `tint2`, `rofi`...). It is copied from `/etc/skel` when the person is created, and is yours to change.

### The TotalDesktop apps

The apps of [TotalDesktop](https://github.com/totaljs-es/totaljs-desktop) are not installed, but the system already has their source: install the ones that you want.

```bash
sudo apt install total-sql total-ssh      # Ubuntu
sudo pacman -Sy total-sql total-ssh       # Arch
```

| Package | App |
| --- | --- |
| `total-sql` | SQL databases (PostgreSQL, MySQL, MariaDB, SQL Server, SQLite) |
| `total-ssh` | SSH terminal |
| `total-files` | Files, local and over SFTP |
| `total-code` | Your Code servers in windows of their own |
| `less-code` | Total.js flows on your computer |
| `total-api` | Requests of your APIs |
| `total-edit` | Text editor |
| `total-mail` | Mail |
| `total-images` | Make pictures smaller |
| `total-color` | Colours and palettes |
| `total-shot` | Screenshots |
| `total-fetch` | A summary of your computer in the terminal |
| `total-chat`, `total-social`, `total-invoice`, `total-launch`, `total-quit`, `total-traffic` | The rest of the catalog |

They are updated with the system (`sudo apt upgrade`, `sudo pacman -Syu`). The list with the versions is at https://totaljs-es.github.io/totaldesktop-repo.

## The terminal

Every terminal shows a summary of the system with the mark of Total.js. To turn it off for your user: `mkdir -p ~/.config/totalfetch && touch ~/.config/totalfetch/off`. The command `totalfetch` shows it at any time.

## Use it from another computer

The names `*.totaljs.developer` are answered by the computer itself, so another computer does not know them. On the other computer, add the address of this one to its file of hosts, for each name that you use:

```text
192.168.1.50  totaljs.developer code.totaljs.developer flow.totaljs.developer pgadmin.totaljs.developer my-project.totaljs.developer
```

The file is `/etc/hosts` on Linux and macOS, and `C:\Windows\System32\drivers\etc\hosts` on Windows. The proxy listens on the ports 80 and 443 of the computer.

The firewall `ufw` is installed and **not enabled**. To enable it keeping SSH and the web open:

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow from 172.16.0.0/12 to any port 8010 proto tcp
sudo ufw enable
```

The rule of the port 8010 lets the proxy, which runs in Docker, reach Total.js Center. Without it `totaljs.developer` does not answer.

## Update

Total.js Developer is a set of packages. It is updated with the rest of the system:

```bash
sudo apt update && sudo apt upgrade     # Ubuntu
sudo pacman -Syu                        # Arch
```
