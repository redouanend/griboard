"""V1 (DECISIONS 10/12 17 h 50): the validations of 10/12 and the free accounts.

1. Lesson: a sentence that cites an element left out (R5) is cut by the code; a label that
   names something else than its library symbol is repaired (a plain box, else left out).
2. « Mon examen » and courses: the text extracted from a course is kept 30 days on the account
   (never the file), taken again after the hour in memory, erased with the account, purged.
3. Free accounts: no minutes for a disposable address, COMPTES_PAR_IP_JOUR new free accounts
   per IP address and per day, a global cap of magic links with an alert at 80 %.

No paid call: scripted or simulated models, fake e-mails and Google, SQLite per test.
"""

import copy
from datetime import timedelta

from sqlalchemy import select

from app.accounts import service
from app.accounts.models import CourseText, Student, now
from app.entree import kept, store
from app.entree.files import Document, Page
from app.routes import comptes
from app.scenario import validate as validate_mod
from app.scenario.check import validate_header
from app.scenario.drop import keep_without, leave_out, trim_says
from app.scenario.validate import validate_step
from tests.test_b0b_temps import _clear, client, env, google, me, run  # noqa: F401 - fixtures
from tests.test_r3_symboles_notions import _lesson
from tests.test_r5_mise_en_page import INVALID, context, with_schema

# --- 1a. a sentence that cites an element left out is cut ----------------------------------------


def _step(*beats: dict) -> dict:
    return {"id": "s2", "kind": "explain", "beats": list(beats)}


def _draw(el: dict) -> dict:
    return {"do": "draw", "el": el}


ARROW = {"type": "arrow", "id": "a1", "x1": 0, "y1": 0, "x2": 50, "y2": 0}
LINE = {"type": "line", "id": "d1", "x1": 0, "y1": 10, "x2": 50, "y2": 10}
LABEL = {"type": "text", "id": "l1", "text": "vitesse du train", "at": {"near": "a1"}}


def test_the_sentence_that_names_the_drawing_left_out_is_cut() -> None:
    step = _step(
        {"say": "Je trace la flèche. La vitesse est constante.", "do": [_draw(ARROW)]},
        {"say": "Regarde bien cette flèche : elle va à droite. Retiens la formule.", "do": []},
    )
    said: list[str] = []
    gone = leave_out(step, {"a1"}, said)
    assert gone == ["a1"]
    assert step["beats"][0]["say"] == "La vitesse est constante."
    assert step["beats"][1]["say"] == "Retiens la formule."
    assert said == ["Je trace la flèche.", "Regarde bien cette flèche : elle va à droite."]


def test_a_kind_still_drawn_or_an_untouched_beat_keeps_its_words() -> None:
    other = {**ARROW, "id": "a2"}
    step = _step(
        {"say": "Voici les deux flèches. Ici, la première.", "do": [_draw(ARROW), _draw(other)]},
        {"say": "Regarde le tableau : c'est la conclusion.", "do": []},
    )
    said: list[str] = []
    leave_out(step, {"a1"}, said)
    # another arrow stays: « flèches » may be it; the beat that drew a1 loses its pointing
    assert step["beats"][0]["say"] == "Voici les deux flèches."
    assert step["beats"][1]["say"] == "Regarde le tableau : c'est la conclusion."
    assert said == ["Ici, la première."]


def test_the_words_of_a_label_left_out_and_never_an_empty_beat() -> None:
    step = _step(
        {"say": "La vitesse du train est notée en haut.", "do": [_draw(ARROW), _draw(LABEL)]},
        {"say": "On compare avec la vitesse du train. Puis on conclut.", "do": [_draw(LINE)]},
    )
    said: list[str] = []
    gone = leave_out(step, {"a1"}, said)
    assert set(gone) == {"a1", "l1"}  # the label hangs on the arrow
    assert step["beats"][0]["say"] == "La vitesse du train est notée en haut."  # kept: alone
    assert step["beats"][1]["say"] == "Puis on conclut."


def test_common_phrases_are_not_drawings() -> None:
    removed = {"p1": {"type": "point", "id": "p1"}, "c1": {"type": "rect", "id": "c1"}}
    step = _step(
        {"say": "Du point de vue du cours, x au carré compte. Dans le cadre du TD.", "do": []}
    )
    assert trim_says(step, removed, []) == []


def test_the_last_resort_tells_the_sentences_cut() -> None:
    header, previous = context()
    step = copy.deepcopy(INVALID)
    step["beats"][-1]["say"] = "Voici le schéma. Regarde la figure."
    report = validate_step(step, header, previous)
    assert not report.ok
    kept_step = keep_without(step, header, previous, report)
    assert kept_step is not None and kept_step.figures
    assert "Regarde la figure." in kept_step.said
    assert any(line.startswith("sentence cut:") for line in kept_step.lines())
    assert kept_step.report.step is not None


# --- 1b. a label that names something else than its symbol is repaired --------------------------


def test_a_symbol_used_by_image_becomes_a_plain_box_with_its_label() -> None:
    raw = _lesson("K plus proches voisins")
    header = validate_header(raw["header"])
    report = validate_step(raw["steps"][0], header, [])
    assert report.ok, report.errors
    assert not [w for w in report.warnings if "symbol_label" in w]
    dumped = report.step.model_dump(mode="json", by_alias=True, exclude_none=True)
    groups = [a["el"] for b in dumped["beats"] for a in b["do"] if a["el"].get("id") == "usb"]
    assert groups and "sym" not in groups[0]
    assert [i["type"] for i in groups[0]["items"]] == ["rect"]
    assert any(a["el"].get("id") == "usb_l" for b in dumped["beats"] for a in b["do"])
    assert any("symbol_label: drawn as a box" in f.msg for f in report.fixes)


def test_a_right_label_is_left_alone() -> None:
    raw = _lesson("Clé USB")
    header = validate_header(raw["header"])
    report = validate_step(raw["steps"][0], header, [])
    assert report.ok and not any("symbol_label" in f.msg for f in report.fixes)
    dumped = report.step.model_dump(mode="json", by_alias=True, exclude_none=True)
    group = next(a["el"] for b in dumped["beats"] for a in b["do"] if a["el"].get("id") == "usb")
    assert group.get("sym") == "cle_usb"


def test_without_a_box_the_symbol_goes_with_its_label(monkeypatch) -> None:
    monkeypatch.setattr(validate_mod, "_plain_box", lambda group, model: None)
    raw = _lesson("K plus proches voisins")
    raw["steps"][0]["beats"][0]["say"] = "Voici la figure. Le texte reste."
    header = validate_header(raw["header"])
    report = validate_step(raw["steps"][0], header, [])
    assert report.ok, report.errors
    assert '"usb"' in str(raw["steps"][0]).replace("'", '"')  # the raw step is never touched
    dumped = report.step.model_dump(mode="json", by_alias=True, exclude_none=True)
    assert "'usb'" not in str(dumped) and "usb_l" not in str(dumped)
    assert "'f1'" not in str(dumped)  # its figure, left empty, goes too
    assert dumped["beats"][0]["say"] == "Le texte reste."  # « la figure » cut
    assert any("symbol_label: left out" in f.msg for f in report.fixes)


def test_a_figure_drawn_by_hand_is_never_touched() -> None:
    header, previous = context()
    step = with_schema()
    report = validate_step(step, header, previous)
    assert report.ok and not any("symbol_label" in f.msg for f in report.fixes)


# --- 2. the text of a course kept 30 days ----------------------------------------------------

COURSE = [
    "Bagging\nBootstrap samples, one model per sample.",
    "Boosting\nModels one after the other.",
]


def _course(owner: str) -> store.Upload:
    doc = Document(kind="pdf", pages=[Page(number=i + 1, text=t) for i, t in enumerate(COURSE)])
    doc.total_pages = len(COURSE)
    doc.name = "cm3.pdf"
    doc.source = b"%PDF-never-kept"
    return store.add(store.Upload(doc=doc, fingerprint="f", owner=owner, partial=True, exam=True))


def _rows(c) -> list[CourseText]:
    async def go(db):
        return list((await db.scalars(select(CourseText))).all())

    return run(c, go)


def test_a_course_is_kept_then_taken_again_after_the_hour(client) -> None:  # noqa: F811
    google(client)
    student = me(client)
    up = _course(f"s:{student.id}")
    assert client.portal.call(kept.keep, up) is True
    assert client.portal.call(kept.keep, up) is True  # once
    rows = _rows(client)
    assert len(rows) == 1 and rows[0].student_id == student.id
    assert "Bootstrap samples" in rows[0].pages and "PDF" not in rows[0].pages
    days = rows[0].expires_at - rows[0].created_at
    assert days == timedelta(days=30)
    store.drop(up.id)  # the hour in memory is over
    assert store.get(up.id) is None
    res = client.post("/examen/preparer", json={"lecture": up.id, "notions": ["Bagging"]})
    assert res.status_code == 200, res.text
    back = store.get(up.id)
    assert back is not None and back.exam and back.partial and back.doc is not None
    assert [p.text for p in back.doc.pages] == COURSE and back.doc.source == b""
    # « Une autre notion du cours »: a lesson starts on it (not « Document inconnu »)
    store.drop(up.id)
    with client.stream(
        "POST", "/generation/fil", json={"lecture": up.id, "demande": "c'est quoi le boosting ?"}
    ) as res:
        assert res.status_code == 200
        res.read()


def test_a_kept_course_is_its_account_s_only_and_lasts_30_days(client, monkeypatch) -> None:  # noqa: F811
    google(client)
    alice = me(client)
    up = _course(f"s:{alice.id}")
    client.portal.call(kept.keep, up)
    store.drop(up.id)
    owner = f"s:{alice.id}"
    assert client.portal.call(kept.restore, up.id, "s:someone") is None
    assert client.portal.call(kept.restore, up.id, None) is None
    later = now() + timedelta(days=31)
    assert client.portal.call(kept.restore, up.id, owner, later) is None
    assert client.portal.call(kept.restore, up.id, owner) is not None
    store.drop(up.id)
    # another account, same id: 404, never its text
    client.cookies.clear()
    client.get("/auth/moi")
    monkeypatch.setenv("GOOGLE_FAKE_EMAIL", "autre@exemple.fr")
    _clear()
    comptes._OWNERS.clear()
    google(client)
    res = client.post("/examen/preparer", json={"lecture": up.id, "notions": ["Bagging"]})
    assert res.status_code == 404
    assert store.get(up.id) is None

    async def purge(db):
        return await kept.purge(db, later)

    assert run(client, purge) == 1 and _rows(client) == []


def test_no_account_nothing_kept_and_the_account_erased_takes_it(client) -> None:  # noqa: F811
    assert client.portal.call(kept.keep, _course("d:device")) is False
    assert client.portal.call(kept.keep, _course(None)) is False
    google(client)
    student = me(client)
    client.portal.call(kept.keep, _course(f"s:{student.id}"))

    async def export(db):
        return await service.export(db, await db.get(Student, student.id))

    out = run(client, export)
    assert out["cours_gardes"][0]["nom"] == "cm3.pdf"
    assert out["cours_gardes"][0]["pages"][0]["texte"].startswith("Bagging")

    async def erase(db):
        await service.erase(db, await db.get(Student, student.id))

    run(client, erase)
    assert _rows(client) == []


# --- 3. free accounts --------------------------------------------------------------------------


def test_a_disposable_address_never_gets_free_minutes(client) -> None:  # noqa: F811
    async def claim(db):
        student = Student(id="jet1", email="eleve@sharklasers.com")
        db.add(student)
        await db.flush()
        return await service.claim_trial(db, student, None, ip="203.0.113.9")

    assert run(client, claim) is False


def test_three_new_free_accounts_per_ip_address_and_per_day(client, monkeypatch) -> None:  # noqa: F811
    monkeypatch.setenv("COMPTES_PAR_IP_JOUR", "3")  # D2: 10 by default; the rule is the same
    _clear()

    async def claims(db):
        out = []
        for k in range(4):
            student = Student(id=f"ip{k}", email=f"e{k}@exemple.fr")
            db.add(student)
            await db.flush()
            out.append(await service.claim_trial(db, student, None, ip="203.0.113.7"))
        # Gmail dots and « + »: one person, one trial (B0g, kept)
        for k, email in enumerate(["prenom.nom@gmail.com", "prenomnom+2@googlemail.com"]):
            student = Student(id=f"gm{k}", email=email)
            db.add(student)
            await db.flush()
            out.append(await service.claim_trial(db, student, None, ip=f"198.51.100.{k}"))
        return out

    assert run(client, claims) == [True, True, True, False, True, False]


def _link(c, email: str):
    from tests.test_b0a_comptes import csrf

    return c.post("/auth/email", json={"email": email, "next": "/", "cgu": True}, headers=csrf(c))


def test_the_global_cap_of_magic_links_warns_the_admin_at_80_percent(client, monkeypatch) -> None:  # noqa: F811
    monkeypatch.setenv("LIENS_PAR_HEURE", "5")
    monkeypatch.setenv("LIMITE_LIENS_IP", "100")
    monkeypatch.setenv("ADMIN_EMAILS", "admin@exemple.fr")
    _clear()
    comptes._LINKS_ALERTED.clear()
    answers = [_link(client, f"e{k}@exemple.fr").status_code for k in range(6)]
    assert answers == [200] * 5 + [429]
    inner = comptes.email_sender().inner
    alerts = [m for m in inner.outbox if m.to == "admin@exemple.fr"]
    assert len(alerts) == 1  # at the 4th link (80 % of 5), once an hour
    assert "4 liens de connexion sur 5" in alerts[0].subject
    comptes._LINKS_ALERTED.clear()


def test_the_alert_is_due_once_an_hour() -> None:
    comptes._LINKS_ALERTED.clear()
    assert not comptes.links_alert_due(23, 30, 0.0)
    assert comptes.links_alert_due(24, 30, 0.0)
    assert not comptes.links_alert_due(29, 30, 100.0)
    assert comptes.links_alert_due(25, 30, 3700.0)
    assert not comptes.links_alert_due(25, 0, 9000.0)
    comptes._LINKS_ALERTED.clear()


def test_migration_0015_creates_the_kept_courses(tmp_path, monkeypatch) -> None:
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
    command.upgrade(config, "0015")
    with sqlite3.connect(path) as db:
        columns = {r[1] for r in db.execute("PRAGMA table_info(course_texts)")}
    assert {"id", "student_id", "pages", "expires_at", "exam"} <= columns
    command.downgrade(config, "0014")
    _clear()
