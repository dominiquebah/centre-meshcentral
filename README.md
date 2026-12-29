# MeshCentral Control Center

[Français](README.fr.md) · [New here? Start with the step-by-step guide](docs/START.md) · [Technical reference](docs/REFERENCE.en.md)

<p align="center"><img src="icon.svg" width="86" alt="MeshCentral Control Center logo"></p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-blue.svg"></a>
  <a href="https://www.python.org/downloads/"><img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB.svg?logo=python&logoColor=white"></a>
  <a href="https://github.com/MeshCentral-org/MeshCentral/releases/tag/1.3.3"><img alt="MeshCentral 1.3.3" src="https://img.shields.io/badge/MeshCentral-1.3.3-brightgreen.svg"></a>
  <img alt="Platform: Linux, Windows, macOS" src="https://img.shields.io/badge/platform-Linux%20%7C%20Windows%20%7C%20macOS-lightgrey.svg">
  <img alt="UI: GTK 3 & Tkinter" src="https://img.shields.io/badge/UI-GTK%203%20%26%20Tkinter-orange.svg">
</p>

**A desktop GUI to review, edit and apply MeshCentral server configuration safely — compare settings, back up before every restart and restore from a backup, all over SSH. Available in English and French.**

Free and open-source (MIT) by [Dominique BAH](https://www.dominiquebah.fr/), a remote-support and networking professional based in Bourg-en-Bresse, France. Built for technicians, small IT teams and administrators who self-host MeshCentral.

[Try the demo](#quick-start) · [Compatibility](#compatibility) · [Source code guide](docs/ARCHITECTURE.md) · [Request support](https://www.dominiquebah.fr/contact.php)

![Demo on Linux — choosing connection rules for a domain](apercu.png)

## What it does

Imagine two MeshCentral installations: one for testing and one for clients. You want to tune the remote-desktop quality on the first without touching the second.

1. Open the test profile. Each window keeps its own target.
2. Search for **quality**. The Control Center finds the "qualité" label even without accents.
3. Check the server name, the detected service and the configuration path. The summary separates changes common to every domain from those of the selected domain.
4. Confirm only during a maintenance window. The Control Center backs up the configuration, restarts the service and re-reads the values. Preview an older copy from **History**.

### Professional services

I am **Dominique BAH**. I offer remote assistance to review your installation, prepare your SSH profiles or guide a first change with backup and post-restart verification. I can also train your team on the Control Center.

**The software is free. Services are optional and quoted separately.** Tell me your operating system, your MeshCentral version and your goal. Never send passwords, SSH keys or configuration files.

| Contact | Details |
| --- | --- |
| Phone | [+33 7 49 02 42 41](tel:+33749024241) · Monday to Saturday, 9 am – 7 pm Paris time |
| WhatsApp | [Message Dominique](https://wa.me/33749024241) |
| Email | [dominiquebah@orange.fr](mailto:dominiquebah@orange.fr) |
| Website & quotes | [www.dominiquebah.fr](https://www.dominiquebah.fr/) · [Contact form](https://www.dominiquebah.fr/contact.php) |
| Address | Dominique BAH, sole proprietor · 55 avenue Jean Jaurès, 01000 Bourg-en-Bresse, France |

[See the in-app help](docs/aide.png) · [Contribute](CONTRIBUTING.md)

## Quick start

Prerequisites: Python 3.10 or later with Tk. For a real connection, also install the OpenSSH client. After extracting, open a terminal in the folder that contains this file. On Linux or macOS run:

```sh
python3 diagnostic.py
python3 portable.py
```

On Windows, launch `Windows.cmd`. To check the environment, run `py -3 diagnostic.py`. Choose **Demo**, change a field and click **View changes**. No SSH connection is needed for this walkthrough.

Follow the [step-by-step guide](docs/START.md) for your first session.

<details>
<summary>View the connection manager and the catalog</summary>

![Create a server profile](docs/connexion.png)

![Browse settings and export a selection](docs/catalogue.png)

</details>

| Platform | Launch | Validation |
| --- | --- | --- |
| Linux with GTK 3 | `python3 app.py` | Tested on Linux |
| Linux with Tk | `python3 portable.py` | Interface tested on Linux |
| Windows | `Windows.cmd` or `py -3 portable.py` | To be tested on Windows |
| macOS | `python3 portable.py` or `sh macOS.command` | To be tested on macOS |

On Debian, the useful packages are `python3-tk`, `openssh-client`, and for GTK `python3-gi` and `gir1.2-gtk-3.0`. On GNOME, `python3 installer.py` creates the launcher and adds it to the dock. Keep the folder where it is. For the offline GTK demo, run `CENTRE_MESH_DEMO=1 python3 app.py`.

## Connect your first server

1. Prepare a working OpenSSH alias and verify the host key. Access must work without interactive prompts. Do not store any key or password in the project.
2. Open **Servers** in GTK or launch the portable interface. Name the profile, fill in the SSH alias and the public DNS name without a prefix. Enter the public HTTPS port and the local control protocol.
3. For systemd, enter the internal port on the host. For Docker, enter the port **inside the container**. Control uses the port published on the local IPv4 loopback, even if Docker reassigns it. Over HTTPS, the certificate must be valid for the public name.
4. Click **Test**. Detection looks for an active service or container whose name contains meshcentral. If ambiguous, choose the mode and target. Check the proposed paths. Leave the domain empty for the main domain.
5. Click **Save and open**. Open another profile to manage several servers in separate windows. Profiles live in `~/.config/centre-mesh/` on your computer. `server.example.json` illustrates the fields.

See the [setup and troubleshooting guide](docs/REFERENCE.en.md) for details.

### Required server

Linux host with Python 3, curl, systemd or Docker, a reachable local port and a standard JSON file containing the settings and domains objects. For Docker, mount the whole data folder with write access. The config.json path is on the host and the package.json path inside the container. Mounting config.json alone, or images that regenerate the file at startup, are not supported.

The SSH account must be able to read files, create private copies, preserve owner and group, replace the JSON and restart the target. The default backup folder is a subfolder of `/var/backups/centre-mesh` specific to the file path. Use a distinct, private folder per installation. The code sent over SSH runs with the account's permissions. Review it before granting privileged access.

## Catalog and extensions

**Catalog and extensions** lets you browse the official 1.3.3 schema offline and export filtered results to CSV. It lists 807 named properties and 59 structure entries, including array items, dynamic models and patterns. A property shared by several domains is described once. This view never shows server values.

The five built-in extensions add 27 fields for appearance, fleet, web performance, limits and sessions. The forms offer 557 reference fields: 98 with precise French labels (2 read-only) and 459 generated automatically from the official schema. Confidential values (passwords, keys, certificates) are masked on entry. **Reference** marks a documentation entry. **Available** marks an inactive module option. Additional sections are reached by scrolling the left column.

Read the [extensions guide](EXTENSIONS.en.md) to try the provided personal module. The table below assumes the five built-in extensions active and no personal extension. The last Docker trial covered six changes, including four extension fields. Not every possible combination has been tested.

## Compatibility

| MeshCentral | Fields offered | Verification |
| --- | ---: | --- |
| 1.3.3 | 557 | Real Docker server in the lab, six changes, restart, re-read and restore |
| 1.3.2 | 553 | Read on a systemd server, simulated write |
| 1.3.1 | 550 | Schema comparison |
| 1.3.0 | 541 | Schema comparison |
| 1.2.6 | 534 | Schema comparison |
| 1.2.5 | 526 | Schema comparison |
| 1.2.1 to 1.2.4 | 524 | Schema comparison |
| 1.1.60 and 1.2.0 | 522 | Schema comparison |
| Other versions | Read-only | Indicative interpretation against the 1.3.3 schema |

The reference version is [MeshCentral 1.3.3](https://github.com/MeshCentral-org/MeshCentral/releases/tag/1.3.3). It adds to the catalog the iOS screen-sharing timeout at the server and domain level, plus the terminal account policy. The software never upgrades MeshCentral. Schema compatibility does not guarantee the behavior of every agent.

## Updates

The **Updates** button is in the left column of GTK and in the Tk server manager. It opens the same tool on every platform.

1. Click **Check for updates**. The software checks stable MeshCentral releases, fetches the official schema and compares the server and domain fields against the bundled reference version.
2. Review additions, removals and changes. **Enable catalog** adds local support for a newer version for the already-known, unchanged fields only. New options need review and form updates. A schema comparison is no substitute for a test on a staging install.
3. Refresh each server window. An unknown version stays read-only until its catalog is enabled. No server restart or configuration change is needed to refresh the catalog.
4. **Restore previous** swaps the catalog selection with its backup. Copies are local in `~/.config/centre-mesh/updates/`. This action changes neither the installed software nor server backups.

### Privacy and offline operation

With a configured profile, version checks are enabled by default at startup with a 24-hour cache. Uncheck this option to restrict calls to manual checks only. HTTPS version requests go to api.github.com and the schema to raw.githubusercontent.com. No SSH profile, administered server name or MeshCentral configuration content is sent. If the network is down, local catalogs remain available.

### Application releases

This distribution is version **2.0.2**. Enter the public repository URL in **Updates** and save it. The **View GitHub version** button opens the latest stable release. Download and verify the distribution, keep the old one and install the new one in a separate folder. Profiles are kept in the user folder. The program never downloads or runs new code automatically.

To distribute the software, set `owner/repository` in the `repository` field of `release.json` before building the archive. Update the `version` field on every release and create a stable GitHub Release with the matching tag, for example `v2.0.0`. A repository without a stable release is not enough for version control. The application repository is optional for tracking MeshCentral.

## Architecture and tests

See the [source code guide](docs/ARCHITECTURE.md), the [extensions guide](EXTENSIONS.en.md) and the [verification report](docs/VERIFICATIONS.md).

- portable.py provides the profile manager and the Tk client. client.py centralizes transport and validation. discovery.py identifies the remote target.
- updates.py compares schemas and keeps the enabled versions. update_window.py provides the update interface.
- catalogue.py compares public schemas and rebuilds versions.json on demand. Review changes before adding a version. No schema is downloaded at startup.
- app.py builds the GTK forms, compares values and communicates over SSH in a separate thread.
- fields.py maps French labels to schema types. To add a field, check its scope and validation, then add a test case.
- remote.py runs in memory. It verifies the file fingerprint, keeps other keys and replaces the JSON atomically. If the restart fails, it tries to restore the previous copy. An SSH failure requires checking the state before retrying. HTTP control does not guarantee every agent reconnects.
- tests.py simulates the service in a temporary folder. capture.py produces the demo-mode image.

```sh
python3 -m unittest discover
xvfb-run -a /usr/bin/python3 tests.py
GDK_BACKEND=x11 xvfb-run -a /usr/bin/python3 test_interfaces.py
```

## 📖 The book — « MeshCentral in situations »

A free ebook by **Dominique BAH**: a guide to the **pré-paramétrages**
of the Control Center, organized by real-life situations — recover a stolen
laptop, assist a person with reduced mobility, protect a journalist's sources.
Written for non-technical readers.

- 📥 [Download the book (PDF, English)](https://github.com/dominiquebah/centre-meshcentral/raw/main/livre/Centre-MeshCentral-Book.pdf)
- 📥 [Télécharger le livre (PDF, français)](https://github.com/dominiquebah/centre-meshcentral/raw/main/livre/Centre-MeshCentral-Livre.pdf)

## License

The original code and documentation are under the [MIT license in French](LICENCE-FR.md). The [original English text](LICENSE) is authoritative. © 2026 Dominique BAH.

The [MeshCentral 1.3.3 schema](https://github.com/MeshCentral-org/MeshCentral/blob/1.3.3/meshcentral-config-schema.json) is provided under the [Apache 2.0 license](LICENSE-MeshCentral).

