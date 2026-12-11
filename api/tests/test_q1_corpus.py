"""Q1: the corpus of understanding, simulated (a non-regression test of the code around the
model: direct orders, the code's rules, the checks)."""

import asyncio
import io
import json
from collections import Counter

import pytest

from app.generation import corpus_oral, orders
from app.generation.settle import asking, ordered, taken_back


def test_the_corpus_is_whole() -> None:
    corpus = corpus_oral.load()
    assert len(corpus) == 186  # R25: 3 « recommence la vallée » and 3 of their traps
    assert len({e["id"] for e in corpus}) == 186
    by = Counter(e["famille"] for e in corpus)
    assert by["piege"] >= 50 and by["ordre"] >= 30 and by["question"] >= 20
    assert by["reponse"] >= 20 and by["hesitation"] >= 15
    # the 40 sentences recorded (docs/recette/audio/PHRASES.md), each once
    audio = sorted(e["audio"] for e in corpus if "audio" in e)
    assert audio == [f"{i:02d}" for i in range(1, 41)]


def test_no_trap_is_a_direct_order() -> None:
    for e in corpus_oral.load():
        if e["famille"] == "piege":
            assert orders.match(e["texte"]) is None, e["texte"]


def test_the_simulated_corpus_holds() -> None:
    out = io.StringIO()
    scored, numbers = asyncio.run(corpus_oral.run(out=out))
    assert numbers["actions_a_tort_pieges"] == 0, out.getvalue()
    assert numbers["actions_a_tort_total"] == 0, out.getvalue()
    missed = [s.entry["id"] for s in scored if not (s.order_ok and s.args_ok)]
    assert not missed, out.getvalue()
    assert numbers["chemins"]["direct"] >= 30
    assert "| piege |" in numbers["rapport"]


def test_the_command_line_writes_the_report(tmp_path, capsys) -> None:
    path = tmp_path / "rapport.md"
    assert corpus_oral.main(["--cas", "piege", "--rapport", str(path)]) == 0
    assert "Actions à tort sur les pièges : **0**" in path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("heard", "asks"),
    [
        ("Pourquoi tu as effacé ?", True),
        ("Tu peux m'expliquer pourquoi on revient au début ?", True),
        ("Est-ce que tu vas effacer le tableau ?", True),
        ("On recommence à zéro à chaque exercice ?", True),
        ("Tu peux effacer le tableau ?", False),
        ("Est-ce que tu peux recommencer à l'étape un ?", False),
        ("Efface le tableau.", False),
        ("Attends, je note.", False),
    ],
)
def test_asking(heard: str, asks: bool) -> None:
    assert asking(heard) is asks


def test_taken_back() -> None:
    assert taken_back("Efface le tableau… non, attends, laisse-le.")
    assert taken_back("Pause… non, en fait, c'est bon.")
    assert taken_back("Euh… efface… non, laisse, remets.")
    assert not taken_back("Non non, continue.")
    assert ordered("Vire tout ça.") and not ordered("")


def test_an_oracle_is_a_valid_decision() -> None:
    from app.generation.judge import read_decided_full

    for e in corpus_oral.load():
        out, why, _ = read_decided_full(json.dumps(corpus_oral.oracle(e), ensure_ascii=False))
        assert out is not None, (e["id"], why)
