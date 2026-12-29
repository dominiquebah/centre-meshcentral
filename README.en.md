# MeshCentral Control Center

[Français](README.md) · [Start here if you are new](docs/START.md) · [Technical guide](docs/REFERENCE.en.md)

**Review changes before restarting MeshCentral.** Manage several servers from a desktop application, compare settings and restore supported values from a backup. Independent software by [Dominique BAH](https://www.dominiquebah.fr/), available in English and French.

![English demo](docs/english.png)

## Try it

On Linux with GTK, click **‹** beside MeshCentral to collapse the sidebar. **☰ Menu** opens it again. In a narrow window, choose a section or press **Esc** to return to the form. Resizing keeps your edits. In the portable version, use the scrollbars to reach buttons on small screens.

Extract the ZIP. Install Python 3.10 or later with Tk. Run Windows.cmd on Windows or `python3 portable.py` on macOS and Linux. Click **English**, then **Demo**. No SSH account is needed to explore the interface. Use **Français** to switch back.

The Linux GTK interface is also available with `python3 app.py`. Both interfaces were tested on Linux. Native Windows and macOS testing is still pending.

## What is included

- Separate profiles for Linux servers running MeshCentral under systemd or Docker.
- 558 form fields for MeshCentral 1.3.3, combining 98 fields with precise French labels and 460 generated automatically from the official schema. Sensitive values (passwords, keys, certificates) are masked on entry. Two fields (service name and installation folder) are read-only. The offline catalog also documents settings outside the forms.
- Review of changes, backups before writes, restart checks and a history of recent copies.
- [Optional extensions](EXTENSIONS.en.md) and a local compatibility catalog. Updating that catalog does not upgrade the server.

## Professional services

I offer remote setup, configuration reviews and training for teams. The software is free under the [MIT license](LICENSE). Professional services are optional and quoted separately.

**Dominique BAH** · Sole proprietor · 55 avenue Jean Jaurès, 01000 Bourg-en-Bresse, France  
Phone and [WhatsApp](https://wa.me/33749024241) · +33 7 49 02 42 41 · Monday to Saturday, 9 am to 7 pm Paris time  
[dominiquebah@orange.fr](mailto:dominiquebah@orange.fr) · [Request a quote](https://www.dominiquebah.fr/contact.php)

The bundled MeshCentral configuration schema is covered by the [Apache 2.0 license](LICENSE-MeshCentral).
