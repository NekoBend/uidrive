"""`uidrive tap --text` ignores invisible characters, in the label and the pattern.

The rule is uiprobe's (`Screen.find`); this checks that the command goes by it.
A literal match counts first, so "\\u200b" can match a label that is exactly
that. When nothing matches literally, both sides are compared without the
invisible characters, and a pattern that is then empty matches nothing.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from tests.fake_device import El, FakeAndroid, Screen
from uidrive import cli

if TYPE_CHECKING:
    from tests.adbwire.fake_adb_server import FakeAdbServer

SERIAL = "emulator-5554"
SHOP = "com.example.shop"
ZERO_WIDTH_SPACE = "\u200b"
SCREENS = (
    Screen(
        "main",
        f"{SHOP}/.Main",
        (
            El((10, 10, 150, 60), text=f"Wi{ZERO_WIDTH_SPACE}-Fi"),
            El((10, 300, 150, 350), text="Plain"),
            El((10, 400, 150, 450), text=ZERO_WIDTH_SPACE),
        ),
    ),
)


@pytest.fixture
def android(fake_adb: FakeAdbServer) -> FakeAndroid:
    return FakeAndroid(fake_adb, SERIAL, SCREENS, start="main")


@pytest.mark.parametrize(
    ("pattern", "point"),
    [
        ("Wi-Fi", (80, 35)),
        (f"Wi{ZERO_WIDTH_SPACE}-Fi", (80, 35)),
        (f"Plain{ZERO_WIDTH_SPACE}", (80, 325)),
        ("\u2060Pl\u200dain\ufeff", (80, 325)),
    ],
)
def test_tap_reaches_the_label_through_invisible_characters(
    fake_adb: FakeAdbServer,
    android: FakeAndroid,
    pattern: str,
    point: tuple[int, int],
) -> None:
    argv = ["--adb-server", fake_adb.address, "tap", "--text", pattern]
    assert cli.run(argv) == 0
    assert [i.point for i in android.inputs if i.kind == "tap"] == [point]


@pytest.mark.parametrize("pattern", ["\u2060", "\u200d\ufeff", " \u200e "])
def test_a_pattern_of_invisible_characters_alone_taps_nothing(
    fake_adb: FakeAdbServer,
    android: FakeAndroid,
    capsys: pytest.CaptureFixture[str],
    pattern: str,
) -> None:
    argv = ["--adb-server", fake_adb.address, "tap", "--text", pattern, "--json"]
    code = cli.run(argv)
    error = json.loads(capsys.readouterr().out)["error"]
    assert (code, error["code"]) == (12, "element_not_found")
    assert android.inputs == []


def test_a_literal_match_wins_and_is_the_only_one_tapped(
    fake_adb: FakeAdbServer,
) -> None:
    both = Screen(
        "main",
        f"{SHOP}/.Main",
        (
            El((10, 10, 150, 60), text="Wi-Fi", go="main"),
            El((10, 100, 150, 150), text=f"Wi{ZERO_WIDTH_SPACE}-Fi", go="main"),
        ),
    )
    android = FakeAndroid(fake_adb, SERIAL, (both,), start="main")
    for pattern in ("Wi-Fi", f"Wi{ZERO_WIDTH_SPACE}-Fi"):
        argv = ["--adb-server", fake_adb.address, "tap", "--text", pattern]
        assert cli.run(argv) == 0
    assert [i.point for i in android.inputs if i.kind == "tap"] == [(80, 35), (80, 125)]


def test_invisible_characters_alone_do_not_press_an_unlabelled_button(
    fake_adb: FakeAdbServer,
) -> None:
    blank = Screen(
        "main", f"{SHOP}/.Main", (El((10, 10, 150, 60), text="", go="main"),)
    )
    android = FakeAndroid(fake_adb, SERIAL, (blank,), start="main")
    argv = ["--adb-server", fake_adb.address, "tap", "--text", ZERO_WIDTH_SPACE]
    assert cli.run(argv) == 12
    assert android.inputs == []
