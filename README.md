# uidrive

[![ci](https://github.com/NekoBend/uidrive/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/NekoBend/uidrive/actions/workflows/ci.yml) [![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE) [![python](https://img.shields.io/badge/python-3.12%2B-blue)](#requirements)

uidrive sends input to an Android device or emulator through `adb`: taps, swipes, scrolls, key presses and text. It finds the element that you name with [uiprobe](https://github.com/NekoBend/uiprobe), which reads the screen. It is a command and a Python package.

| Command | What it does | Details |
| --- | --- | --- |
| `tap` | Taps or long-presses an element or a point. | [Tapping](docs/commands.md#tapping) |
| `swipe` | Drags one finger, or scrolls in a direction. | [Swiping and scrolling](docs/commands.md#swiping-and-scrolling) |
| `key` | Presses one key. Ten keys, such as power and call, are always refused, and more by a list that a settings file can change. | [Pressing keys](docs/commands.md#pressing-keys) |
| `type` | Types ASCII text into the focused field; `--via clipboard` pastes other text (it overwrites the device clipboard). | [Typing text](docs/commands.md#typing-text) |

## Status

uidrive is alpha software: the command line, the JSON formats and the Python API may change in any later version. This is a development snapshot, version 0.1.0a1.dev0; no alpha is tagged yet.

It has been tried mostly on Android emulators. Real devices and other Android versions may behave differently.

## Safety

- **Every command changes the device.** `tap`, `swipe` and `key` act on whatever screen is showing, in any app, and press what you name, also a button called "Delete" or "Buy". `type` sends text to whatever field has focus. Each input is sent once and never resent.
- Use an emulator, or a test device with test accounts. Do not run uidrive on a phone that holds your own accounts, payment methods or messages.
- uidrive uses the device given with `-s`, else the one named in `ANDROID_SERIAL`, else the only ready device.
- `type --via clipboard` overwrites the device clipboard and places a small helper program on the device, which it then tries to remove. The helper can remain when its removal is not confirmed, and the text can stay on the clipboard, for example when the adb connection is lost in between; the command says so.
- Automating an app that you do not own may break its terms of service. Read them first, and prefer your own builds and test environments.

More in [docs/safety.md](docs/safety.md).

## Requirements

- Python 3.12 or newer.
- `adb` from the Android SDK Platform-Tools, and a device or emulator that adb can see.
- Four Python dependencies: [uiprobe](https://github.com/NekoBend/uiprobe) (reads the screen), [stateset](https://github.com/NekoBend/stateset) (sets the device clipboard), [adbwire](https://github.com/NekoBend/adbwire) (talks to the adb server) and [adbguest](https://github.com/NekoBend/adbguest) (builds the clipboard helper). They use only the standard library and each other. They are fetched from GitHub, with `git`, when uidrive is installed.

CI tests uidrive on Linux and Windows with Python 3.12, 3.13 and 3.14. macOS is not tested in CI yet.

## Installation

**If you have an older uiprobe or uidrive, uninstall both first.** Older versions of uiprobe contain `stateset`, and still older ones uidrive too. Two packages would then claim the same files, and all of these versions have the same version number.

- With pip, use a new environment, or run `pip uninstall uidrive uiprobe stateset adbwire adbguest` first (and `uicrawl` if it is there).
- With uv, run `uv tool uninstall uidrive` and `uv tool uninstall uiprobe`; an answer that one is not installed is fine.

The commands of the old uiprobe go away with it. Install again what you use: [uiprobe](https://github.com/NekoBend/uiprobe#installation), [stateset](https://github.com/NekoBend/stateset#installation) or [uicrawl](https://github.com/NekoBend/uicrawl). With pip, uidrive brings the commands `uiprobe` and `stateset` along; `uv tool install` gives only `uidrive`.

From the GitHub repository:

```sh
pip install git+https://github.com/NekoBend/uidrive.git
```

or, to install the command in an environment of its own:

```sh
uv tool install git+https://github.com/NekoBend/uidrive.git
```

If uidrive was installed over an older version, files can be missing although `pip check` finds nothing wrong: a command then fails with `No module named` and the name of one of the packages. Uninstall all of them as above, and install again.

## Quick start

```console
$ uidrive -s emulator-5554 tap --id email
tapped e3 EditText id=email hint="メールアドレス" [tap] at 540,660
$ uidrive -s emulator-5554 swipe --direction up
swiped 540,1919 -> 540,480 in 300 ms
$ uidrive -s emulator-5554 key back
pressed key KEYCODE_BACK
```

From Python:

```python
from uidrive import Device

# Device() alone uses ANDROID_SERIAL, else the only ready device.
device = Device("emulator-5554")
screen = device.dump()
device.tap(screen.find_one(resource_id="email"))
device.type_text("user@example.com")
```

`uidrive.Device` is `uiprobe.Device` with the input added.

## Network and privacy

uidrive connects only to the adb server, which is on `127.0.0.1:5037` unless you choose another address. It makes no other network connection and no DNS lookup of its own. How the server is found and started is described in [uiprobe's network page](https://github.com/NekoBend/uiprobe/blob/main/docs/network.md).

## Documentation

- [docs/commands.md](docs/commands.md): every command, and what it sends.
- [docs/python.md](docs/python.md): `uidrive.Device`.
- [docs/safety.md](docs/safety.md): what is sent, which keys are refused, and the known limits.
- In uiprobe: the [options](https://github.com/NekoBend/uiprobe/blob/main/docs/commands.md#options) and [environment variables](https://github.com/NekoBend/uiprobe/blob/main/docs/commands.md#environment-variables) that every tool takes, and the [JSON formats and exit codes](https://github.com/NekoBend/uiprobe/blob/main/docs/output.md).

## Development

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
```

The tests need no device and no adb: they use a fake adb server on a loopback port, and a guard makes a test fail that reaches another address or starts another program. `tests/adbwire/`, `tests/conftest.py`, `tests/fake_device.py`, `tests/pin_requests.py` and `tests/test_pin_requests.py` are copies; the first line of each names the repository, the file and the commit it comes from. Change such a file there first, then copy it.

`pyproject.toml` names the full commit of each dependency. stateset names uiprobe, adbwire and adbguest too, and uiprobe names adbwire: each commit must be the same in all of them, or `uv lock` finds two addresses for one package.

The code was first written in the [uiprobe](https://github.com/NekoBend/uiprobe) repository. A commit that comes from there names the one it was taken from.

## Contributing

Issues are welcome. Report a suspected vulnerability privately instead, as [SECURITY.md](SECURITY.md) describes. While uidrive is alpha, pull requests are not accepted yet.

## License

MIT. See [LICENSE](LICENSE).
