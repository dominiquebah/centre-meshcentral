# Server setup and troubleshooting

[First steps](START.md) · [Home](../README.en.md)

## Before connecting

The client needs OpenSSH. The Linux server needs Python 3, curl, a working service and a standard JSON configuration. The SSH account needs permission to read and replace that file, preserve its ownership, create backups and restart the service. Have the administrator check these requirements before using a live installation.

Use a separate profile for each server and domain. Enter the public HTTPS port and the internal health check port separately. For Docker use the internal container port, mount the whole data folder with write access and specify the host path for config.json and the container path for package.json. Installations that regenerate the file on startup are not supported.

## Common problems

- The application does not open. Run `python3 diagnostic.py` or `py -3 diagnostic.py` on Windows. Check Tk and the graphical desktop.
- Connection fails. Check the SSH alias and trusted host key. SSH must work without interactive prompts.
- The server appears offline. Check HTTP versus HTTPS, the internal port and the published Docker port.
- A setting is missing. Check active extensions and the server version. The catalog describes the bundled schema, while forms follow the selected server.
- A write fails. Check the service and reload the current configuration before retrying. Do not overwrite another administrator’s edits.

## Versions and updates

The bundled profiles cover 98 fields for 1.3.3, 94 for 1.2.6 through 1.3.2 and 90 for 1.1.60 and 1.2.0 through 1.2.5. Unknown versions start in read-only mode. Integration testing covered a local Docker server running 1.3.3 and a read-only systemd connection to 1.3.2. Other versions were compared by schema.

Updates checks GitHub once a day at startup when a profile exists. Turn this off in Updates if you prefer manual checks. Review schema differences before activating a catalog. Restore previous changes only the local catalog. To follow application releases, enter the public owner/repository name. Installing a new program version is manual.

## For maintainers

The interfaces in app.py and portable.py use client.py for validation and transport. discovery.py locates the service. remote.py handles backup, replacement and recovery. The latest twenty backups are offered. Older files are not automatically deleted. Full backups can contain secrets and should stay on the server.

On Linux, run `python3 -m unittest discover`, then `xvfb-run -a python3 tests.py` and `xvfb-run -a python3 test_interfaces.py`. Set CENTRE_MESH_LANG to en or fr to test each language. Run `python3 distribution.py` to rebuild the ZIP. Report issues with sample data, the OS, versions, steps, expected behavior and actual results. Keep sensitive information out of public reports.
