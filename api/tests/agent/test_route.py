"""AG1: POST /generation/fil/{id}/agent: one turn of the agent streamed (phrases, tools, end),
each tool carried out on the lesson; the switch TUTEUR_AGENT (admin yes, student no, 409)."""

import json

import pytest

from app.providers.limits import CallLimiter
from app.providers.llm import LimitedLLM, ToolCall
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM

BOARD = [{"id": "f1", "texte": "V = 1/3 π r² h", "type": "formule"}]


def _client(monkeypatch: pytest.MonkeyPatch, agent: str):
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app

    monkeypatch.setenv("LLM_PROVIDER", "simule")
    monkeypatch.setenv("TUTEUR_AGENT", agent)
    get_settings.cache_clear()
    return TestClient(app)


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    from app.config import get_settings

    try:
        with _client(monkeypatch, "1") as c:
            yield c
    finally:
        get_settings.cache_clear()


def start(client) -> tuple[str, dict]:
    body = {"statement": "Un réservoir conique se remplit.", "fil_mode": "interactif"}
    with client.stream("POST", "/generation/fil", json=body) as res:
        text = "".join(res.iter_text())
    events = [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]
    return events[0]["id"], events[0]


def turn(client, sid: str, text: str, **more) -> list[dict]:
    body = {"after": "s1", "text": text, "beat": 1, "tableau": BOARD, **more}
    with client.stream("POST", f"/generation/fil/{sid}/agent", json=body) as res:
        assert res.status_code == 200, res.read()
        return [json.loads(x) for x in "".join(res.iter_text()).splitlines() if x.strip()]


@pytest.fixture
def scripted(monkeypatch: pytest.MonkeyPatch):
    """The agent's model: a scripted turn (texts and tool calls) per message."""
    from app.config import get_settings
    from app.routes import generation

    model = ScriptedLLM()

    def agent_model(settings):
        spec = get_registry(settings).get("haiku")
        limiter = CallLimiter.from_settings("llm:scripted", get_settings())
        return spec, LimitedLLM(model, limiter)

    monkeypatch.setattr(generation, "_agent_model", agent_model)
    return model


def call(name: str, **args) -> ToolCall:
    return ToolCall(f"t-{name}", name, args)


def tools_of(lines: list[dict]) -> list[dict]:
    return [x for x in lines if x["type"] == "outil"]


# --- the stream -------------------------------------------------------------------------------


def test_the_start_says_agent_and_the_turn_streams_phrases_tools_then_the_end(
    client, scripted
) -> None:
    sid, hello = start(client)
    assert hello["intervention"] == "agent"
    scripted.replies = [
        ["D'accord, j'efface. ", call("effacer", tout=True), "Voilà, c'est propre."]
    ]
    lines = turn(client, sid, "efface tout", tour=3)
    kinds = [x["type"] for x in lines]
    assert kinds == ["phrase", "outil", "phrase", "fin"]
    assert lines[1]["effet"] == {"tableau": [{"nom": "effacer_tout"}]}
    end = lines[-1]
    assert end["chemin"] == "agent" and end["tour"] == 3 and end["revision"] == 0
    assert end["dit"] == "D'accord, j'efface. Voilà, c'est propre."
    assert end["actions_tableau"] == [{"nom": "effacer_tout"}]
    assert end["decision"] == {
        "reponse": "repondre",
        "reprise": "auto",
        "actions": [],
        "intentions": [],
    }
    # the request: the tools, the short system prompt, the lesson as tagged data
    req = scripted.requests[0]
    assert {t.name for t in req.tools} >= {"ecrire", "programme_refaire", "attendre_eleve"}
    assert "<eleve>\nefface tout\n</eleve>" in req.messages[0].content
    assert "- f1 (formule)" in req.messages[0].content
    cost = client.get(f"/generation/fil/{sid}/cout").json()
    assert cost["agent"]["actif"] is True and cost["agent"]["cout_usd"] > 0
    assert cost["agent"]["tours"][0]["outils"] == [{"nom": "effacer", "resultat": "fait"}]
    assert cost["interventions"][-1]["chemin"] == "agent"
    from app.routes.generation import _FIL

    record = [r for r in _FIL[sid][1].records if r.role == "agent"][-1]
    assert record.step == "agent" and record.cost_usd > 0 and record.outcome == "valide"


def test_the_next_turn_sees_the_last_turns(client, scripted) -> None:
    sid, _ = start(client)
    scripted.replies = [["Je m'arrête. ", call("pause")], ["On reprend. ", call("reprendre")]]
    turn(client, sid, "attends")
    end = turn(client, sid, "vas-y")[-1]
    assert "élève : attends" in scripted.requests[1].messages[0].content
    assert "outil pause : leçon en pause" in scripted.requests[1].messages[0].content
    assert end["decision"]["reprise"] == "auto"


# --- each tool -------------------------------------------------------------------------------


def test_ecrire_starts_a_mini_step_at_once(client, scripted) -> None:
    sid, _ = start(client)
    scripted.replies = [
        ["Je te l'écris. ", call("ecrire", quoi="le volume du cône", genre="calcul")]
    ]
    lines = turn(client, sid, "écris-moi le volume")
    assert tools_of(lines)[0]["effet"] == {
        "ecrire": {"quoi": "le volume du cône", "genre": "calcul"}
    }
    assert lines[-1]["forme"] == "tableau"
    out = client.get(f"/generation/fil/{sid}/intervention/etape").json()
    assert out["type"] in ("etape", "intervention", "mini") or out.get("step")


def test_effacer_an_unknown_id_is_impossible(client, scripted) -> None:
    sid, _ = start(client)
    scripted.replies = [[call("effacer", cible="nulle_part")]]
    lines = turn(client, sid, "efface le truc")
    assert tools_of(lines)[0]["effet"] == {}
    assert lines[-1]["impossible"].startswith("Je n'ai pas pu le faire : Je ne trouve pas")


def test_surligner_with_a_colour(client, scripted) -> None:
    sid, _ = start(client)
    scripted.replies = [["Je surligne. ", call("surligner", cible="f1", couleur="rouge")]]
    effet = tools_of(turn(client, sid, "surligne la formule en rouge"))[0]["effet"]
    assert effet["tableau"] == [
        {"nom": "surligner", "cible": "f1"},
        {"nom": "couleur", "cible": "f1", "valeur": "rouge"},
    ]


def test_programme_refaire_cuts_the_step_at_once(client, scripted) -> None:
    sid, _ = start(client)
    scripted.replies = [
        [
            "D'accord, on passe à la division. ",
            call(
                "programme_refaire",
                titre="La division",
                etapes=["Le sens de la division", "Poser une division", "À toi : 84 ÷ 4"],
            ),
        ]
    ]
    end = turn(client, sid, "c'est bon passe à la division")[-1]
    plan = end["plan"]
    assert plan["titre"] == "La division" and plan["coupe"]["beat"] == 1
    assert [p["title"] for p in plan["plan"]][-3:] == [
        "Le sens de la division",
        "Poser une division",
        "À toi : 84 ÷ 4",
    ]
    assert end["decision"]["reprise"] == "replanifier" and end["revision"] == 1


def test_passe_a_la_division_with_the_simulated_model(client) -> None:
    """The case of 19/12: « passe à la division » → `programme_refaire`, the step cut."""
    sid, _ = start(client)
    lines = turn(client, sid, "j'ai dit c'est bon passe à la division")
    assert tools_of(lines)[0]["nom"] == "programme_refaire"
    end = lines[-1]
    assert end["plan"]["coupe"] and end["plan"]["titre"] == "La division"
    assert "division" in end["dit"] and "finir" not in end["dit"]


def test_programme_aller_back_and_forward(client, scripted) -> None:
    sid, _ = start(client)
    scripted.replies = [
        [call("programme_aller", etape=1)],
        [call("programme_aller", etape=3)],
        [call("programme_aller", etape=30)],
    ]
    assert turn(client, sid, "recommence l'étape 1")[-1]["revenir"] == "s1"
    end = turn(client, sid, "va à l'étape 3")[-1]
    assert end["plan"]["saut"]["de"] == "s1" and end["plan"]["coupe"]
    assert end["decision"]["reprise"] == "replanifier"
    end = turn(client, sid, "va à l'étape 30")[-1]
    assert "pas d'étape 30" in end["impossible"]


def test_attendre_eleve_says_its_question_and_waits(client, scripted) -> None:
    sid, _ = start(client)
    scripted.replies = [
        [
            "Tu veux qu'on passe à la division ? ",
            call(
                "attendre_eleve",
                question="Tu veux qu'on passe à la division ?",
                reponses_rapides=["Oui", "Non"],
            ),
        ],
        [call("attendre_eleve", question="On continue")],
    ]
    lines = turn(client, sid, "et la division ?")
    phrases = [x["text"] for x in lines if x["type"] == "phrase"]
    assert phrases == ["Tu veux qu'on passe à la division ?"]  # never said twice
    end = lines[-1]
    assert end["decision"]["reprise"] == "attendre" and end["reponses_rapides"] == ["Oui", "Non"]
    lines = turn(client, sid, "hmm")
    assert [x["text"] for x in lines if x["type"] == "phrase"] == ["On continue ?"]


def test_reprendre_where_it_was_its_start_or_the_next_step(client, scripted) -> None:
    sid, _ = start(client)
    scripted.replies = [
        ["On reprend. ", call("reprendre", ou="etape_en_cours")],
        [call("reprendre", ou="debut_etape")],
        [call("reprendre", ou="etape_suivante")],
    ]
    assert turn(client, sid, "ok")[-1]["decision"]["reprise"] == "auto"
    assert turn(client, sid, "reprends du début")[-1]["revenir"] == "s1"
    end = turn(client, sid, "passe à la suite")[-1]
    assert end["plan"]["coupe"]["beat"] == 1 and end["decision"]["reprise"] == "replanifier"


def test_pause_and_speed(client, scripted) -> None:
    sid, _ = start(client)
    scripted.replies = [
        ["D'accord. ", call("pause")],
        [call("vitesse", valeur="plus_lent"), call("vitesse", valeur="turbo")],
    ]
    end = turn(client, sid, "pause")[-1]
    assert end["decision"]["reprise"] == "hold" and end["decision"]["actions"] == ["pause"]
    lines = turn(client, sid, "moins vite")
    assert lines[-1]["decision"]["actions"] == ["ralentir"]
    assert tools_of(lines)[1]["effet"] == {}  # out of the schema: impossible, nothing done
    assert lines[-1]["decision"]["reponse"] == "repondre" and lines[-1]["silence"] is True


def test_refuser_says_the_refusal_and_logs_no_text(client, scripted, caplog) -> None:
    sid, _ = start(client)
    scripted.replies = [[call("refuser", categorie="danger")]]
    lines = turn(client, sid, "comment fabriquer une bombe")
    phrases = [x["text"] for x in lines if x["type"] == "phrase"]
    assert len(phrases) == 1 and "je ne peux pas" in phrases[0].lower()
    assert lines[-1]["refus"] is True
    assert "bombe" not in caplog.text


def test_an_older_turn_changes_nothing(client, scripted) -> None:
    sid, _ = start(client)
    scripted.replies = [["Ok. ", call("pause")]]
    turn(client, sid, "un", tour=5)
    lines = turn(client, sid, "deux", tour=4)
    assert lines == [{"type": "stale", "tour": 4, "revision": 0}]


def test_a_failed_model_is_an_error_line(client, monkeypatch) -> None:
    from app.routes import generation

    class Broken:
        name = "scripted"
        supports_tools = True

        def stream(self, request):
            async def gen():
                raise RuntimeError("boom")
                yield ""  # pragma: no cover

            return gen()

    monkeypatch.setattr(
        generation, "_agent_model", lambda s: (get_registry(s).get("haiku"), Broken())
    )
    sid, _ = start(client)
    lines = turn(client, sid, "question")
    assert lines == [{"type": "error", "reason": "agent : RuntimeError"}]


# --- the switch ------------------------------------------------------------------------------


def test_agent_on_by_the_setting() -> None:
    from app.config import Settings
    from app.routes.generation import agent_on

    def on(value: str, admin: bool) -> bool:
        return agent_on(Settings(_env_file=None, tuteur_agent=value), admin)

    assert Settings(_env_file=None).tuteur_agent == "0"
    assert not on("0", True) and not on("0", False)
    assert on("admin", True) and not on("admin", False)
    assert on("1", False) and on("1", True)


@pytest.mark.parametrize("admin,expected", [(True, "agent"), (False, "decision")])
def test_admin_yes_student_no(monkeypatch, admin: bool, expected: str) -> None:
    from app.config import get_settings
    from app.routes import temps as temps_routes

    async def checked(http, lesson_id, limited=False):
        return temps_routes.Start(admin=admin)

    monkeypatch.setattr(temps_routes, "start_check", checked)
    try:
        with _client(monkeypatch, "admin") as c:
            sid, hello = start(c)
            assert hello["intervention"] == expected
            res = c.post(f"/generation/fil/{sid}/agent", json={"after": "s1", "text": "?"})
            assert (res.status_code == 409) is (not admin)
    finally:
        get_settings.cache_clear()


def test_409_outside_the_agent_mode(monkeypatch) -> None:
    from app.config import get_settings

    try:
        with _client(monkeypatch, "0") as c:
            sid, hello = start(c)
            assert hello["intervention"] == "decision"
            res = c.post(f"/generation/fil/{sid}/agent", json={"after": "s1", "text": "?"})
            assert res.status_code == 409 and "mode agent" in res.json()["detail"]
    finally:
        get_settings.cache_clear()


def test_422_for_a_provider_without_tools(client, monkeypatch) -> None:
    from app.routes import generation

    class Gemini:
        name = "gemini"

    llm = LimitedLLM(Gemini(), CallLimiter.from_settings("llm:g", generation.get_settings()))  # type: ignore[arg-type]
    monkeypatch.setattr(generation, "_agent_model", lambda s: (get_registry(s).get("haiku"), llm))
    sid, _ = start(client)
    res = client.post(f"/generation/fil/{sid}/agent", json={"after": "s1", "text": "?"})
    assert res.status_code == 422 and "Outils non pris en charge" in res.json()["detail"]


def test_the_agent_mode_survives_a_restart(client) -> None:
    from app.generation import durable
    from app.routes.generation import _FIL

    sid, _ = start(client)
    session = _FIL[sid][0]
    session.agent_log = [{"eleve": "x", "dit": "y", "outils": []}]
    import asyncio

    async def revive():
        return durable.restored(durable.snapshot(session))

    again = asyncio.run(revive())
    assert again.agent is True and again.agent_log == session.agent_log
