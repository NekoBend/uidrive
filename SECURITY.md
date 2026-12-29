# Security policy

## Reporting a vulnerability

Report a suspected vulnerability privately through GitHub: on the repository's **Security** tab, choose **Report a vulnerability**. This is the only channel for reports; there is no email address. Please do not open a public issue for a vulnerability. When you are not sure whether something is a security problem, report it privately anyway.

uidrive is built on [uiprobe](https://github.com/NekoBend/uiprobe/blob/main/SECURITY.md) (reads the screen, sets the clipboard), [adbwire](https://github.com/NekoBend/adbwire/blob/main/SECURITY.md) (talks to the adb server) and [adbguest](https://github.com/NekoBend/adbguest/blob/main/SECURITY.md) (builds the clipboard helper). When you cannot tell which of them has the problem, report it here.

Please include the uidrive commit you ran (the version number does not identify a snapshot), your operating system and Python version, your Platform-Tools version (`adb version`) and the Android version or API level of the device.

The output of a command can hold text from the screen, which may include personal data. Leave such data out of a report, or replace it with made-up text.

## Supported versions

uidrive is alpha software, and no version is tagged yet. Only the latest commit on the `main` branch is supported.

## What counts as a vulnerability

Any way to make uidrive break a safety, network or privacy rule that its documentation states is a vulnerability. For example:

- uidrive connects to an address other than the adb server, starts a program other than adb, or writes a file on this computer.
- An input is sent more than once, or is addressed to a serial other than that of the chosen device.
- On a pinned `Device` (`pin=True`, and always with `type --via clipboard`), an input is sent although the adb server no longer lists the pinned transport number with that serial, or although a request failed since the identity of the device was last read. A device that silently takes over both the serial and the transport number can go unnoticed, and without a pin a device that takes over the serial receives the input: these are [documented limits](docs/safety.md#what-is-sent), not vulnerabilities.
- `key` sends a key from its refused list ([safety](docs/safety.md#device-wide-keys-are-refused)).
- `tap` with an element presses a point where, in the screen that it read, the topmost meaningful element is neither that element nor one inside it ([tapping](docs/commands.md#tapping)).
- A text given to `type` appears in an output or an error, except where [the documentation](docs/commands.md#typing-text) says so.
- `type --via clipboard` sends a program whose SHA-256 is not the pinned one; presses the paste key after the focused window, the activity, the field (class, id, bounds, hint, content description, text, password flag), its nearest labelled neighbours or the chain of parents above it was seen to differ from what it checked, or when anything visible in the field's window changed since the first check, or when the field is not unique on the screen; starts without a readable boot id or without a dump that says `password="false"`; without `--package`, sends the helper, the text or any input when the app in front cannot be told or is `com.android.systemui`, or runs any check with a package other than the one read as in front; prints the boot id; sends its clean-up through a failed pin check, or removes a file on a device whose boot id is not the pinned one; leaves its jar on the device without saying so, an interrupt included; says `clip_cleared` for a clipboard the helper did not confirm clear, or omits the clipboard and jar state from an interrupt; sends the key later than its time limit; or puts the text, or anything the device, adb or the helper printed (other than the package name of the app in front, without `--package`, after it passed the package-name rule), in an error or an output, or keeps it as an error's cause or context ([non-ASCII text](docs/commands.md#non-ascii-text-such-as-japanese), [safety](docs/safety.md#what-is-sent)). Documented, so not vulnerabilities: a change of focus or field after the last screen capture (a neighbouring label that switches right after it included) can go undetected and the command may exit 0, and the 3-second cap bounds the time from the request for that capture to the write of the key, not when the device handles it; a replacement that reuses both the serial and the transport number after a proof can still receive the jar and the helper's launch, and a password field that takes the focus in that instant can receive the text, which verification then reports as exit 14; two fields equal in every attribute the dump shows are refused, not told apart; an app can move the focus after it received the key; the text is in the `uidrive` process's arguments on this computer (and so possibly in the shell history) unless `--text-stdin` is used; it is on the device clipboard from the helper's start until the clear, and the overwritten clipboard is not restored; the dump taken after the paste writes the screen's text, the pasted text included, to `/data/local/tmp/uiprobe-<random>.xml` for a moment, as every dump does, and then tries to remove it (a failed removal leaves the file); and the focus can move in the instant between the last check and the key.

[docs/safety.md](docs/safety.md) also lists known limits. For example, `tap`, `swipe` and `key` send real input to whatever screen is showing, in any app, without checking the app in front. A limit as the docs describe it can go in an ordinary issue. If you find a security impact that the docs do not describe, report it privately.
