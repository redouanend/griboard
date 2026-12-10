"""C5: a real start, never the first call made again whole (feedback 69: the first answer, plan +
step 1, refused for `schema`, then asked again whole: plan at 40 s instead of ≈ 11 s).

1. `/cout` gives each refusal (type, first 3 errors of the validator) and the times of each call
   of the start (first byte, header read, step 1 read, end);
2. a valid header is sent at once, whatever step 1 gives; a header refused is mended by the code,
   else asked again alone (short call), step 1 of the stream kept;
3. a step 1 refused for `schema` is mended by the code (missing `say`, `say` too long, missing
   id, a gesture toward an absent element left out), else only its faulty beats are asked again;
4. the bench: with a first answer refused for `schema`, the first word at the same time as a
   start without refusal. No paid call: simulated models.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field

import pytest

from app.generation.fil import FilGenerator, faulty_parts
from app.generation.prompts import fil_part_repair_message
from app.providers.simulated import SimulatedLLM
from app.scenario.check import mended_header
from app.scenario.drop import without_ghosts
from app.scenario.mend import _cut
from app.scenario.report import Problem
from tests.test_judge import client  # noqa: F401 - fixture

STATEMENT = "Un réservoir conique se remplit à débit constant."
BAD_TEXT = {"do": "draw", "el": {"type": "text", "id": "t_vide", "text": ""}}  # never mended


@dataclass
class Spoiling(SimulatedLLM):
    """The simulated model whose start answer (header + step 1) is spoilt once: `step` (a beat
    of step 1 refused for `schema`), `header` (a header the code cannot mend), `mendable` (a
    header and a step 1 the code mends), `ghost` (a gesture toward an absent element)."""

    spoil: str = ""
    asked: list[str] = field(default_factory=list)

    def reply_for(self, request):
        text = super().reply_for(request)
        first = request.messages[0].content if request.messages else ""
        start = len(request.messages) == 1 and "Leçon au fil" in first
        if start or len(request.messages) > 1 and "Leçon au fil" in first:
            self.asked.append("debut" if start else request.messages[-1].content)
        if not start or not self.spoil:
            return text
        answer = json.loads(text)
        step = answer["steps"][0]
        if self.spoil == "step":
            step["beats"][1].setdefault("do", []).append(copy.deepcopy(BAD_TEXT))
        elif self.spoil == "header":
            del answer["header"]["plan"][0]["title"]
        elif self.spoil == "mendable":
            del answer["header"]["version"]
            answer["header"]["title"] = "Titre " * 30
            answer["header"]["plan"][1]["kind"] = "Explain"
            step["beats"][0]["say"] = "Une phrase assez longue pour compter. " * 14
            del step["beats"][1]["say"]
        elif self.spoil == "ghost":
            step["beats"][1].setdefault("do", []).append({"do": "highlight", "id": "fantome"})
        self.spoil = ""
        return json.dumps(answer, ensure_ascii=False)


def _events(text: str) -> list[dict]:
    return [json.loads(x[5:]) for x in text.splitlines() if x.startswith("data:")]


def _start(client, monkeypatch, spoil: str) -> tuple[list[dict], Spoiling, dict]:  # noqa: F811
    import app.routes.generation as gen

    llm = Spoiling(spoil=spoil)
    monkeypatch.setattr(gen, "get_llm", lambda *a, **k: llm)
    with client.stream("POST", "/generation/fil", json={"statement": STATEMENT}) as res:
        assert res.status_code == 200, res.read()
        events = _events("".join(res.iter_text()))
    cout = client.get(f"/generation/fil/{events[0]['id']}/cout").json()
    return events, llm, cout


def _repairs(llm: Spoiling) -> list[str]:
    return [a for a in llm.asked if a != "debut"]


# --- 1 and 3: the step 1 refused, its faulty beat asked again alone -----------------------------


def test_a_refused_step_1_keeps_the_header_sent_and_asks_its_faulty_beat_only(
    client,  # noqa: F811
    monkeypatch,
) -> None:
    events, llm, cout = _start(client, monkeypatch, "step")
    types = [e["type"] for e in events]
    assert events[-1]["status"] == "valide", events[-1]
    assert types.index("header") < types.index("step")
    assert llm.asked.count("debut") == 1  # never the whole start again
    (repair,) = _repairs(llm)
    assert "seulement dans les temps `beats[1]`" in repair and '"beats": {"1"' in repair
    step = next(e for e in events if e["type"] == "step")["step"]
    assert all(a.get("el", {}).get("id") != "t_vide" for b in step["beats"] for a in b["do"])
    # /cout: the refusal, its type, its first errors (validator messages, cut)
    (refusal,) = cout["refusals"]
    assert refusal["types"] == "schema" and refusal["appel"] == "debut"
    assert 1 <= len(refusal["erreurs"]) <= 3 and all(len(m) <= 200 for m in refusal["erreurs"])
    assert "beats[1]" in refusal["erreurs"][0] and STATEMENT not in json.dumps(refusal)
    call = cout["start_calls"][0]
    assert call["appel"] == "debut"
    assert 0 <= call["premier_octet_s"] <= call["entete_s"] <= call["etape1_s"] <= call["fin_s"]
    assert cout["repairs"] == 1


def test_the_part_repair_message_and_its_answer_put_back() -> None:
    raw = {"id": "s1", "kind": "explain", "beats": [{"say": "a"}, {"say": "b"}, {"say": "c"}]}
    errors = [Problem("schema", "", "", (), "steps[0]{s1}.beats[1].do[0].el.text: too short")]
    assert faulty_parts(errors, raw) == ([1], False)
    overlap = [Problem("overlap", "s1", "beats[2]", ("x", "y"), "overlap")]
    assert faulty_parts(errors + overlap, raw) == ([1, 2], False)
    assert faulty_parts([Problem("length", "s1", "", (), "1 beat")], raw) is None  # whole step
    every = [Problem("overlap", "s1", f"beats[{i}]", (), "x") for i in range(3)]
    assert faulty_parts(every, raw) is None  # all at fault: the whole step
    message = fil_part_repair_message(errors, "s1", [1], False)
    assert "Rends uniquement le JSON" in message and "header" not in message
    answer = json.dumps({"beats": {"1": {"say": "b corrigé"}}})
    step, plan, _ = FilGenerator._parse_part(answer, raw)
    assert [b["say"] for b in step["beats"]] == ["a", "b corrigé", "c"] and plan is None
    assert raw["beats"][1]["say"] == "b"  # the base is never changed
    whole = json.dumps({"step": {**raw, "beats": [{"say": "z"}]}})  # a whole step: read as such
    assert FilGenerator._parse_part(whole, raw)[0]["beats"] == [{"say": "z"}]


# --- 2: the header -----------------------------------------------------------------------------


def test_a_header_the_code_mends_needs_no_call_and_step_1_is_mended_too(
    client,  # noqa: F811
    monkeypatch,
) -> None:
    events, llm, cout = _start(client, monkeypatch, "mendable")
    assert events[-1]["status"] == "valide", events[-1]
    assert llm.asked == ["debut"]  # no repair call at all
    assert cout["refusals"] == []
    header = next(e for e in events if e["type"] == "header")["header"]
    assert header["version"] == 1 and len(header["title"]) <= 120
    step = next(e for e in events if e["type"] == "step")["step"]
    assert all(len(b["say"]) <= 400 for b in step["beats"])


def test_a_header_the_code_cannot_mend_is_asked_again_alone(client, monkeypatch) -> None:  # noqa: F811
    events, llm, cout = _start(client, monkeypatch, "header")
    assert events[-1]["status"] == "valide", events[-1]
    assert llm.asked.count("debut") == 1  # never the whole start again
    (repair,) = _repairs(llm)
    assert "refusé l'en-tête de ta réponse" in repair and "plan[0]{s1}.title" in repair
    refusal = cout["refusals"][0]
    assert refusal["appel"] == "debut" and "plan[0]{s1}.title" in refusal["erreurs"][0]
    assert [c["appel"] for c in cout["start_calls"]] == ["debut", "debut:entete"]


def test_header_mending_rules() -> None:
    raw = {
        "lang": "Français",
        "layout": "cahier",
        "title": "Un titre " * 20,
        "mode": "notion",
        "objectifs": ["o"] * 10,
        "zones": [{"id": "z"}],
        "plan": [
            {"id": "Étape 1", "title": "Intro", "kind": "Explain"},
            {"title": "Suite", "kind": "explain", "dur": 900},
            {"id": "s3", "title": "Fin " * 30, "kind": "explain", "dur": 30},
        ],
    }
    header, fixes = mended_header(raw, "notion")
    assert header.version == 1 and header.lang == "fr" and len(header.objectifs) == 8
    assert [p.id for p in header.plan] == ["etape_1", "s2", "s3"]
    assert header.plan[1].dur == 600 and header.plan[0].dur == 60 and not header.zones
    assert len(header.title) <= 120 and not header.title.endswith(" ")
    assert len(fixes) >= 8
    with pytest.raises(ValueError):
        mended_header({**raw, "plan": [{"id": "s1", "kind": "explain", "dur": 30}]}, "notion")


# --- 3: what the code mends in a step ------------------------------------------------------------


def test_a_gesture_toward_an_absent_element_is_left_out_at_the_start(client, monkeypatch) -> None:  # noqa: F811
    events, llm, cout = _start(client, monkeypatch, "ghost")
    assert events[-1]["status"] == "valide", events[-1]
    assert llm.asked == ["debut"]
    assert any("fantome" in line for line in cout["dropped_items"])


def test_without_ghosts_keeps_what_puts_content_on_the_board() -> None:
    raw = {
        "id": "s1",
        "beats": [
            {"say": "a", "do": [{"do": "highlight", "id": "x"}, {"do": "reveal", "id": "y"}]}
        ],
    }
    errors = [
        Problem("schema", "", "", (), "steps[0]{s1}.beats[0].do[0].id: unknown element 'x' (n)"),
        Problem("schema", "", "", (), "steps[0]{s1}.beats[0].do[1].id: unknown element 'y' (n)"),
    ]
    step, lines = without_ghosts(raw, errors)
    assert step["beats"][0]["do"] == [{"do": "reveal", "id": "y"}] and len(lines) == 1
    assert len(raw["beats"][0]["do"]) == 2


def test_a_long_say_is_cut_between_sentences() -> None:
    text = "Première phrase. " * 20 + "Une très longue phrase " + "mot " * 120
    pieces = _cut(text, 400)
    assert all(len(p) <= 400 for p in pieces) and len(pieces) >= 2
    assert " ".join(pieces).split() == text.split()


# --- 4: the bench --------------------------------------------------------------------------------


def test_the_first_word_comes_as_soon_with_a_refused_first_answer(
    client,  # noqa: F811
    monkeypatch,
    tmp_path,
) -> None:
    """T2: the bench without refusal runs once for the three refusals (it ran 3 times)."""
    import tests.test_c4_depart as c4

    times = {}
    for name in ("", "step", "mendable", "header"):

        @dataclass
        class Bench(Spoiling):
            spoil: str = name

        monkeypatch.setattr(c4, "SimulatedLLM", Bench)
        times[name or "sans refus"] = c4._bench(
            client, monkeypatch, tmp_path / (name or "ok"), document=False, after=True
        )
    ok = times["sans refus"]
    for spoil in ("step", "mendable", "header"):
        refused = times[spoil]
        print(f"\nC5 1re réponse refusée ({spoil})")
        for key in ok:
            print(f"  {key:22} sans refus {ok[key]!s:>6}   refus {refused[key]!s:>6}")
        if spoil == "header":
            # a header the code cannot mend: one short call (the header alone), asked as soon as
            # it is refused, while the stream goes on (before C5: the whole start again, ≈ 20 s)
            assert refused["plan"] <= ok["plan"] + 2.5, (spoil, ok, refused)
            assert refused["1er mot joué"] <= ok["1er mot joué"] + 3.0, (spoil, ok, refused)
            continue
        # the programme is the first word: the same time (± the jitter of a loaded machine)
        assert refused["plan"] <= ok["plan"] + 1.0, (spoil, ok, refused)
        assert refused["1er mot joué"] <= ok["1er mot joué"] + 1.5, (spoil, ok, refused)
