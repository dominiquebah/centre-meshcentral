# Try an extension

[Français](EXTENSIONS.md) · [First steps](docs/START.md)

An extension adds a category to your settings window. It is an optional list of supported fields. It contains no executable code. You do not need extensions to try the demo.

1. Open **Catalog and extensions** and choose **Extensions**.
2. Click **Open my folder**. Copy the supplied example file into that folder. Personal extensions start disabled.
3. Click **Refresh**, select the new category and click **Enable / disable**.
4. Close and reopen the Control Center. Open the demo and check the new category.
5. Disable the extension and reopen the application to remove the category. Your server settings stay unchanged.

Personal extension titles and help use the text supplied by their author. If a field is already used, disable the conflicting extension first. Invalid packages show an error without blocking the application.

For authors, the JSON file must be UTF-8, at most 32 KiB. Use API 1, a unique lowercase id, a title up to 28 characters, help up to 400 characters and a nonempty fields list of supported options. Start with the [example](exemple-session.json). The supported field identifiers are listed in the [French reference](EXTENSIONS.md).
