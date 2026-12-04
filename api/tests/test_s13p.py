"""S13p: Gribou's question is always said: its own voice fails → its backup voice. Fake voice:
no paid call."""

from app.voice import lesson as lesson_mod
from app.voice.gribou import get_gribou
from tests.test_s12b import _start, client  # noqa: F401 - the same simulated app


def test_gribou_has_a_backup_voice() -> None:
    assert get_gribou().backup == "gribou-isabelle-25"


def test_route_gribou_voice_fails_the_backup_says_it(client, monkeypatch) -> None:  # noqa: F811
    sid = _start(client, tuteur="lea")
    for after in ("s1", "s2"):
        client.post(f"/generation/fil/{sid}/suite", json={"after": after})
    own = get_gribou().voice
    real = lesson_mod.LessonVoice.beat
    tried: list[str] = []

    async def beat(self, step_id: str, say: str):
        if step_id.endswith("-gribou"):
            tried.append(self.spec.name)
            if self.spec.name == own:
                return None  # Gemini in error or late
        return await real(self, step_id, say)

    monkeypatch.setattr(lesson_mod.LessonVoice, "beat", beat)
    out = client.get(f"/generation/fil/{sid}/gribou/s3").json()
    assert out["url"] and tried == [own, "gribou-isabelle-25"]


def test_the_request_completed_objectives_announced() -> None:
    from app.scenario.models import Header
    from app.scenario.prompt import PROMPT_FILE
    from app.voice.tutors import start_texts

    goals = ["la convolution", "le filtre", "le pas", "le padding", "le pooling"]
    head = Header.model_validate(
        {
            "version": 1,
            "lang": "fr",
            "title": "Les CNN",
            "mode": "notion",
            "objectifs": goals,
            "plan": [{"id": "s1", "title": "La convolution", "kind": "explain", "dur": 60}],
        }
    )
    assert head.objectifs == goals
    today = start_texts(head.title, ["La convolution"], objectifs=head.objectifs)[0]
    assert today == (
        "Aujourd'hui, on voit les CNN : "
        "la convolution, le filtre, le pas, le padding et le pooling."
    )
    rule = PROMPT_FILE.read_text(encoding="utf-8")
    assert '"objectifs"' in rule and "jamais** une raison de faire court" in rule
