"""Shared fixtures: the in-process guards of B0b start empty for each test."""

import pytest

from app.accounts import garde


@pytest.fixture(autouse=True)
def _fresh_guards():
    garde.WINDOWS.reset()
    garde.reset_spent()
    yield
    garde.WINDOWS.reset()
    garde.reset_spent()
