"""Q1: the trace of each oral intervention and the 4 stages of a miss."""

import logging

from app.generation import traces
from app.generation.traces import TraceBody, build, classify, word_error_rate
from tests.test_judge import client, start  # noqa: F401 - fixture

PLAN = ["s1", "s2", "s3", "s4"]


def _t(moment: int = 0, **more) -> dict:
    body = TraceBody(**{k: v for k, v in more.items() if k in TraceBody.model_fields})
    joined = more.get("joined")
    t = build(body, joined, received_ms=moment, plan=PLAN)
    t["moment"] = moment
    return t


def _board(ids, etape="s2", temps=3.0):
    return {"ids": list(ids), "etape": etape, "temps": temps}


def test_word_error_rate() -> None:
    assert word_error_rate("Efface le tableau.", "efface le tableau") == 0
    assert word_error_rate("efface le tableau", "efface tableau") == 1 / 3
    assert word_error_rate("", "") == 0 and word_error_rate("", "x") == 1
    assert word_error_rate("un deux", "trois quatre cinq") == 1.5


def test_hearing_echo_and_a_final_far_from_the_provisional() -> None:
    done = classify(
        [
            _t(0, echo=True, transcription="la sécante devient la tangente"),
            _t(20_000, provisoire="efface le", transcription="est-ce que la face est plane"),
            _t(40_000, provisoire="efface le tableau", transcription="efface le tableau"),
        ]
    )
    assert "entendre" in done[0]["categories"]
    assert "entendre" in done[1]["categories"]
    assert done[2]["categories"] == {}


def test_understanding_asked_again_or_undone_within_10_s() -> None:
    wiped = {"chemin": "haiku", "decision": {"actes": [{"nom": "effacer_tout"}]}}
    undo = {"ordre": "remettre", "tour": 2}
    done = classify(
        [
            _t(0, joined={**wiped, "tour": 1}, tour=1),
            _t(6_000, joined=undo, tour=2),
            _t(30_000, joined={"chemin": "redemandee", "decision": {}}, tour=3),
            _t(60_000, joined={**wiped, "tour": 4}, tour=4),
            _t(75_000, joined={**undo, "tour": 5}, tour=5),  # 15 s later: not counted
        ]
    )
    assert "comprendre" in done[0]["categories"]
    assert "« remets » juste après une action" in done[1]["signaux"]
    assert "comprendre" in done[2]["categories"]
    assert "comprendre" not in done[3]["categories"]


def test_executing_the_board_after_against_the_json() -> None:
    wipe = {"chemin": "haiku", "decision": {"effacer_tout": True}}
    erase = {"chemin": "haiku", "decision": {"actes": [{"nom": "effacer", "cible": "fig"}]}}
    back = {"chemin": "haiku", "decision": {"revenir": 1}}
    done = classify(
        [
            _t(0, joined=wipe, avant=_board(["a", "b"]), apres=_board(["b", "c"])),
            _t(20_000, joined=wipe, avant=_board(["a", "b"]), apres=_board(["c"])),
            _t(40_000, joined=erase, avant=_board(["a", "fig"]), apres=_board(["a", "fig"])),
            _t(60_000, joined=back, avant=_board(["a"]), apres=_board([], etape="s2")),
            _t(80_000, joined=back, avant=_board(["a"]), apres=_board([], etape="s1")),
            _t(
                100_000,
                joined={"ordre": "effacer_schema"},
                avant=_board(["a"]),
                apres=_board(["a"]),
            ),
            _t(120_000, joined=wipe, avant=_board(["a"])),  # no board after: not told
        ]
    )
    stages = [set(t["categories"]) for t in done]
    assert stages == [{"executer"}, set(), {"executer"}, {"executer"}, set(), {"executer"}, set()]


def test_announcing_a_coherence_refusal_and_signals() -> None:
    joined = {
        "chemin": "redemandee",
        "decision": {},
        "controles": ["contrat: effacement annoncé sans élément effacé : porte-le…"],
    }
    done = classify(
        [
            _t(0, joined={"ordre": "effacer_tableau"}, nettoye="efface le tableau"),
            _t(3_000, joined=joined, nettoye="non pas tout"),
            _t(5_000, nettoye="non pas tout"),
        ]
    )
    assert "annoncer" in done[1]["categories"] and "comprendre" in done[1]["categories"]
    assert "« non » juste après une action" in done[1]["signaux"]
    assert "phrase répétée en moins de 10 s" in done[2]["signaux"]
    summary = traces.summary([_t(0, echo=True)])
    assert summary["rates"]["entendre"] == 1


def test_the_route_joins_the_trace_and_never_logs_the_words(client, caplog) -> None:  # noqa: F811
    sid = start(client)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    url = f"/generation/fil/{sid}/intervention/flux"
    secret = "Pourquoi la tangente touche la courbe ?"
    with client.stream("POST", url, json={"after": "s1", "text": secret, "tour": 3}) as res:
        "".join(res.iter_text())
    body = {
        "tour": 3,
        "transcription": secret,
        "nettoye": secret,
        "provisoire": "Pourquoi la tangente",
        "annonce": "La tangente touche la courbe en un point.",
        "avant": _board(["s1_t"], "s1"),
        "apres": _board(["s1_t"], "s1"),
        "temps": {"texte_final": 0, "decision": 900, "reprise": 3000},
    }
    with caplog.at_level(logging.INFO):
        res = client.post(f"/generation/fil/{sid}/intervention/trace", json=body)
    assert res.status_code == 204
    line = next(r.getMessage() for r in caplog.records if "trace:" in r.getMessage())
    assert "tangente" not in line and "chemin " in line
    # Q1: the student's words never in a journal (the cause « réponse à côté » quoted them)
    assert not any("tangente" in r.getMessage() for r in caplog.records if r.levelno >= 30)
    cost = client.get(f"/generation/fil/{sid}/cout").json()
    entry = cost["interventions"][-1]
    assert entry["chemin"] in traces.PATHS and "decision" in entry and "controles" in entry
    assert entry["trace"]["provisoire"] == "Pourquoi la tangente"
    assert entry["temps"]["decision"] == 900
    assert cost["traces"]["nombre"] == 1
    listed = client.get(f"/generation/fil/{sid}/traces").json()
    assert listed["traces"][0]["chemin"] == entry["chemin"]
    assert "categories" in listed["traces"][0]


def test_a_direct_order_trace_and_production(client, monkeypatch) -> None:  # noqa: F811
    sid = start(client)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    out = client.post(
        f"/generation/fil/{sid}/ordre",
        json={"texte": "efface le tableau", "after": "s1", "tour": 2},
    ).json()
    assert out["ordre"] == "effacer_tableau"
    body = {"tour": 2, "ordre": "effacer_tableau", "avant": _board(["x"]), "apres": _board(["x"])}
    assert client.post(f"/generation/fil/{sid}/intervention/trace", json=body).status_code == 204
    got = client.get(f"/generation/fil/{sid}/traces").json()["traces"][-1]
    assert got["chemin"] == "direct" and "executer" in got["categories"]
    from app.config import get_settings

    monkeypatch.setenv("ENV", "production")
    get_settings.cache_clear()
    try:
        assert client.get(f"/generation/fil/{sid}/traces").status_code == 404
    finally:
        monkeypatch.delenv("ENV")
        get_settings.cache_clear()
