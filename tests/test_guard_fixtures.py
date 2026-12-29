"""Every collected test runs under the guard fixtures of tests/adbwire/conftest.py.

A fixture of the same name in a test module or in a conftest.py below tests/
would replace a guard for the tests it covers. This compares, for each
collected test, the fixture that applies to it with the function that is
defined there, by identity.

tests/conftest.py also re-exports every fixture and pytest hook defined there,
as the very same objects, so that one added there reaches the other tests too.
"""

from __future__ import annotations

import pytest

import tests.conftest
from tests.adbwire import conftest as source

# The fixtures that arm the guards, autouse for every test.
GUARDS = frozenset(
    {
        "_clean_environment",
        "_guards",
        "_loopback_up",
        "blocked_attempts",
        "connections",
        "processes",
    }
)


def test_every_fixture_and_hook_is_re_exported() -> None:
    # The class of a fixture function as pytest makes it, taken from a known one.
    fixture_type = type(source.fake_adb)
    names = {
        name
        for name, value in vars(source).items()
        if isinstance(value, fixture_type)
        or (name.startswith("pytest_") and callable(value))
    }
    assert {"_guards", "fake_adb", "pytest_sessionstart"} <= names
    assert set(tests.conftest.__all__) == names
    for name in names:
        assert getattr(tests.conftest, name) is getattr(source, name), name


def test_every_collected_test_runs_the_guards(request: pytest.FixtureRequest) -> None:
    functions = {name: getattr(source, name)._get_wrapped_function() for name in GUARDS}
    items = request.session.items
    assert request.node in items
    wrong = {}
    for item in items:
        assert isinstance(item, pytest.Function)
        definitions = item._fixtureinfo.name2fixturedefs
        for name in GUARDS:
            closest = definitions[name][-1].func if name in definitions else None
            if name not in item.fixturenames or closest is not functions[name]:
                wrong[item.nodeid, name] = closest
    assert wrong == {}
