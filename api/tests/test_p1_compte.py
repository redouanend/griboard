"""P1: « Mon compte » knows an administrator (« ∞ admin »): `eleve.admin` in /auth/moi, true for
an e-mail of ADMIN_EMAILS (case and spaces ignored), false otherwise. SQLite, fake Google."""

from fastapi.testclient import TestClient

from app.db import get_engine
from app.main import app
from tests.test_b0b_temps import _clear, client, env, google  # noqa: F401 (the fixtures)


def test_a_student_is_not_admin(client) -> None:  # noqa: F811
    google(client)
    assert client.get("/auth/moi").json()["eleve"]["admin"] is False


def test_admin_flag_ignores_case_and_spaces(env) -> None:  # noqa: F811
    env.setenv("ADMIN_EMAILS", " prof@exemple.fr ,  ELEVE@Exemple.fr ")
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        google(c)
        assert c.get("/auth/moi").json()["eleve"]["admin"] is True
        c.portal.call(get_engine().dispose)
    _clear()
