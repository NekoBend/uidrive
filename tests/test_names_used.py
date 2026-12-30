"""The names of its dependencies that uidrive uses are the ones listed here.

uidrive is built on adbwire, adbguest, stateset and uiprobe, on private names
too, so a new commit of one of them can take away a name it needs. The tables
below write those names out. They are compared with what src/uidrive holds, read
with ast, and every listed name must exist.

Two kinds of use are read: the from-imports, and the attributes on ``self`` that
no class of uidrive defines. A name reached in another way (on a parameter or on
a module) is not read.
"""

from __future__ import annotations

import ast
import importlib
import importlib.util
import inspect
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from adbwire.pin import _PinMixin
from stateset.clipboard import _ClipboardSetMixin
from tests.fake_device import El, FakeAndroid, Screen
from uidrive import Device
from uiprobe.device import Device as _ReadDevice

if TYPE_CHECKING:
    from tests.adbwire.fake_adb_server import FakeAdbServer

SOURCES = sorted(
    (Path(__file__).resolve().parent.parent / "src" / "uidrive").rglob("*.py")
)
DEPENDENCIES = ("adbwire", "adbguest", "stateset", "uiprobe")

# Module: the names that uidrive imports from it at run time.
IMPORTED = {
    "adbguest.clipjar": "DEVICE_JAR pinned_jar require_pinned",
    "adbwire._json": "dumps",
    "adbwire.adb": "AdbError ExecStream STREAM_RESET quote_args",
    "adbwire.errors": "InputFailedError",
    "adbwire.failure": "_EXIT_SUFFIX _input_failure _lines",
    "adbwire.packagename": "check_package",
    "adbwire.pin": "SEND_STOPPED _monotonic",
    "adbwire.select": "PIN_NOT_PROVEN _Dispatch _dispatch",
    "stateset.clipboard": (
        "CLEANUP_CLEAR_TIMEOUT CLIP_MAY_REMAIN HELPER_CLEAR_TIMEOUT HELPER_COMMAND "
        "HELPER_START_TIMEOUT JAR_MAY_REMAIN KNOWN_HELPER_ERRORS MAX_HELPER_NOISE "
        "OAT_DIRECTORY _CLEAR_BYTE _ClipState _ClipboardSetMixin _HELPER_ERROR "
        "_details _helper_ended"
    ),
    "uiprobe._clishared": (
        "INTERRUPTED _Parser _Program _UsageError _add_common_options "
        "_command_index _device_option_after_type _emit _fail _main _new_parser "
        "_printable _run _single_serial _warn"
    ),
    "uiprobe.device": "Device",
    "uiprobe.device.parse": "_parse_display_size",
    "uiprobe.device.readstate": "_ReadState",
    "uiprobe.errors": (
        "AdbError AdbServerUnavailableError DeviceNotFoundError DeviceOfflineError "
        "DeviceUnauthorizedError DumpError ElementNotFoundError "
        "ElementNotVisibleError LaunchFailedError MultipleDevicesError "
        "MultipleElementsError ScreenshotFailedError UiprobeError"
    ),
    "uiprobe.model": "Bounds Element Screen _describe parse_uiautomator_dump",
}
# The names imported for type checking only, and nowhere at run time.
TYPE_CHECKING_ONLY = {
    "stateset.apps": "DEFAULT_LAUNCH_TIMEOUT",
    "uiprobe.device.focus": "FocusedWindow",
}

# The private names that only the tests use; the copied test parts are left out.
TESTS_ONLY = {
    "adbwire.adb": "_send_request",
    "adbwire.pin": "_PinMixin _class_floor",
    "stateset.apps": "_AppsMixin",
    "stateset.cli": "_HANDLERS",
    "stateset.clipboard": "_monotonic",
    "stateset.vibrate": "_VibrateMixin",
    "uiprobe._clishared": "_error_object",
}

# Class of a dependency: the members that uidrive reaches through ``self``.
MEMBERS = {
    _ClipboardSetMixin: (
        "_clear_clip _dispatch _helper_jar _left_behind _prove_boot _release "
        "_remove_helper _set_clip _start_helper _time"
    ),
    _PinMixin: "_doubt _shell _shell_text pin_transport pinned_identity",
    _ReadDevice: "_component_and_focus _dump_xml focused_window foreground",
}
# The attributes of a device object, set when it is made, that uidrive reaches.
INSTANCE_ATTRIBUTES = frozenset(
    {"_broken", "_clock", "_epoch", "_latest_display_measured", "_latest_screen"}
)


def _table(table: dict[str, str]) -> dict[str, set[str]]:
    return {module: set(names.split()) for module, names in table.items()}


def _type_checking_nodes(tree: ast.AST) -> set[int]:
    """The ids of the nodes inside an ``if TYPE_CHECKING:``."""
    return {
        id(node)
        for branch in ast.walk(tree)
        if isinstance(branch, ast.If) and ast.unparse(branch.test) == "TYPE_CHECKING"
        for statement in branch.body
        for node in ast.walk(statement)
    }


def _trees() -> list[ast.Module]:
    assert len(SOURCES) > 10
    return [ast.parse(path.read_text(encoding="utf-8")) for path in SOURCES]


def test_the_imported_names_are_the_listed_ones() -> None:
    at_run_time: dict[str, set[str]] = {}
    for_types: dict[str, set[str]] = {}
    for tree in _trees():
        guarded = _type_checking_nodes(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                # A whole module would hide which of its names are used.
                for alias in node.names:
                    assert alias.name.split(".")[0] not in DEPENDENCIES, alias.name
            elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                if node.module.split(".")[0] not in DEPENDENCIES:
                    continue
                found = for_types if id(node) in guarded else at_run_time
                found.setdefault(node.module, set()).update(a.name for a in node.names)
    only_types = {
        module: names - at_run_time.get(module, set())
        for module, names in for_types.items()
    }
    assert at_run_time == _table(IMPORTED)
    assert {m: n for m, n in only_types.items() if n} == _table(TYPE_CHECKING_ONLY)


def _private_names(source: str) -> set[tuple[str, str]]:
    """The private names of the dependencies in `source`, with their module: by a
    from-import, as an attribute of an imported module, or as the string that is
    given with such a module to ``setattr`` and the like. A parameter or a local
    name that is the same as an imported module's is taken for that module."""
    tree = ast.parse(source)
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef | ast.ClassDef)]
    top = ast.Module([n for n in tree.body if n not in functions], [])
    shared, found = _imports(top)
    found |= _through_modules(top, shared)
    for function in functions:
        # The same name can stand for another module in another function.
        own, names = _imports(function)
        found |= names | _through_modules(function, {**shared, **own})
    return found


def _imports(scope: ast.AST) -> tuple[dict[str, str], set[tuple[str, str]]]:
    """The modules that the imports in `scope` name, by the name or the dotted
    path that reaches them (empty for one that is none of a dependency), and the
    private names that from-imports take."""
    modules: dict[str, str] = {}
    found: set[tuple[str, str]] = set()
    for node in ast.walk(scope):
        if isinstance(node, ast.Import):
            for alias in node.names:
                ours = alias.name.split(".")[0] in DEPENDENCIES
                if alias.asname:
                    modules[alias.asname] = alias.name if ours else ""
                    continue
                # ``import a.b.c`` reaches a, a.b and a.b.c.
                parts = alias.name.split(".")
                for end in range(1, len(parts) + 1):
                    path = ".".join(parts[:end])
                    modules[path] = path if ours else ""
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            ours = node.module.split(".")[0] in DEPENDENCIES
            for alias in node.names:
                full = f"{node.module}.{alias.name}"
                module = ours and _is_module(full)
                modules[alias.asname or alias.name] = full if module else ""
                if ours and not module and _private(alias.name):
                    found.add((node.module, alias.name))
    return modules, found


def _module_at(path: str, modules: dict[str, str]) -> str:
    """The module that the dotted `path` reaches: an imported one, or a module
    below it (``cli.parser`` after an import of ``cli``). Else nothing."""
    head, rest = path, ""
    while head:
        if head in modules:
            full = modules[head] + rest
            return full if modules[head] and (not rest or _is_module(full)) else ""
        head, _, last = head.rpartition(".")
        rest = f".{last}{rest}"
    return ""


def _dotted(node: ast.AST) -> str:
    """The path that `node` writes, such as ``stateset.cli``, or nothing."""
    if isinstance(node, ast.Attribute):
        owner = _dotted(node.value)
        return f"{owner}.{node.attr}" if owner else ""
    return node.id if isinstance(node, ast.Name) else ""


# The calls that take a module, or its dotted path, and a name in it as a string.
BY_NAME = frozenset({"setattr", "delattr", "getattr", "hasattr"})


def _named_in_call(node: ast.Call, modules: dict[str, str]) -> tuple[str, str]:
    """The module and the name that a call such as ``setattr(pin, "_x", 1)`` or
    ``monkeypatch.setattr("adbwire.pin._x", 1)`` means, or two empty strings."""
    if _dotted(node.func).split(".")[-1] not in BY_NAME or not node.args:
        return "", ""
    first = node.args[0]
    if isinstance(first, ast.Constant) and isinstance(first.value, str):
        module, _, name = first.value.rpartition(".")
        return (module, name) if module.split(".")[0] in DEPENDENCIES else ("", "")
    second = node.args[1] if len(node.args) > 1 else None
    if isinstance(second, ast.Constant):
        return _module_at(_dotted(first), modules), str(second.value)
    return "", ""


def _through_modules(scope: ast.AST, modules: dict[str, str]) -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for node in ast.walk(scope):
        if isinstance(node, ast.Attribute):
            module, name = _module_at(_dotted(node.value), modules), node.attr
        elif isinstance(node, ast.Call):
            module, name = _named_in_call(node, modules)
        else:
            continue
        # A private module, such as uiprobe._clishared, is no name in a module.
        if module and _private(name) and not _is_module(f"{module}.{name}"):
            found.add((module, name))
    return found


def _private(name: str) -> bool:
    return name.startswith("_") and not name.startswith("__")


def _is_module(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except ModuleNotFoundError:  # its parent is no package
        return False


def test_the_private_names_that_only_the_tests_use_are_listed() -> None:
    used = _table(IMPORTED)
    found: dict[str, set[str]] = {}
    files = sorted(Path(__file__).resolve().parent.rglob("*.py"))
    assert len(files) > 30
    for path in files:
        source = path.read_text(encoding="utf-8")
        if source.startswith("# Copied from"):
            continue
        for module, name in _private_names(source):
            if name not in used.get(module, set()):
                found.setdefault(module, set()).add(name)
    assert found == _table(TESTS_ONLY)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("from adbwire.pin import _PinMixin", ("adbwire.pin", "_PinMixin")),
        ("from adbwire import pin\npin._x", ("adbwire.pin", "_x")),
        ("from adbwire import pin as p\nm.setattr(p, '_x', 1)", ("adbwire.pin", "_x")),
        ("import adbwire.pin\nadbwire.pin._x", ("adbwire.pin", "_x")),
        ("import adbwire.pin as p\np._x", ("adbwire.pin", "_x")),
        ("import adbwire.pin\nm.setattr(adbwire.pin, '_x', 1)", ("adbwire.pin", "_x")),
        ("import stateset.cli.parser\nstateset.cli._X", ("stateset.cli", "_X")),
        ("import stateset.cli\nstateset.cli.parser._X", ("stateset.cli.parser", "_X")),
        ("from stateset import cli\ncli.parser._X", ("stateset.cli.parser", "_X")),
        ("m.setattr('adbwire.pin._x', 1)", ("adbwire.pin", "_x")),
        ("import uidrive.cli\nuidrive.cli._HANDLERS", None),
        ("import uiprobe, uiprobe._clishared\nuiprobe._clishared.main", None),
        ("from adbwire import pin\npytest.param(pin, '_x')", None),
        ("from adbwire import pin\npin.REPIN_WAIT", None),
        ("from uidrive import cli\ncli._HANDLERS", None),
    ],
)
def test_each_way_to_a_private_name_is_seen(
    source: str, expected: tuple[str, str] | None
) -> None:
    assert _private_names(source) == ({expected} if expected else set())


def test_every_listed_name_exists() -> None:
    for table in (IMPORTED, TYPE_CHECKING_ONLY, TESTS_ONLY):
        for module, names in _table(table).items():
            imported = importlib.import_module(module)
            for name in names:
                assert hasattr(imported, name), (module, name)


def _self_attributes(node: ast.AST) -> set[str]:
    return {
        child.attr
        for child in ast.walk(node)
        if isinstance(child, ast.Attribute)
        and isinstance(child.value, ast.Name)
        and child.value.id == "self"
    }


def _reached_and_not_defined() -> set[str]:
    """The attributes on ``self`` in the classes of uidrive, less the methods and
    class attributes that they define and what their ``__init__`` sets. A
    declaration for the type checker alone defines nothing."""
    reached: set[str] = set()
    defined: set[str] = set()
    for tree in _trees():
        guarded = _type_checking_nodes(tree)
        for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
            reached |= _self_attributes(cls)
            for node in ast.walk(cls):
                if isinstance(node, ast.FunctionDef) and id(node) not in guarded:
                    defined.add(node.name)
                    if node.name == "__init__":
                        defined |= _self_attributes(node)
            for statement in cls.body:
                if isinstance(statement, ast.Assign):
                    targets = statement.targets
                elif isinstance(statement, ast.AnnAssign):
                    targets = [statement.target]
                else:
                    continue
                defined.update(t.id for t in targets if isinstance(t, ast.Name))
    return reached - defined


def test_the_members_reached_through_self_are_the_listed_ones() -> None:
    listed = {name for names in MEMBERS.values() for name in names.split()}
    assert _reached_and_not_defined() == listed | INSTANCE_ATTRIBUTES


def test_the_device_gets_each_listed_member_from_its_class() -> None:
    for cls, names in MEMBERS.items():
        for name in names.split():
            theirs = inspect.getattr_static(cls, name)
            assert inspect.getattr_static(Device, name) is theirs, (cls, name)


def test_a_device_object_has_each_listed_attribute(fake_adb: FakeAdbServer) -> None:
    screen = Screen("main", "com.example.shop/.Main", (El((0, 0, 10, 10)),))
    FakeAndroid(fake_adb, "emulator-5554", (screen,), start="main")
    device = Device(adb_server=fake_adb.address)
    assert set(vars(device)) >= INSTANCE_ATTRIBUTES
