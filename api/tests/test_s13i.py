"""S13i: the wait between steps measured as the player asks (step 2 as soon as step 1 starts)."""

from app.generation.fil_compare import between_wait, median


def test_step_2_asked_when_step_1_starts():
    # a call of 8 s: step 1 lasts 40 s, asked at its start: no wait
    assert between_wait(8.0, 40.0, first=True) == 0.0
    # the same call for a later step: asked 15 s before its end: no wait either
    assert between_wait(8.0, 40.0, first=False) == 0.0
    # a slow call (20 s): 5 s of wait after a later step, none after step 1
    assert between_wait(20.0, 40.0, first=False) == 5.0
    assert between_wait(20.0, 40.0, first=True) == 0.0
    # a short step (10 s): all of it
    assert between_wait(12.0, 10.0, first=False) == 2.0


def test_median():
    assert median([]) == 0.0
    assert median([3.0, 1.0, 2.0]) == 2.0
    assert median([1.0, 2.0, 3.0, 4.0]) == 2.5
