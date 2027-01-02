# uidrive

[![ci](https://github.com/NekoBend/uidrive/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/NekoBend/uidrive/actions/workflows/ci.yml) [![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE) [![python](https://img.shields.io/badge/python-3.12%2B-blue)](#requirements)

Send taps, swipes, keys and text to an Android device or emulator over `adb`, from the command line or from Python.

**It presses real buttons: use an emulator, or a test device with test accounts.** Here `-s` names an emulator:

```console
$ uidrive -s emulator-5554 tap --id email
tapped e3 EditText id=email hint="メールアドレス" [tap] at 540,660
$ uidrive -s emulator-5554 key back
pressed key KEYCODE_BACK
```

- **By name:** say which element you mean, by its text, id or description. [uiprobe](https://github.com/NekoBend/uiprobe) finds it on the screen.
- **Never sent twice:** a tap, swipe or key is sent once and not repeated, not even after a lost connection.
- **Few dependencies:** four packages of the same family, which use only the standard library and each other.

**Status: alpha.** This is a development snapshot, version 0.1.0a1.dev0. The commands, the JSON formats and the Python API may change in any later version.

## Installation

**Is an older uiprobe or uidrive installed?** Read [these steps](docs/installation.md#installing-over-an-older-version) first:

- pip: use a new environment, or uninstall both and the packages that came with them.
- `uv tool`: uninstall both.

uidrive is installed from GitHub (`git` is needed). The command and the Python package, in a virtual environment:

```sh
pip install git+https://github.com/NekoBend/uidrive.git
```

Only the command, in an environment of its own:

```sh
uv tool install git+https://github.com/NekoBend/uidrive.git
```

## What it can do

| You want to | Use | More |
| --- | --- | --- |
| tap an element or a point | `uidrive tap` | [Tapping](docs/commands.md#tapping) |
| press it long | `uidrive tap --long` | [Tapping](docs/commands.md#tapping) |
| drag one finger, or scroll | `uidrive swipe` | [Swiping and scrolling](docs/commands.md#swiping-and-scrolling) |
| press one key | `uidrive key` | [Pressing keys](docs/commands.md#pressing-keys) |
| type printable ASCII text into the focused field | `uidrive type` | [Typing text](docs/commands.md#typing-text) |
| paste other text, such as Japanese | `uidrive type --via clipboard` | [Non-ASCII text](docs/commands.md#non-ascii-text-such-as-japanese) |
| do the same from Python | `uidrive.Device` | [python.md](docs/python.md) |

## Examples

Scroll:

```console
$ uidrive -s emulator-5554 swipe --direction up
swiped 540,1919 -> 540,480 in 300 ms
```

Type into the field that has the focus. Look at the screen first, to see which one it is:

```console
$ uidrive -s emulator-5554 type user@example.com
typed 16 characters
```

Find a field and tap it, from Python:

```python
from uidrive import Device

# Device() alone uses ANDROID_SERIAL, else the only ready device.
device = Device("emulator-5554")
screen = device.dump()
device.tap(screen.find_one(resource_id="email"))
```

To type, first check that this field has the focus, then call `device.type_text("user@example.com")`. The text goes to the field that has the focus when Android receives it, which can be another one by then.

`uidrive.Device` is `uiprobe.Device` with the input added.

## Good to know

- **Every command changes the device.** `tap`, `swipe` and `key` act on whatever screen is showing, in any app. They press what you name, also a button called "Delete" or "Buy" ([what is sent](docs/safety.md#what-is-sent)).
- **Not on your own phone:** do not run uidrive on a phone that holds your own accounts, payment methods or messages.
- **Plain `type` sends text to whatever field has the focus**, in any app.
- **Without `-s`** uidrive uses the device named in `ANDROID_SERIAL`, else the only ready one.
- **Ten keys are always refused**, such as power and call. More are refused by a list that a settings file can change ([the keys](docs/commands.md#pressing-keys)).
- **`--via clipboard` overwrites the device clipboard.** The text can stay on it, for example after a lost connection; the command says so.
- **`--via clipboard` places a small helper program on the device** and then tries to remove it. When the removal is not confirmed, the helper can remain, and the command says so ([the details](docs/commands.md#non-ascii-text-such-as-japanese)).
- **Automating an app that is not yours may break its terms of service.** Read them first, and prefer your own builds and test environments.
- **Tried mostly on emulators.** Real devices and other Android versions may behave differently.
- **It connects only to the adb server**, on `127.0.0.1:5037` unless you choose another address ([network](docs/safety.md#network)).

## Requirements

- Python 3.12 or newer. CI tests Linux and Windows with 3.12 to 3.15, not macOS. It also tries the free-threaded 3.14t and 3.15t, which may fail.
- `adb` from the Android SDK Platform-Tools, and a device or emulator that adb can see.
- Installed along with it: [uiprobe](https://github.com/NekoBend/uiprobe), [stateset](https://github.com/NekoBend/stateset), [adbwire](https://github.com/NekoBend/adbwire) and [adbguest](https://github.com/NekoBend/adbguest) ([what each does](docs/installation.md#the-dependencies)).

## Documentation

| Page | About |
| --- | --- |
| [commands.md](docs/commands.md) | every command, and what it sends |
| [python.md](docs/python.md) | `uidrive.Device` |
| [safety.md](docs/safety.md) | what is sent, which keys are refused, the known limits |
| [installation.md](docs/installation.md) | older versions, the dependencies |
| [development.md](docs/development.md) | the checks, the copied test files, the pinned commits |
| uiprobe: [options](https://github.com/NekoBend/uiprobe/blob/main/docs/commands.md#options), [environment variables](https://github.com/NekoBend/uiprobe/blob/main/docs/commands.md#environment-variables) | what every tool takes |
| uiprobe: [output](https://github.com/NekoBend/uiprobe/blob/main/docs/output.md) | JSON formats and exit codes |

## Questions and contributions

- Bugs and ideas: [GitHub issues](https://github.com/NekoBend/uidrive/issues)
- Security problems: privately, see [SECURITY.md](SECURITY.md)
- Pull requests are not accepted while uidrive is alpha.

## Development

With [uv](https://docs.astral.sh/uv/). No device and no adb are needed: the tests use a fake adb server.

```sh
uv sync --locked
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run ty check
```

More in [development.md](docs/development.md).

## License

MIT. See [LICENSE](LICENSE).
