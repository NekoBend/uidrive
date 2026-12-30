# Installing uidrive

The two commands to install it are in the [README](../README.md#installation).

## Installing over an older version

**Do not install uidrive over an older uiprobe or uidrive.** Older versions of uiprobe contain `stateset`, and still older ones uidrive too. Two packages would then claim the same files, and all of these versions have the same version number.

- With pip, use a new environment. To keep the old one, first run `pip uninstall uidrive uiprobe stateset adbwire adbguest` in it (and `uicrawl` if it is there).
- With `uv tool`, first run `uv tool uninstall uidrive` and `uv tool uninstall uiprobe`; an answer that one is not installed is fine.

When you uninstall the old uiprobe, its commands go away with it. Install again what you use: [uiprobe](https://github.com/NekoBend/uiprobe#installation), [stateset](https://github.com/NekoBend/stateset#installation) or [uicrawl](https://github.com/NekoBend/uicrawl).

## When files are missing

If uidrive was installed over an older version, files can be missing although `pip check` finds nothing wrong. A command then fails with `No module named` and the name of one of the packages. Uninstall all of them as above, and install again.

## The dependencies

| Package | What uidrive uses it for |
| --- | --- |
| [uiprobe](https://github.com/NekoBend/uiprobe) | reads the screen |
| [stateset](https://github.com/NekoBend/stateset) | sets the device clipboard |
| [adbwire](https://github.com/NekoBend/adbwire) | talks to the adb server |
| [adbguest](https://github.com/NekoBend/adbguest) | builds the clipboard helper |

They use only the standard library and each other. They are fetched from GitHub, with `git`, when uidrive is installed.

With pip, uidrive brings the commands `uiprobe` and `stateset` along; `uv tool install` gives only `uidrive`.
