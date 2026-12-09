"""Pictograms "imager les mots" (lib-pictos): French aliases, prompt index, drawing rules."""

import pytest

from app.scenario import prompt
from app.scenario.library import (
    PICTO_DOMAIN,
    SymbolError,
    aliases,
    expand_use,
    library,
    resolve,
    slug,
)
from app.scenario.models import Group


def pictos():
    return {n: s for n, s in library().items() if s["domain"] == PICTO_DOMAIN}


def use(symbol, **kw):
    return {"type": "use", "id": "u", "symbol": symbol, "x": 100, "y": 200, **kw}


def test_slug_of_french_words():
    assert slug("goutte d'eau") == "goutte_d_eau"
    assert slug("Arc-en-ciel") == "arc_en_ciel"
    assert slug("œil") == "oeil"
    assert slug("hôpital") == "hopital"


def test_french_alias_resolves_to_its_symbol():
    assert resolve("chien") == "chien"
    assert resolve("chiot") == "chien"
    assert resolve("goutte_d_eau") == "goutte"
    assert resolve("velo") == "velo" and resolve("bicyclette") == "velo"
    assert resolve("nimporte_quoi") is None
    # the character is never reached by an alias: its aliases need parameters
    assert "roi" not in aliases() and "medecin" not in aliases()


def test_alias_is_expanded_like_the_symbol():
    by_alias = expand_use(use("lib:chiot"), {}, "el")
    by_name = expand_use(use("lib:chien"), {}, "el")
    assert by_alias == by_name
    Group.model_validate(by_alias)


def test_unknown_word_is_refused_with_close_names():
    with pytest.raises(SymbolError) as err:
        expand_use(use("lib:maisonn"), {}, "el")
    assert "lib:maison" in err.value.msg
    with pytest.raises(SymbolError) as err:
        expand_use(use("lib:zzzz"), {}, "el")
    assert "draw it freely or use header.symbols" in err.value.msg


def test_pictos_have_center_top_and_a_base():
    for name, sym in pictos().items():
        anchors = sym["anchors"]
        assert "center" in anchors and "top" in anchors, name
        assert "ground" in anchors or "bottom" in anchors, name
        assert len(anchors) <= 12, name


def test_pictos_are_original_and_can_be_mirrored():
    for name, sym in pictos().items():
        assert sym["licence"] == "Griboard (dessin original)", name
        assert all(item["type"] != "path" for item in sym["items"]), name
        Group.model_validate(expand_use(use(f"lib:{name}", flip=True), {}, "el"))


@pytest.mark.parametrize(
    ("name", "values"),
    [
        ("emotion", [{"emotion": e} for e in library()["emotion"]["params"]["emotion"]["choices"]]),
        ("de", [{"face": f} for f in range(1, 7)]),
        ("gateau", [{"n": 1, "k": 0}, {"n": 12, "k": 12}]),
        ("urne", [{"r": 0, "b": 0}, {"r": 8, "b": 7}]),
        ("roue_loterie", [{"n": 2}, {"n": 7}, {"n": 12}]),
        ("horloge", [{"h": 0, "m": 0}, {"h": 12, "m": 59}]),
    ],
)
def test_parametrized_pictos_expand(name, values):
    for params in values:
        group = expand_use(use(f"lib:{name}", params=params), {}, "el")
        Group.model_validate(group)


def test_die_shows_as_many_pips_as_its_face():
    for face in range(1, 7):
        group = expand_use(use("lib:de", params={"face": face}), {}, "el")
        pips = [i for i in group["items"] if i["type"] == "circle"]
        assert len(pips) == face


def test_prompt_lists_the_rule_not_every_picto():
    lines = prompt.symbol_index()
    assert not any(line.startswith("- `lib:chien`") for line in lines)
    rule = "\n".join(lines)
    assert "`lib:<mot>`" in rule and "emotion(emotion: content|" in rule
