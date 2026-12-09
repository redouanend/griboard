"""Shared fixtures: the in-process guards of B0b start empty, and the database guard available,
for each test."""

import pytest

from app import db
from app.accounts import garde


@pytest.fixture(autouse=True)
def _fresh_guards():
    garde.WINDOWS.reset()
    garde.reset_spent()
    db.GUARD.reset()
    yield
    garde.WINDOWS.reset()
    garde.reset_spent()
