"""B3: « Mon examen » becomes a course. Its plan in chapters and notions (those of the short
call, else one chapter), changed by the student (rename, move, remove, add a notion by a
sentence: no model), the progress of each notion and the next one proposed, the small exercise
after a notion seen; kept with the account as long as the text of its course (both prolonged
while used), its account's only, exported, erased with it, purged. No paid call: simulated or
scripted models, fake Google, SQLite per test."""

from datetime import timedelta

import pytest
from sqlalchemy import select

from app.accounts.models import CourseSpace, CourseText, aware, now
from app.entree import espace, kept, store
from app.entree.exam import SIMULATED_CHAPTERS, SIMULATED_COURSE, course_notions
from app.entree.files import Document, Page
from app.routes import comptes
from tests.test_b0b_temps import _clear, client, env, google, me, run  # noqa: F401 - fixtures
from tests.test_e1_mon_examen import _reader
from tests.test_v1_validations import _course


@pytest.fixture(autouse=True)
def chapter_call(monkeypatch):
    """The short call of a chapter (no course), scripted: the simulated chapter each time."""
    import json

    import app.routes.examen as exam_route
    from app.entree.exam import SIMULATED_CHAPTER

    answer = json.dumps(SIMULATED_CHAPTER, ensure_ascii=False)
    monkeypatch.setattr(exam_route, "notions_reader", lambda *a, **k: _reader(answer)[0])


# --- 1. the plan ----------------------------------------------------------------------------------


def test_the_chapters_of_the_short_call_group_the_notions() -> None:
    notions = ["Bagging", "Forêts aléatoires", "Boosting", "Gradient boosting"]
    raw = [
        {"titre": "Moyenner", "notions": ["bagging", "Forêts aléatoires", "Inconnue"]},
        {"titre": "", "notions": ["Boosting"]},  # no title: left out
        "pas un chapitre",
        {"titre": "Corriger", "notions": ["Boosting", "Bagging"]},  # Bagging already placed
    ]
    chapters = espace.chapters_of(raw, notions, "Le cours")
    # a notion forgotten by the call joins the chapter of the notion before it
    assert chapters == [
        ("Moyenner", ["Bagging", "Forêts aléatoires"]),
        ("Corriger", ["Boosting", "Gradient boosting"]),
    ]
    assert espace.chapters_of([], notions, "Machine learning") == [("Machine learning", notions)]
    assert espace.chapters_of("x", ["A"], "") == [("Le cours", ["A"])]


async def test_the_short_call_names_the_chapters() -> None:
    import json

    pages = [f"{n}\nSome words about {n}." for n in ("Bagging", "Random forests", "Boosting")] * 2
    doc = Document("pdf", [Page(i + 1, text=t) for i, t in enumerate(pages)], len(pages))
    answer = json.dumps(
        {
            "titre": "Méthodes d'ensemble",
            "chapitres": SIMULATED_CHAPTERS,
            "notions": SIMULATED_COURSE,
        },
        ensure_ascii=False,
    )
    reader, llm = _reader(answer)
    found = await course_notions(doc, reader)
    assert found.path == "modèle" and "chapitres" in llm.requests[0].system
    plan = espace.new_plan(espace.chapters_of(found.chapters, found.notions, "x"))
    assert [c.titre for c in plan.chapitres] == ["Moyenner des modèles", "Corriger pas à pas"]
    assert [[n.titre for n in c.notions] for c in plan.chapitres] == [
        SIMULATED_COURSE[:2],
        SIMULATED_COURSE[2:],
    ]


@pytest.mark.parametrize(
    "sentence, name",
    [
        ("ajoute la notion sur les intervalles de confiance", "Les intervalles de confiance"),
        ("Il manque le théorème de Bayes.", "Le théorème de Bayes"),
        ("peux-tu ajouter une notion sur la loi normale ?", "La loi normale ?"),
        ("  la régression   logistique ", "La régression logistique"),
        ("ajoute", "Ajoute"),
        ("...", ""),
    ],
)
def test_a_notion_is_added_by_a_sentence(sentence: str, name: str) -> None:
    assert espace.notion_from(sentence) == name


def _plan() -> espace.Plan:
    return espace.new_plan([("Chapitre A", ["A1", "A2"]), ("Chapitre B", ["B1"])])


def _titles(plan: espace.Plan) -> list[tuple[str, list[str]]]:
    return [(c.titre, [n.titre for n in c.notions]) for c in plan.chapitres]


def test_the_plan_is_renamed_moved_removed_and_added_to() -> None:
    plan = _plan()
    assert [c.id for c in plan.chapitres] == ["c1", "c4"]
    assert [n.id for n in plan.notions()] == ["n2", "n3", "n5"]
    change = espace.Change
    out = espace.apply(plan, change(op="renommer", cible="n2", titre="  Première  notion "))
    assert _titles(out)[0] == ("Chapitre A", ["Première notion", "A2"])
    assert _titles(plan)[0][1][0] == "A1"  # a copy: the plan given is never changed
    out = espace.apply(out, change(op="renommer", cible="c4", titre="Deuxième partie"))
    out = espace.apply(out, change(op="deplacer", cible="n3", chapitre="c4", position=0))
    assert _titles(out) == [("Chapitre A", ["Première notion"]), ("Deuxième partie", ["A2", "B1"])]
    out = espace.apply(out, change(op="deplacer", cible="n5", position=0))  # in its chapter
    assert _titles(out)[1][1] == ["B1", "A2"]
    out = espace.apply(out, change(op="deplacer", cible="c4", position=0))  # a chapter
    assert [c.id for c in out.chapitres] == ["c4", "c1"]
    out = espace.apply(out, change(op="ajouter", phrase="ajoute la loi normale", chapitre="c1"))
    assert _titles(out)[1] == ("Chapitre A", ["Première notion", "La loi normale"])
    assert out.notions()[-1].id == "n6"  # never an id given before
    out = espace.apply(out, change(op="ajouter", phrase="Bayes"))  # the last chapter
    assert _titles(out)[1][1][-1] == "Bayes"
    out = espace.apply(out, change(op="chapitre", titre="Révisions"))
    assert _titles(out)[-1] == ("Révisions", [])
    out = espace.apply(out, change(op="retirer", cible="c4"))  # a chapter and its notions
    assert [n.titre for n in out.notions()] == ["Première notion", "La loi normale", "Bayes"]
    out = espace.apply(out, change(op="retirer", cible="n2"))
    assert [n.titre for n in out.notions()] == ["La loi normale", "Bayes"]


@pytest.mark.parametrize(
    "change, message",
    [
        ({"op": "renommer", "cible": "n2", "titre": "  "}, "Donne-lui un nom."),
        ({"op": "renommer", "cible": "n99", "titre": "X"}, "n'existe plus"),
        ({"op": "ajouter", "phrase": "..."}, "en une phrase"),
        ({"op": "deplacer", "cible": "n2", "chapitre": "n3"}, "n'existe plus"),
        ({"op": "chapitre", "titre": ""}, "Donne un nom au chapitre."),
    ],
)
def test_a_change_that_cannot_be_made_is_said(change: dict, message: str) -> None:
    with pytest.raises(espace.PlanError, match=message):
        espace.apply(_plan(), espace.Change(**change))


def test_the_last_notion_stays_and_the_plan_has_a_ceiling() -> None:
    plan = espace.new_plan([("A", ["Seule"])])
    with pytest.raises(espace.PlanError, match="au moins une notion"):
        espace.apply(plan, espace.Change(op="retirer", cible="n2"))
    with pytest.raises(espace.PlanError, match="au moins une notion"):
        espace.apply(plan, espace.Change(op="retirer", cible="c1"))
    full = espace.new_plan([("A", [f"N{i}" for i in range(40)])])
    assert len(full.notions()) == espace.NOTIONS_MAX
    with pytest.raises(espace.PlanError, match="déjà"):
        espace.apply(full, espace.Change(op="ajouter", phrase="Une de plus"))


# --- 2. the progress ------------------------------------------------------------------------------


def test_progress_next_notion_and_the_exercise_after_a_notion_seen() -> None:
    plan = _plan()
    assert espace.next_notion(plan).id == "n2"  # nothing opened: the first
    plan = espace.mark(plan, "n3", "e", "lecon1")
    assert espace.next_notion(plan).id == "n3"  # in progress first (« Reprendre »)
    t0 = now()
    plan = espace.mark(plan, "n3", "v", "", t0)
    assert espace.next_notion(plan).id == "n5"  # after the last seen
    plan = espace.mark(plan, "n3", "e", "lecon2")  # a notion seen stays seen
    assert plan.notions()[1].etat == "v" and plan.notions()[1].session == "lecon2"
    assert espace.exercise_of(plan).id == "n3"
    plan = espace.mark(plan, "n2", "v", "lecon3", t0 + timedelta(minutes=5))
    assert espace.exercise_of(plan).id == "n2"  # the latest seen first
    plan = espace.exercise_done(plan, "n2")
    assert espace.exercise_of(plan).id == "n3"
    plan = espace.exercise_done(plan, "n3")
    assert espace.exercise_of(plan) is None
    plan = espace.mark(plan, "blanc", "e", "lecon4")
    shown = espace.public("x1", "T", None, plan, t0)
    assert shown["vues"] == 2 and shown["total"] == 3 and shown["suivante"] == "n5"
    assert [(c["vues"], c["total"]) for c in shown["chapitres"]] == [(2, 2), (0, 1)]
    assert shown["blanc"] == {"etat": "e", "session": "lecon4"}
    plan = espace.mark(plan, "n5", "v")
    assert espace.next_notion(plan) is None  # all seen: the mock exam is proposed
    with pytest.raises(espace.PlanError):
        espace.mark(plan, "n99", "v")


def test_a_page_made_before_b3_is_one_chapter_with_its_states() -> None:
    plan = espace.from_flat("Dérivées", ["A", "B", "C"], list("ve-e"), ["s1", "s2", "", "s4"])
    assert _titles(plan) == [("Dérivées", ["A", "B", "C"])]
    assert [(n.etat, n.session) for n in plan.notions()] == [("v", "s1"), ("e", "s2"), ("-", "")]
    assert plan.blanc.etat == "e" and plan.blanc.session == "s4"
    assert espace.exercise_of(plan) is None  # seen before B3: no exercise afterwards


# --- 3. the routes, kept with the account -----------------------------------------------------


def _space(c, demande: str = "mon examen de maths sur les dérivées") -> dict:
    res = c.post("/examen", json={"demande": demande})
    assert res.status_code == 200, res.text
    return res.json()


def _rows(c) -> list[CourseSpace]:
    async def go(db):
        return list((await db.scalars(select(CourseSpace))).all())

    return run(c, go)


def test_a_course_is_kept_with_its_plan_changed_and_its_progress(client) -> None:  # noqa: F811
    google(client)
    page = _space(client)
    assert page["id"].startswith("x") and page["titre"] == "Maths sur les dérivées"
    assert len(page["chapitres"]) == 1 and page["total"] == 5 and page["vues"] == 0
    assert page["notions"] == [n["titre"] for n in page["chapitres"][0]["notions"]]  # E1 too
    first, second = (n["id"] for n in page["chapitres"][0]["notions"][:2])
    assert page["suivante"] == first
    sid = page["id"]
    rows = _rows(client)
    assert len(rows) == 1 and rows[0].student_id == me(client).id
    assert aware(rows[0].expires_at) - aware(rows[0].updated_at) == timedelta(days=30)
    # rename, move, remove, add (no model)
    url = f"/examen/{sid}/plan"
    out = client.post(url, json={"op": "renommer", "cible": first, "titre": "Le nombre dérivé"})
    assert out.status_code == 200, out.text
    out = client.post(url, json={"op": "deplacer", "cible": second, "position": 0}).json()
    assert [n["titre"] for n in out["chapitres"][0]["notions"][:2]] == [
        "Fonction dérivée",
        "Le nombre dérivé",
    ]
    out = client.post(url, json={"op": "ajouter", "phrase": "il manque la tangente"}).json()
    assert out["chapitres"][0]["notions"][-1]["titre"] == "La tangente" and out["total"] == 6
    out = client.post(url, json={"op": "retirer", "cible": first}).json()
    assert out["total"] == 5
    bad = client.post(url, json={"op": "renommer", "cible": first, "titre": "x"})
    assert bad.status_code == 422 and "n'existe plus" in bad.json()["detail"]["message"]
    # progress: in progress, then seen; the exercise proposed once
    out = client.post(f"/examen/{sid}/etat", json={"notion": second, "etat": "e", "session": "l1"})
    assert out.json()["suivante"] == second
    out = client.post(f"/examen/{sid}/etat", json={"notion": second, "etat": "v"}).json()
    assert out["vues"] == 1 and out["exercice"] == second
    out = client.post(f"/examen/{sid}/exercice", json={"notion": second}).json()
    assert out["exercice"] is None
    # read again: the same plan; listed for the home page
    got = client.get(f"/examen/{sid}").json()
    assert got["chapitres"] == out["chapitres"] and got["vues"] == 1
    listed = client.get("/examen/cours").json()["cours"]
    assert [c["id"] for c in listed] == [sid]
    # the export of the account has it
    export = client.get("/compte/export")
    assert export.status_code == 200, export.text
    assert export.json()["cours"][0]["titre"] == "Maths sur les dérivées"
    assert export.json()["cours"][0]["chapitres"][0]["notions"][0]["etat"] == "v"


def test_a_course_is_its_account_s_only(client, monkeypatch) -> None:  # noqa: F811
    google(client)
    sid = _space(client)["id"]
    client.cookies.clear()
    client.get("/auth/moi")
    monkeypatch.setenv("GOOGLE_FAKE_EMAIL", "autre@exemple.fr")
    _clear()
    comptes._OWNERS.clear()
    google(client)
    assert client.get(f"/examen/{sid}").status_code == 404
    assert (
        client.post(f"/examen/{sid}/plan", json={"op": "ajouter", "phrase": "X"}).status_code == 404
    )
    assert client.post(f"/examen/{sid}/etat", json={"notion": "n2", "etat": "v"}).status_code == 404
    assert client.get("/examen/cours").json()["cours"] == []
    # an import under its id never takes it
    body = {"id": sid, "titre": "T", "notions": ["A"]}
    assert client.post("/examen/importer", json=body).status_code == 404


def test_a_page_made_before_b3_is_imported_once(client) -> None:  # noqa: F811
    google(client)
    body = {
        "id": "x0123456789a",
        "titre": "Dérivées",
        "notions": ["A", "B"],
        "etats": "e-v",
        "sessions": ["s1", "", "s3"],
    }
    out = client.post("/examen/importer", json=body)
    assert out.status_code == 200, out.text
    page = out.json()
    assert page["total"] == 2 and page["chapitres"][0]["notions"][0]["etat"] == "e"
    assert page["blanc"] == {"etat": "v", "session": "s3"}
    again = client.post("/examen/importer", json={**body, "notions": ["Autre"]}).json()
    assert again["chapitres"] == page["chapitres"]  # already kept: as it is
    assert client.post("/examen/importer", json={**body, "id": "../x"}).status_code == 422


def test_using_the_course_prolongs_its_text_and_the_unused_are_purged(client) -> None:  # noqa: F811
    google(client)
    student = me(client)
    up = _course(f"s:{student.id}")
    assert client.portal.call(kept.keep, up) is True

    async def age(db):  # both made 25 days ago
        old = now() - timedelta(days=25)
        for row in (await db.scalars(select(CourseText))).all():
            row.created_at, row.expires_at = old, old + timedelta(days=30)

    run(client, age)
    space = espace.Space(
        id="x00000000001",
        owner=f"s:{student.id}",
        lecture=up.id,
        title="Cours",
        plan=espace.new_plan([("Cours", ["Bagging", "Boosting"])]),
        created_at=now(),
        updated_at=now(),
    )
    client.portal.call(espace.save, space)
    store.drop(up.id)

    async def course(db):
        return await db.get(CourseText, up.id)

    text = run(client, course)
    assert aware(text.expires_at) > now() + timedelta(days=29)  # prolonged with its course
    # opened 31 days after its last use: gone (and purged by the daily task)
    later = now() + timedelta(days=31)
    assert client.portal.call(espace.get, space.id, space.owner, later) is None

    async def purge(db):
        return await espace.purge(db, later)

    assert run(client, purge) == 1 and _rows(client) == []


def test_erasing_the_account_erases_its_courses(client) -> None:  # noqa: F811
    from app.accounts import service

    google(client)
    _space(client)
    student = me(client)

    async def erase(db):
        await service.erase(db, await db.get(type(student), student.id))

    run(client, erase)
    assert _rows(client) == []


def test_without_a_database_the_course_is_kept_in_the_process(monkeypatch) -> None:
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "fake")
    get_settings.cache_clear()
    espace.forget_memory()
    with TestClient(app) as c:
        page = c.post("/examen", json={"demande": "mon examen sur les dérivées"}).json()
        sid = page["id"]
        added = c.post(f"/examen/{sid}/plan", json={"op": "ajouter", "phrase": "La tangente"})
        assert added.status_code == 200 and added.json()["total"] == page["total"] + 1
        assert c.get(f"/examen/{sid}").json()["total"] == page["total"] + 1
        assert c.get("/examen/nope").status_code == 404
    espace.forget_memory()
    get_settings.cache_clear()


def test_migration_0020_creates_the_courses(tmp_path, monkeypatch) -> None:
    import sqlite3
    from pathlib import Path

    from alembic import command
    from alembic.config import Config

    path = tmp_path / "m.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    _clear()
    config = Config()
    config.set_main_option("script_location", "migrations")
    command.upgrade(config, "0020")
    with sqlite3.connect(path) as db:
        columns = {r[1] for r in db.execute("PRAGMA table_info(course_spaces)")}
    assert {"id", "student_id", "lecture", "plan", "updated_at", "expires_at"} <= columns
    command.downgrade(config, "0019")
    _clear()
