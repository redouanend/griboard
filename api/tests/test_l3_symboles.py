"""L3: the symbol library after the visual review (duplicates merged, shared aliases)."""

import json
from collections import defaultdict
from pathlib import Path

import pytest

from app.scenario.library import expand_use, library, library_files, resolve, slug
from app.scenario.models import Group

LIB_DIR = Path(__file__).parents[1] / "app" / "scenario" / "symbols"
BASE = ("general", "genie-civil", "pictos")  # always sent together (base of the prompt)

# the 30 visual duplicates of the review: removed name -> kept symbol
MERGED = {
    "thermometre": "thermometre_labo",
    "point_prelevement": "noeud_elec",
    "noeud_arbre": "etat_automate",
    "connecteur_iso": "etat_automate",
    "commit_git": "etat_automate",
    "etat_initial": "noeud_elec",
    "smartphone": "telephone",
    "satellite": "satellite_artificiel",
    "disque_dur": "disque",
    "terminal": "ecran_terminal",
    "fenetre_navigateur": "navigateur_web",
    "regle_graduee": "regle",
    "fichier": "document",
    "caddie": "chariot",
    "chariot_courses": "chariot",
    "balance_commerciale": "balance_plateaux",
    "balance_justice": "balance_plateaux",
    "panier_achat": "panier",
    "cible_marketing": "cible",
    "graphique_secteurs": "camembert",
    "graphique_courbe": "graphique_tendance",
    "poignee_main": "poignee_de_main",
    "desert": "dunes",
    "hematie": "globule_rouge",
    "leucocyte": "globule_blanc",
    "neurone_myelinise": "neurone_biologique",
    "synapse_med": "synapse",
    "enzyme_substrat_med": "enzyme_substrat",
    "anticorps_med": "anticorps",
}


def use(symbol: str, params: dict | None = None) -> dict:
    el = {"type": "use", "id": "u", "symbol": f"lib:{symbol}", "x": 100, "y": 100}
    if params:
        el["params"] = params
    return expand_use(el, {}, "el")


def groups() -> dict[str, list[str]]:
    out = defaultdict(list)
    for stem, names in library_files().items():
        out["base" if stem in BASE else stem] += names
    return out


@pytest.mark.parametrize("group", sorted(groups()))
def test_a_word_aims_at_one_symbol_in_a_domain(group: str) -> None:
    lib = library()
    seen: dict[str, str] = {}
    for name in groups()[group]:
        for word in lib[name]["alias"]["fr"]:
            key = slug(word)
            assert seen.setdefault(key, name) == name, f"{group}: « {word} » → {seen[key]}, {name}"


def test_no_alias_is_another_symbol_name() -> None:
    lib = library()
    for name, sym in lib.items():
        for word in sym["alias"]["fr"]:
            key = slug(word)
            assert key not in lib or key == name, f"{name}: « {word} » is lib:{key}"


@pytest.mark.parametrize(("old", "kept"), sorted(MERGED.items()))
def test_a_merged_duplicate_resolves_to_the_kept_symbol(old: str, kept: str) -> None:
    assert old not in library()
    assert resolve(old) == kept
    group = use(old)
    Group.model_validate(group)  # its old anchors fit the format (12 at most)
    data = json.loads(
        next(
            f for f in LIB_DIR.glob("*.json") if f'"name": "{kept}"' in f.read_text("utf-8")
        ).read_text("utf-8")
    )
    sym = next(s for s in data["symbols"] if s["name"] == kept)
    assert set(group["anchors"]) == set(sym["compat"]["anchors"][old])


@pytest.mark.parametrize(
    ("name", "params"),
    [
        ("hematie", {"vue": "profil"}),
        ("globule_rouge", {"vue": "profil"}),
        ("leucocyte", {"type": "lymphocyte"}),
        ("anticorps_med", {"antigene": "oui"}),
        ("enzyme_substrat_med", {"etat": "produits"}),
        ("balance_justice", {"penche": "gauche"}),
    ],
)
def test_the_parameters_of_a_merged_symbol_are_kept(name: str, params: dict) -> None:
    Group.model_validate(use(name, params))


def test_old_parameters_are_mapped() -> None:
    # enzyme_substrat (SVT) had `complexe`; it now has the states of the medicine drawing
    assert use("enzyme_substrat", {"complexe": "oui"}) == use(
        "enzyme_substrat", {"etat": "complexe"}
    )
    # balance_commerciale: a deficit leans to the imports (right)
    assert (
        use("balance_commerciale", {"etat": "deficit"})["items"]
        == use("balance_plateaux", {"penche": "droite"})["items"]
    )
