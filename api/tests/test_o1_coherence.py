"""O1: the coherence of the tutor's answers to an intervention (checked by the code, one
decision asked again at most), the bench of interventions (simulated), and the times of an
oral intervention (`…/intervention/temps`, `/cout`)."""

import asyncio
import io
import json
from collections import Counter

import pytest

from app.generation import banc_interventions as banc
from app.generation import coherence
from app.generation.judge import _Decided, decide
from app.generation.presented import PresentationState, Turn, present, render
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM
from tests.test_judge import client, start  # noqa: F401 - fixture

SPEC = get_registry().get("haiku")


def _out(**fields) -> _Decided:
    base = {
        "intentions": ["question_cours"],
        "reponse": "repondre",
        "reprise": "auto",
        "dit": "Oui.",
    }
    return _Decided.model_validate(base | fields)


def _state(**over) -> PresentationState:
    return banc.base_state(**over)


# --- the bench (simulated) ----------------------------------------------------------------------


def test_the_bench_holds_in_simulation() -> None:
    out = io.StringIO()
    results = asyncio.run(banc.run(out=out))
    bad = [(c.name, b) for c, b, _ in results if b]
    assert bad == [], out.getvalue()
    families = Counter(c.family for c, _, _ in results)
    assert len(results) >= 30
    assert families["a_cote"] >= 10 and families["annonce"] >= 10
    for name in (
        "question",
        "incompris",
        "reponse",
        "contestation",
        "exemple",
        "hors_sujet",
        "commande",
        "enchainement",
    ):
        assert families[name] >= 1, name
    # each case meant to be refused first was refused, then the second decision kept
    refused = [c for c, _, f in results if c.expect.first_refused]
    assert len(refused) >= 20 and all(
        f.failed is not None for c, _, f in results if c.expect.first_refused
    )
    assert "cas tenus" in out.getvalue()


def test_the_bench_command_line_simulated(capsys) -> None:
    assert banc.main(["--cas", "a-cote-limite"]) == 0
    assert "1/1 cas tenus" in capsys.readouterr().out


# --- (1) beside the question ---------------------------------------------------------------------


def test_an_answer_about_something_else_is_beside() -> None:
    out = _out(
        dit="Le volume d'un cône se calcule avec la base et la hauteur.",
        cible="C'est quoi la limite ?",
    )
    assert coherence.check(out, _state(), "c'est quoi la limite ?").startswith("réponse à côté")
    good = _out(dit="La limite est la valeur vers laquelle va le taux quand h devient petit.")
    assert coherence.check(good, _state(), "c'est quoi la limite ?") == ""
    # a short answer is never judged beside; « je comprends pas »: what was just said
    assert coherence.check(_out(dit="Parce qu'il s'élargit."), _state(), "pourquoi ?") == ""
    lost = _out(
        dit="Les sinus et cosinus oscillent toujours régulièrement.", intentions=["incomprehension"]
    )
    assert coherence.beside(lost, _state(), "je comprends pas")
    back = _out(
        dit="Quand h tend vers 0, la sécante devient la tangente.", intentions=["incomprehension"]
    )
    assert coherence.beside(back, _state(), "je comprends pas") == ""


def test_beside_is_asked_again_and_kept_if_the_second_attempt_fails() -> None:
    bad = json.dumps(
        {
            **banc._d("Les suites géométriques ont une raison constante multipliée."),
            "cible": "x au carré ?",
        }
    )
    llm = ScriptedLLM(replies=[bad])  # the second call fails (no reply)
    state = _state()
    found = asyncio.run(
        decide(
            "ça donne quoi pour x au carré ?",
            statement=banc.STATEMENT,
            plan=banc.PLAN,
            step_title=state.titre,
            sentence="",
            spec=SPEC,
            llm=llm,
            state=state,
        )
    )
    # a heuristic never stops the lesson: the first decision is kept, its refusal logged
    assert (
        found.ok
        and found.failed is not None
        and found.failed.cause.startswith("contrat: réponse à côté")
    )
    assert "Ta décision précédente a été refusée" in llm.requests[1].messages[-1].content


# --- (2) announced, not done; the resume point ---------------------------------------------------


@pytest.mark.parametrize(
    ("fields", "cause"),
    [
        ({"dit": "J'efface la courbe."}, "effacement annoncé"),
        ({"dit": "Je te l'écris tout de suite."}, "écriture annoncée"),
        ({"dit": "Je te montre la formule."}, "élément montré"),
        ({"dit": "Regarde ici.", "montrer": ["s9"]}, "montrer un élément absent"),
        ({"dit": "Je reviens à l'étape 1."}, "retour annoncé à l'étape 1"),
        ({"dit": "Oui.", "transition": "On reprend l'étape 3."}, "à l'étape 3"),
        ({"dit": "Oui.", "transition": "On passe à l'étape suivante."}, "étape suivante"),
        ({"dit": "On le verra à l'étape 9."}, "étape 9 absente"),
    ],
)
def test_each_announcement_is_carried(fields, cause) -> None:
    assert cause in coherence.check(_out(**fields), _state(), "")


def test_announcements_carried_are_kept() -> None:
    st = _state()
    assert (
        coherence.check(
            _out(dit="J'efface la courbe.", geste="effacer", effacer=["s1_fig"]), st, ""
        )
        == ""
    )
    assert coherence.check(_out(dit="Je te l'écris.", forme="tableau", ecrire="x"), st, "") == ""
    assert coherence.check(_out(dit="Je te montre la formule.", montrer=["s1_t"]), st, "") == ""
    assert coherence.check(_out(dit="Je reviens à l'étape 1."), st, "", back=1) == ""
    assert coherence.check(_out(dit="Oui.", transition="On reprend l'étape 2."), st, "") == ""
    assert (
        coherence.check(
            _out(dit="Oui.", transition="On passe à l'étape suivante.", inutile=True), st, ""
        )
        == ""
    )
    # « comme c'est écrit au tableau » with nothing written
    empty = _state(tableau=[], fini="")
    assert "renvoi au tableau" in coherence.check(
        _out(dit="Comme c'est écrit au tableau, oui."), empty, ""
    )


def test_verdict_words_and_repetition() -> None:
    st = _state(verdict="faux", question=banc.QUESTION)
    assert "fausse dite juste" in coherence.check(
        _out(dit="Bravo !", intentions=["reponse_eleve"], verdict="faux"), st, "8"
    )
    ok = _state(verdict="juste", question=banc.QUESTION)
    assert "juste dite fausse" in coherence.check(
        _out(dit="Non, refais.", intentions=["reponse_eleve"], verdict="juste"), ok, "4"
    )
    said = "On divise la différence des hauteurs par l'écart h pour obtenir une pente."
    st = _state(echanges=[Turn(eleve="pourquoi on divise ?", tuteur=said)])
    assert coherence.check(
        _out(dit=said, intentions=["incomprehension"]), st, "toujours pas"
    ).startswith("redit")
    assert (
        coherence.check(_out(dit=said, intentions=["incomprehension"]), st, "tu peux répéter ?")
        == ""
    )


def test_the_first_sentence_is_not_streamed_when_a_check_could_refuse_it() -> None:
    st = _state(verdict="faux")
    assert not coherence.early_ok("Bravo, c'est ça.", st)
    assert not coherence.early_ok("J'efface la courbe.", _state())
    assert not coherence.early_ok("On reprend à l'étape 3.", _state())
    assert coherence.early_ok("Le taux est une pente.", _state())


# --- (a) what the decision sees ------------------------------------------------------------------


def test_the_state_gives_the_answers_to_the_step_question_and_an_empty_board() -> None:
    state = present(
        plan=[("s1", "Un"), ("s2", "Deux")],
        after="s2",
        shown=None,
        board=[],
        events=[],
        attempts=[],
        answers=[
            {"step": "s2", "text": "8", "verdict": "faux"},
            {"step": "s1", "text": "3", "verdict": "juste"},
        ],
    )
    text = render(state)
    assert "« 8 » : faux" in text and "« 3 »" not in text
    assert "Tableau : rien n'y est écrit" in text
    full = render(_state())
    assert "rien n'y est écrit" not in full


def test_the_prompt_asks_for_the_exact_question_first() -> None:
    from app.generation.judge import INTERVENE_SYSTEM

    assert "`cible`" in INTERVENE_SYSTEM and "COHÉRENCE" in INTERVENE_SYSTEM
    assert '"cible": "..."' in INTERVENE_SYSTEM


def test_the_route_keeps_the_answers_and_the_times(client) -> None:  # noqa: F811
    sid = start(client)
    for after in ("s1", "s2"):
        client.post(f"/generation/fil/{sid}/suite", json={"after": after})
    client.post(f"/generation/fil/{sid}/reponse", json={"step": "s3", "text": "b"})
    from app.routes.generation import _FIL  # noqa: PLC0415

    session = _FIL[sid][0]
    assert session.answers and session.answers[-1]["step"] == "s3"
    url = f"/generation/fil/{sid}/intervention/flux"
    body = {"after": "s1", "text": "Pourquoi on garde ça en tête ?", "tour": 4}
    with client.stream("POST", url, json=body) as res:
        "".join(res.iter_text())
    times = {
        "tour": 4,
        "texte_final": 600,
        "decision": 1900,
        "premiere_phrase": 1300,
        "reprise": 4200,
    }
    assert client.post(f"/generation/fil/{sid}/intervention/temps", json=times).status_code == 204
    cost = client.get(f"/generation/fil/{sid}/cout").json()
    entry = cost["interventions"][-1]
    assert entry["tour"] == 4 and entry["temps"]["premiere_phrase"] == 1300
    assert entry["debut_s"] >= 0 and "repris" in entry
