"""G2: the start screen says which pages are read (event `progression`, never a share). No
real call: the reading and the models are simulated."""

from types import SimpleNamespace

from app.routes.generation import reading_progress
from tests.test_s09 import (  # noqa: F401 - `client` is a fixture
    _start,
    _upload,
    client,
    png_with_text,
)


def _up(part=(), rest=(), pages=()):
    doc = SimpleNamespace(pages=[SimpleNamespace(number=n) for n in pages]) if pages else None
    return SimpleNamespace(part=tuple(part), rest_pages=tuple(rest), doc=doc)


def test_the_pages_being_read_first():
    # C4: a notion's first pages are read first, the rest beside them: only the first ones
    assert reading_progress(_up(part=(5, 3, 4, 6), rest=(6,))) == {
        "type": "progression",
        "etape": "lecture",
        "pages": [3, 4, 5],
    }
    # no part asked: the whole document
    assert reading_progress(_up(pages=(1, 2)))["pages"] == [1, 2]
    assert reading_progress(_up())["pages"] == []


def test_the_progress_comes_before_the_reading_and_says_no_share(client):  # noqa: F811
    lecture = _upload(client, png_with_text(), attendre="false").json()["id"]
    events = _start(client, lecture=lecture)
    types = [e["type"] for e in events]
    assert "lecture" in types and "header" in types
    if "progression" in types:  # the reading was not over when the lesson started
        assert types.index("progression") < types.index("lecture")
        event = events[types.index("progression")]
        assert set(event) == {"type", "etape", "pages"} and event["etape"] == "lecture"
    # the reading already over: no progress sent (the start screen ticks the notch at once)
    again = _start(client, lecture=lecture)
    assert "progression" not in [e["type"] for e in again]
