"""Smoke test that the installed package can be imported."""

import lmf


def test_package_imports() -> None:
    assert lmf.__doc__
