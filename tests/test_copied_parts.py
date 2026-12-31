"""The copied test parts name the repository, the file and the commit they are from.

The commit of a part from adbwire or uiprobe is the one that pyproject.toml
pins, or that uv.lock holds for a tag, so a new pin asks for new copies. Whether
the text of a copy is the one of that commit cannot be seen here. No test and no
part imports uicrawl.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from .test_declared_imports import pinned, top_level_imports

TESTS = Path(__file__).resolve().parent
COPIES = {
    "adbwire/__init__.py": ("adbwire", "tests/__init__.py"),
    "adbwire/conftest.py": ("adbwire", "tests/conftest.py"),
    "adbwire/connect_diagnostic.py": ("adbwire", "tests/connect_diagnostic.py"),
    "adbwire/fake_adb_server.py": ("adbwire", "tests/fake_adb_server.py"),
    "adbwire/helpers.py": ("adbwire", "tests/helpers.py"),
    "adbwire/offline_check.py": ("adbwire", "tests/offline_check.py"),
    "adbwire/offline_rules.py": ("uiprobe", "tests/adbwire/offline_rules.py"),
    "conftest.py": ("uiprobe", "tests/conftest.py"),
    "fake_device.py": ("uiprobe", "tests/fake_device.py"),
    "pin_requests.py": ("uiprobe", "tests/pin_requests.py"),
    "test_pin_requests.py": ("uiprobe", "tests/test_pin_requests.py"),
}
FIRST_LINE = re.compile(
    r"# Copied from NekoBend/(?P<repository>[a-z]+), (?P<file>[\w/.]+),"
    r" commit (?P<commit>[0-9a-f]{40})\."
)


def test_each_copy_names_the_pinned_commit() -> None:
    commits = pinned()
    for name, (repository, file) in COPIES.items():
        first = (TESTS / name).read_text(encoding="utf-8").split("\n", 1)[0]
        match = FIRST_LINE.fullmatch(first)
        assert match, (name, first)
        assert match["repository"] == repository, name
        assert match["file"] == file, name
        assert match["commit"] == commits[repository], name


def test_the_folder_of_adbwires_parts_holds_copies_only() -> None:
    found = {
        path.relative_to(TESTS).as_posix() for path in (TESTS / "adbwire").rglob("*.py")
    }
    assert found == {name for name in COPIES if name.startswith("adbwire/")}


def crawler_uses(source: str) -> list[str]:
    """Return each use of the crawler in `source`: an import statement, a call of
    `import_module`, `__import__` or `importorskip` with its name, and a
    monkeypatch target (``setattr`` or ``delattr`` of a string) in it. Only
    literal strings are read. A None entry in ``sys.modules``, which blocks it,
    is no use."""
    found = [name for name in top_level_imports(source) if name == "uicrawl"]
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        first = node.args[0]
        if not isinstance(first, ast.Constant) or not isinstance(first.value, str):
            continue
        function = node.func
        called = (
            function.attr
            if isinstance(function, ast.Attribute)
            else getattr(function, "id", "")
        )
        imports = called in {"import_module", "__import__", "importorskip"}
        patches = called in {"setattr", "delattr"}
        if (imports and first.value.split(".")[0] == "uicrawl") or (
            patches and first.value.startswith("uicrawl.")
        ):
            found.append(first.value)
    return found


def test_no_test_and_no_part_uses_the_crawler() -> None:
    files = sorted(TESTS.rglob("*.py"))
    assert len(files) > 30
    for path in files:
        assert crawler_uses(path.read_text("utf-8")) == [], path.name


@pytest.mark.parametrize(
    "source",
    [
        "import uicrawl",
        "from uicrawl.crawl import Policy",
        "importlib.import_module('uicrawl.crawl')",
        "import_module('uicrawl')",
        "__import__('uicrawl.crawl')",
        "pytest.importorskip('uicrawl.settings')",
        "monkeypatch.setattr('uicrawl.crawl.LIMIT', 1)",
        "monkeypatch.delattr('uicrawl.crawl.LIMIT')",
    ],
)
def test_the_crawler_check_finds_each_use(source: str) -> None:
    assert crawler_uses(source)


@pytest.mark.parametrize(
    "source",
    [
        "sys.modules['uicrawl'] = None",
        "monkeypatch.setitem(sys.modules, 'uicrawl', None)",
        "block('uicrawl')",
        "importlib.import_module(name)",
        "importlib.import_module('uicrawler')",
    ],
)
def test_the_crawler_check_passes_what_is_no_use(source: str) -> None:
    assert not crawler_uses(source)
