"""B1: « Écriture du tableau » (« Manuscrite » / « Imprimée ») kept on the account (the layout
with the printed font, `/scenario/preparer?police=Lexend`, is tested by test_zones)."""

from tests import test_b0a_comptes as base
from tests.test_b0g import sign_by_link

client = base.client  # the fixture of B0a: a SQLite file per test
csrf = base.csrf


def test_board_writing_kept_on_the_account(client) -> None:
    assert (
        client.post("/compte/ecriture", json={"ecriture": "imprimee"}, headers=csrf(client))
    ).status_code == 401
    sign_by_link(client, "ecriture@exemple.fr")
    assert client.get("/auth/moi").json()["eleve"]["ecriture"] is None  # not chosen yet
    assert client.post("/compte/ecriture", json={"ecriture": "imprimee"}).status_code == 403
    ok = client.post("/compte/ecriture", json={"ecriture": "imprimee"}, headers=csrf(client))
    assert ok.status_code == 200 and ok.json() == {"ecriture": "imprimee"}
    assert client.get("/auth/moi").json()["eleve"]["ecriture"] == "imprimee"
    assert client.get("/compte/export").json()["compte"]["ecriture_du_tableau"] == "imprimee"
    bad = client.post("/compte/ecriture", json={"ecriture": "gothique"}, headers=csrf(client))
    assert bad.status_code == 400 and bad.json()["code"] == "ecriture"
    back = client.post("/compte/ecriture", json={"ecriture": "manuscrite"}, headers=csrf(client))
    assert back.status_code == 200
    assert client.get("/auth/moi").json()["eleve"]["ecriture"] == "manuscrite"
