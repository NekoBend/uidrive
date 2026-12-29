"""Every package that src/uidrive imports is the standard library, uidrive, or in
a dependency that pyproject.toml declares, and each declared one is imported.

Every import statement counts, at the top of a module, inside a function or
for type checking only, by its top-level name. The commit of each dependency
is a full one (tests/test_installed_dependencies.py compares it with `uv.lock`
and with what is installed).
"""

from __future__ import annotations

import ast
import re
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
SOURCES = sorted((ROOT / "src" / "uidrive").rglob("*.py"))
PINNED = re.compile(
    r"(?P<name>[a-z]+) @ git\+https://github\.com/NekoBend/(?P=name)\.git"
    r"@(?P<commit>[0-9a-f]{40})"
)
# The packages of each distribution that uidrive uses: uiprobe's holds stateset.
PACKAGES = {
    "adbguest": {"adbguest"},
    "adbwire": {"adbwire"},
    "uiprobe": {"uiprobe", "stateset"},
}


def pinned() -> dict[str, str]:
    """Return the commit of each dependency, by the name of its distribution."""
    found = {}
    for requirement in PYPROJECT["project"]["dependencies"]:
        match = PINNED.fullmatch(requirement)
        assert match, requirement
        found[match["name"]] = match["commit"]
    return found


def top_level_imports(source: str) -> set[str]:
    """Return the top-level name of every absolute import in `source`."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module.split(".")[0])
    return found


def foreign(source: str) -> set[str]:
    """Return the imports of `source` that are neither standard library nor uidrive."""
    return top_level_imports(source) - set(sys.stdlib_module_names) - {"uidrive"}


def test_every_import_is_declared_and_every_declared_package_is_used() -> None:
    assert len(SOURCES) > 10
    used = {name for path in SOURCES for name in foreign(path.read_text("utf-8"))}
    assert used == {name for dist in pinned() for name in PACKAGES[dist]}


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("import requests", {"requests"}),
        ("import os.path\nimport yaml", {"yaml"}),
        ("def f():\n    import numpy as np", {"numpy"}),
        ("if TYPE_CHECKING:\n    from uicrawl.crawl import Policy", {"uicrawl"}),
        ("import uidrivex", {"uidrivex"}),
        ("from . import sibling\nfrom uidrive.keys import X\nimport re", set()),
    ],
)
def test_the_check_finds_each_foreign_import(source: str, expected: set[str]) -> None:
    assert foreign(source) == expected
