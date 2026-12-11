"""Shared fixtures: the in-process guards of B0b start empty, and the database guard available,
for each test."""

import os

import pytest

# P2: no loudness pass (ffmpeg) on the voices of every test; the P2 tests set their own target
os.environ.setdefault("VOIX_SONIE_LUFS", "0")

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
