# Your first session

[Français](DEBUTER.md) · [Home](../README.en.md)

Install the Control Center on your computer. You can try it without an account or a server. To manage real settings later, you need an existing MeshCentral installation and permission to administer it.

## Open the application

Extract the ZIP file. Open the folder containing portable.py. You need Python 3.10 or later with Tk, the component that draws the windows.

- **Windows** — double-click Windows.cmd. If Python is missing, install Python 3 with Tcl/Tk and try again.
- **macOS or Linux** — open a terminal in the extracted folder, type `python3 portable.py` and press Enter. On Linux you may also have an icon in your dock.

Click **English** on the first screen. The application reopens and remembers your choice. To switch back, choose **Français**. Save or cancel edits first. Other open windows keep their current language until reopened.

## Practice without a server

1. Click **Demo** in **My servers**. If the screen already says Demo, you are ready.
2. Search for **quality**. Find the image quality setting.
3. Double-click the row or use its drop-down menu. Pick a different value. Click **Confirm** if a small editor opens.
4. Click **View changes**. Check the original and new values. The demo sends nothing to a server.
5. Close the preview and click **Cancel**. There should be no pending changes.

You can stop here. The next steps are only for people managing an existing server.

## What the words mean

| Term | Meaning |
| --- | --- |
| Server | The computer running MeshCentral. |
| Agent | Software running on a device you support. |
| Profile | Saved connection details on your computer. |
| SSH alias | A shortcut already configured on your computer for a secure connection to the server. |
| DNS name | The website name, such as mesh.example.org, without https://. |
| Port | A number that identifies a service. The public website and the internal service may use different numbers. |
| Domain | A separate workspace on your installation. Leave this blank for the main domain. |
| Default | The setting is not explicitly stored. MeshCentral chooses the applicable value. |

## Connect to a real installation

Ask the administrator for the SSH alias, public name, ports and health check protocol. Do not guess. A website password alone will not provide SSH access.

1. Open **Servers** and select **New**. Give the profile a recognizable name.
2. Complete **Connection** and click **Test**. Testing does not change settings.
3. Check **Service and paths**. If detection fails, see [Troubleshooting](REFERENCE.en.md).
4. Click **Save and open**. This saves the profile on your computer.

**Back up and apply restarts the server process and interrupts active sessions.** Arrange a maintenance window. Check the target, scope and every change before confirming. The application saves a full configuration backup on the server first.

Before applying, use **Cancel** to discard changes. Afterwards, open **History**, preview a backup and review the differences. Restoring supported fields restarts the service again. If the server is unreachable, ask its administrator to check it before retrying.

Open **Help and contact** for assistance. Include the error message and your operating system. Never send passwords or configuration files.
