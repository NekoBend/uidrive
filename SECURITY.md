# Security policy

## Reporting a vulnerability

Report a suspected vulnerability privately through GitHub: on the repository's **Security** tab, choose **Report a vulnerability**. This is the only channel for reports; there is no email address. Please do not open a public issue for a vulnerability. When you are not sure whether something is a security problem, report it privately anyway.

uidrive is built on [uiprobe](https://github.com/NekoBend/uiprobe/blob/main/SECURITY.md) (reads the screen), [stateset](https://github.com/NekoBend/stateset/blob/main/SECURITY.md) (sets the clipboard with a helper on the device), [adbwire](https://github.com/NekoBend/adbwire/blob/main/SECURITY.md) (talks to the adb server) and [adbguest](https://github.com/NekoBend/adbguest/blob/main/SECURITY.md) (builds the clipboard helper). When you cannot tell which of them has the problem, report it here.

Please include the uidrive commit you ran (the version number does not identify a snapshot), your operating system and Python version, your Platform-Tools version (`adb version`) and the Android version or API level of the device.

The output of a command can hold text from the screen, which may include personal data. Leave such data out of a report, or replace it with made-up text.

## Supported versions

uidrive is alpha software, and no version is tagged yet. Only the latest commit on the `main` branch is supported.

## Fixed weaknesses

### Another app on the device could have changed the clipboard helper before it started

Fixed on 2026-12-31. The helper is used only to paste text through the device clipboard: `uidrive type --via clipboard`, in older versions `uiprobe type --via clipboard`, and `Device.paste_text()` in Python.

| Package | Affected | Fixed |
| --- | --- | --- |
| uidrive | commits before [`8b34d4e`](https://github.com/NekoBend/uidrive/commit/8b34d4e36dae269a9ce725304ab504538555a816) | from `8b34d4e`, which takes stateset from `369c753` |
| uiprobe | from [`8258ac0`](https://github.com/NekoBend/uiprobe/commit/8258ac03efbfcca130efe104505999ab271ea8ba) (2026-12-08) to before [`c30b642`](https://github.com/NekoBend/uiprobe/commit/c30b6428c6f9ca881b51fdb48e15cc156665113b), while it held one of the two commands | from `c30b642`, which does not contain it |

- **What to do:** install uidrive anew, by the steps for [an older version](docs/installation.md#installing-over-an-older-version). An upgrade alone can leave the old packages in place, because they share one version number. Until then, do not paste through the clipboard.
- **If you tried to paste a password or a token** with an affected version, on a device with an app that you do not trust: change or revoke it, even if the paste failed. A new installation cannot undo that the text may have been read.
- **What was wrong:** the helper's file was sent to a fixed place on the device, and a second request started it. The transfer asked for mode 600, but on emulators with API 24, 36 and 37 the file had mode 666: by these rights, another app that knows the name could change it.
- **What could happen:** an app that put its own code there in time could have run it as Android's shell user, who may do more than an app, and could have read the text to paste. This holds for a paste that ended with an error too: the helper can have been started, and have the text, before the error.
- **What is known:** this was found by looking at the rights of the file and, for API 36 and 37, at Android's access rules, which did not seem to prevent it. For API 24 only the rights of the file were looked at. It was not tried with an app.
- **What it does now:** one command writes the helper to a new file that only its owner can open, and starts it. When copies of an earlier run may be left or the file cannot be written, the helper does not start ([details](docs/commands.md#type---via-clipboard)).

The code that starts the helper is in stateset; [its changelog](https://github.com/NekoBend/stateset/blob/main/CHANGELOG.md#security) describes the weakness too.

## What counts as a vulnerability

Any way to make uidrive break a safety, network or privacy rule that its documentation states is a vulnerability. For example:

- uidrive connects to an address other than the adb server, starts a program other than adb, or writes a file on this computer.
- An input is sent more than once, or is addressed to a serial other than that of the chosen device.
- On a pinned `Device` (`pin=True`, and always with `type --via clipboard`), an input is sent although uidrive had seen that the device is gone or is another one: the list of the adb server that it read before the input did not show the pinned transport number with that serial, or a request had failed and the identity of the device was not read again since. What uidrive cannot see is a [documented limit](docs/safety.md#what-is-sent), not a vulnerability: a device that takes over the serial (without a pin), or both the serial and the number, or the number after that list was read.
- `key` sends a key from its refused list ([safety](docs/safety.md#device-wide-keys-are-refused)).
- `tap` with an element presses a point where, in the screen that it read, the topmost meaningful element is neither that element nor one inside it ([tapping](docs/commands.md#tapping)).
- A text given to `type` appears in an output or an error, except where [the documentation](docs/commands.md#typing-text) says so.
- `type --via clipboard` sends a program whose SHA-256 is not the pinned one; presses the paste key after the focused window, the activity, the field (class, id, bounds, hint, content description, text, password flag), its nearest labelled neighbours or the chain of parents above it was seen to differ from what it checked, or when anything visible in the field's window changed since the first check, or when the field is not unique on the screen; starts without a readable boot id or without a dump that says `password="false"`; without `--package`, sends the helper, the text or any input when the app in front cannot be told or is `com.android.systemui`, or runs any check with a package other than the one read as in front; prints the boot id; sends its clean-up through a failed pin check, or removes a file with its clean-up command although the boot id that this command read on the device is not the pinned one; leaves its jar on the device without saying so, an interrupt included; says `clip_cleared` for a clipboard the helper did not confirm clear, or omits the clipboard and jar state from an interrupt; sends the key later than its time limit; or puts the text, or anything the device, adb or the helper printed (other than the package name of the app in front, without `--package`, after it passed the package-name rule), in an error or an output, or keeps it as an error's cause or context ([non-ASCII text](docs/commands.md#non-ascii-text-such-as-japanese), [safety](docs/safety.md#what-is-sent)). Documented, so not vulnerabilities: a change of focus or field after the last screen capture (a neighbouring label that switches right after it included) can go undetected and the command may exit 0, and the 3-second cap bounds the time from the request for that capture to the write of the key, not when the device handles it; a replacement that reuses both the serial and the transport number after a proof can still receive the jar and the helper's launch, and a password field that takes the focus in that instant can receive the text, which verification then reports as exit 14; two fields equal in every attribute the dump shows are refused, not told apart; an app can move the focus after it received the key; the text is in the `uidrive` process's arguments on this computer (and so possibly in the shell history) unless `--text-stdin` is used; it is on the device clipboard from the helper's start until the clear, and the overwritten clipboard is not restored; the dump taken after the paste writes the screen's text, the pasted text included, to `/data/local/tmp/uiprobe-<random>/screen.xml` for a moment, as every dump does, and then tries to remove the folder and the file (a failed removal can leave them); and the focus can move in the instant between the last check and the key.

[docs/safety.md](docs/safety.md) also lists known limits. For example, `tap`, `swipe` and `key` send real input to whatever screen is showing, in any app, without checking the app in front. A limit as the docs describe it can go in an ordinary issue. If you find a security impact that the docs do not describe, report it privately.
