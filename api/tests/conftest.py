"""Shared fixtures: the in-process guards of B0b start empty, and the database guard available,
for each test (R21: and no voice provider marked out of credit; Q11: the level not asked again
by default)."""

import os

import pytest

# P2: no loudness pass (ffmpeg) on the voices of every test; the P2 tests set their own target
os.environ.setdefault("VOIX_SONIE_LUFS", "0")
# MOB2: step 2 is not written by itself after step 1 (the tests count their model calls and
# script their replies); test_mob2_suite.py turns it on
os.environ.setdefault("SUITE_DES_ETAPE1", "0")

from app import db
from app.accounts import garde
from app.generation import rappels
from app.providers.tts import reset_credit


@pytest.fixture(autouse=True)
def _fresh_guards():
    garde.WINDOWS.reset()
    garde.reset_spent()
    db.GUARD.reset()
    reset_credit()  # R21: no voice provider left « out of credit » by another test
    # Q11: the scripted models answer the hand-made examples, whose headers carry no `niveau`:
    # the header is not asked again for it (tests/test_q11_coherence.py turns it on)
    rappels.ASK_LEVEL = False
    yield
    rappels.ASK_LEVEL = True
    garde.WINDOWS.reset()
    garde.reset_spent()
    reset_credit()
