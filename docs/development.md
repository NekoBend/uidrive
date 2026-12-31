# Working on uidrive

The commands to set up and check are in the [README](../README.md#development).

## The tests

The tests need no device and no adb. They use a fake adb server on a loopback port, and a guard makes a test fail that reaches another address or starts another program.

These files are copies; the first line of each names the repository, the file and the commit it comes from. Change such a file there first, then copy it.

- `tests/adbwire/`
- `tests/conftest.py`
- `tests/fake_device.py`
- `tests/pin_requests.py`
- `tests/test_pin_requests.py`

## The pinned commits

`pyproject.toml` names the full commit of each dependency, or the tag of a version; `uv.lock` holds the commit that the tag named. stateset names uiprobe, adbwire and adbguest too, and uiprobe names adbwire: each must be named the same way in all of them, or `uv lock` finds two addresses for one package.

## The history

The code was first written in the [uiprobe](https://github.com/NekoBend/uiprobe) repository. A commit that comes from there names the one it was taken from.
