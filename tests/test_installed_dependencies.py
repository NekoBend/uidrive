"""One commit of each dependency: required, locked, installed and imported.

adbwire, adbguest, stateset and uiprobe are each fetched from their own
repository, at the commit or the tag of a version that pyproject.toml names.
uv.lock says which commit a tag named when it was locked.
"""

from __future__ import annotations

import base64
import csv
import hashlib
import importlib.metadata
import io
import json
import os
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

import adbguest
import adbwire
import stateset
import uiprobe

from .test_declared_imports import PACKAGES, pinned, required

if TYPE_CHECKING:
    from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent
NAMES = ("adbguest", "adbwire", "stateset", "uiprobe")
# Each imported package, with the distribution that holds it.
IMPORTED = [
    (adbguest, "adbguest"),
    (adbwire, "adbwire"),
    (stateset, "stateset"),
    (uiprobe, "uiprobe"),
]
IDS = [package.__name__ for package, _ in IMPORTED]


def _address(name: str) -> str:
    return f"https://github.com/NekoBend/{name}.git"


def locked() -> dict[str, dict]:
    """The entries of uv.lock, by name; no name may stand there twice."""
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    entries = {package["name"]: package for package in lock["package"]}
    assert len(entries) == len(lock["package"])
    return entries


def test_the_dependencies_are_the_ones_checked_here() -> None:
    assert sorted(pinned()) == list(NAMES)
    assert {(package.__name__, name) for package, name in IMPORTED} == {
        (package, name) for name, packages in PACKAGES.items() for package in packages
    }


def test_the_lock_holds_the_required_commits() -> None:
    sources = {
        name: package["source"]
        for name, package in locked().items()
        if "git" in package["source"]
    }
    assert sources == {
        name: {"git": f"{_address(name)}?rev={ref}#{pinned()[name]}"}
        for name, ref in required().items()
    }


def test_the_lock_says_that_uidrive_needs_them() -> None:
    uidrive = locked()["uidrive"]
    assert sorted(entry["name"] for entry in uidrive["dependencies"]) == list(NAMES)
    needs = uidrive["metadata"]["requires-dist"]
    assert sorted(needs, key=lambda entry: entry["name"]) == [
        {"name": name, "git": f"{_address(name)}?rev={ref}"}
        for name, ref in sorted(required().items())
    ]


@pytest.mark.parametrize("name", NAMES)
def test_the_installed_one_is_of_the_required_commit(name: str) -> None:
    # Fails in an environment that was not synced after the commit changed.
    text = importlib.metadata.distribution(name).read_text("direct_url.json")
    assert text is not None, f"{name} was not installed from its repository"
    source = json.loads(text)
    assert source["url"] == _address(name)
    assert source["vcs_info"]["commit_id"] == pinned()[name]


@pytest.mark.parametrize("package", [adbguest, adbwire, stateset, uiprobe], ids=NAMES)
def test_the_installed_one_has_the_locked_version(package: ModuleType) -> None:
    name = package.__name__
    version = locked()[name]["version"]
    assert version == importlib.metadata.version(name)
    assert version == package.__version__


@pytest.mark.parametrize(("package", "name"), IMPORTED, ids=IDS)
def test_the_imported_one_is_the_installed_one(package: ModuleType, name: str) -> None:
    loaded = Path(str(package.__file__)).resolve()
    installed = importlib.metadata.distribution(name).locate_file(
        f"{package.__name__}/__init__.py"
    )
    assert loaded == Path(str(installed)).resolve()
    assert not loaded.is_relative_to(ROOT / "src")


def _placed(path: Path) -> Path:
    """`path` in one written form, so that two of them can be compared. A link in
    the place of the file itself is kept: an installer may link to its cache."""
    path = Path(os.path.normpath(path))
    return path.parent.resolve() / path.name


def _recorded(record: str, site: Path, name: str) -> dict[Path, str]:
    """The files of the package `name` in the text of a RECORD, with their digests.
    Compiled files are left out."""
    folder = (site / name).resolve()
    recorded = {}
    for file, digest, _size in csv.reader(record.splitlines()):
        path = _placed(site / file)
        if path.is_relative_to(folder) and "__pycache__" not in path.parts:
            recorded[path] = digest
    return recorded


def record_problems(record: str, site: Path, name: str) -> list[str]:
    """What differs between the files of the package `name` in the folder `site`
    and `record`, the text of a RECORD that was installed there.

    A path in it is relative to `site` or absolute, and is written with the
    separators of the system or with ``/``. Its digest names the algorithm; a file
    without one only has to be there. Compiled files are left out.
    """
    folder = (site / name).resolve()
    recorded = _recorded(record, site, name)
    present = {
        path
        for path in folder.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }
    problems = [f"missing: {path.name}" for path in recorded.keys() - present]
    problems += [f"not recorded: {path.name}" for path in present - recorded.keys()]
    for path in recorded.keys() & present:
        algorithm, _, expected = recorded[path].partition("=")
        if not algorithm:
            continue
        content = hashlib.new(algorithm, path.read_bytes()).digest()
        found = base64.urlsafe_b64encode(content).rstrip(b"=").decode("ascii")
        if found != expected:
            problems.append(f"changed: {path.name}")
    return sorted(problems)


@pytest.mark.parametrize(("package", "name"), IMPORTED, ids=IDS)
def test_the_installed_files_are_those_of_the_distribution(
    package: ModuleType, name: str
) -> None:
    # Another distribution that holds a package of the same name would write
    # over them. RECORD is read as it is: importlib.metadata.files leaves out
    # missing files.
    folder = package.__name__
    distribution = importlib.metadata.distribution(name)
    record = distribution.read_text("RECORD")
    assert record is not None
    site = Path(str(distribution.locate_file("")))
    assert (site / folder).resolve() / "__init__.py" in _recorded(record, site, folder)
    assert record_problems(record, site, folder) == []


def _digest(content: bytes, algorithm: str = "sha256") -> str:
    digest = hashlib.new(algorithm, content).digest()
    return f"{algorithm}={base64.urlsafe_b64encode(digest).rstrip(b'=').decode()}"


@pytest.fixture
def site(tmp_path: Path) -> Path:
    """A made-up folder of installed packages, with the package `pkg` in it."""
    folder = tmp_path / "site"
    (folder / "pkg" / "__pycache__").mkdir(parents=True)
    (folder / "pkg" / "__init__.py").write_bytes(b"a = 1\n")
    (folder / "pkg" / "part.py").write_bytes(b"b = 2\n")
    (folder / "pkg" / "__pycache__" / "part.pyc").write_bytes(b"compiled")
    return folder


def test_a_record_may_write_a_path_in_each_way(site: Path) -> None:
    first, second = _digest(b"a = 1\n"), _digest(b"b = 2\n")
    for path in (
        "pkg/part.py",
        os.path.join("pkg", "part.py"),  # noqa: PTH118 - the system's separator
        "./pkg/part.py",
        "../site/pkg/part.py",
        str(site / "pkg" / "part.py"),
        (site / "pkg" / "part.py").as_posix(),
    ):
        # Written as CSV: an absolute path may hold a comma.
        text = io.StringIO()
        csv.writer(text).writerows(
            [
                ("pkg/__init__.py", first, "6"),
                (path, second, "6"),
                ("other/x.py", "", ""),
            ]
        )
        assert record_problems(text.getvalue(), site, "pkg") == [], path


@pytest.mark.parametrize("algorithm", ["sha256", "sha384", "sha512"])
def test_the_digest_is_checked_by_the_algorithm_it_names(
    site: Path, algorithm: str
) -> None:
    good, bad = _digest(b"b = 2\n", algorithm), _digest(b"b = 3\n", algorithm)
    record = "pkg/__init__.py,,\npkg/part.py,"
    assert record_problems(f"{record}{good},6\n", site, "pkg") == []
    assert record_problems(f"{record}{bad},6\n", site, "pkg") == ["changed: part.py"]


def test_a_missing_and_an_unrecorded_file_are_found(site: Path) -> None:
    record = "pkg/__init__.py,,\npkg/gone.py,,\n"
    assert record_problems(record, site, "pkg") == [
        "missing: gone.py",
        "not recorded: part.py",
    ]


@pytest.mark.parametrize("name", [package.__name__ for package, _ in IMPORTED])
def test_the_wheel_does_not_hold_it(name: str) -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert name not in project["tool"]["uv"]["build-backend"]["module-name"]
    assert not (ROOT / "src" / name / "__init__.py").exists()
