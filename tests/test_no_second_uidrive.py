"""No installed distribution but uidrive's own holds files under uidrive/.

Such files would be a second package of the same name, which can be imported in
the place of this one.
"""

from __future__ import annotations

import csv
import importlib.metadata
import os
from pathlib import Path

import pytest


def claimed(record: str, site: Path) -> list[str]:
    """The entries of a RECORD, installed in the folder `site`, that lie in the
    package uidrive there. An entry is relative to `site` or absolute."""
    folder = os.path.normcase(os.path.normpath(site / "uidrive"))
    found = []
    for row in csv.reader(record.splitlines()):
        if not row:
            continue
        path = os.path.normcase(os.path.normpath(site / row[0]))
        if path.startswith(folder + os.sep):
            found.append(row[0])
    return found


def test_no_other_distribution_claims_a_file_of_uidrive() -> None:
    claims = {}
    seen = 0
    for distribution in importlib.metadata.distributions():
        name = distribution.metadata["Name"]
        if name == "uidrive":
            continue
        site = Path(str(distribution.locate_file("")))
        if held := claimed(distribution.read_text("RECORD") or "", site):
            claims[name] = len(held)
        seen += 1
    assert seen > 3
    assert claims == {}


@pytest.mark.parametrize(
    "entry",
    ["uidrive/__init__.py", "./uidrive/__init__.py", "../site/uidrive/cli/parser.py"],
)
def test_each_way_to_write_a_path_is_seen(tmp_path: Path, entry: str) -> None:
    site = tmp_path / "site"
    assert claimed(f"other/x.py,,\n{entry},,\n", site) == [entry]


def test_an_absolute_path_is_seen_and_a_similar_name_is_not(tmp_path: Path) -> None:
    site = tmp_path / "site"
    entry = str(site / "uidrive" / "__init__.py")
    assert claimed(f'"{entry}",,\n', site) == [entry]
    others = "uidrivex/x.py,,\nuidrive-1.dist-info/RECORD,,\n../../bin/uidrive,,\n"
    assert claimed(others, site) == []
