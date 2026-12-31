"""Every package that src/uidrive imports is the standard library, uidrive, or in
a dependency that pyproject.toml declares, and each declared one is imported.

Every import statement counts, at the top of a module, inside a function or
for type checking only, by its top-level name. Each dependency is named by a full
commit or a tag (tests/test_installed_dependencies.py compares it with `uv.lock`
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
    r"@(?P<ref>[0-9a-f]{40}|v[0-9][0-9a-z.]*)"
)
# The packages of each distribution that uidrive uses.
PACKAGES = {
    "adbguest": {"adbguest"},
    "adbwire": {"adbwire"},
    "stateset": {"stateset"},
    "uiprobe": {"uiprobe"},
}


def required() -> dict[str, str]:
    """Return what pyproject.toml asks of each dependency, by the name of its
    distribution: a full commit, or the tag of a version."""
    found = {}
    for requirement in PYPROJECT["project"]["dependencies"]:
        match = PINNED.fullmatch(requirement)
        assert match, requirement
        found[match["name"]] = match["ref"]
    return found


def pinned() -> dict[str, str]:
    """Return the commit of each dependency, by the name of its distribution.

    For a tag it is the commit that the tag named when uv.lock was written.
    """
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    sources = {package["name"]: package["source"] for package in lock["package"]}
    versions = {package["name"]: package["version"] for package in lock["package"]}
    commits = {}
    for name, ref in required().items():
        locked = sources[name]["git"].rpartition("#")[2]
        commits[name] = locked if ref.startswith("v") else ref
        # The tag of a version and the version that was locked go together.
        assert not ref.startswith("v") or ref == f"v{versions[name]}", name
        assert re.fullmatch("[0-9a-f]{40}", commits[name]), name
    return commits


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
