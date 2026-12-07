"""S13z2: formulas said and written (minus signs, subscripts, k·m), no « etc. », figures."""

import copy

import pytest

from app.generation.prompts import figure_error, figures_needed
from app.scenario import ScenarioInvalid
from app.scenario import validate_scenario as check_scenario
from app.scenario.models import Header, Step
from app.voice.gribou import question_text
from app.voice.speech import spoken_text

from .test_cahier import circle, figure, lesson, text

# --- 1. formulas said: minus signs and subscripts ----------------------------------------


@pytest.mark.parametrize(
    ("say", "said"),
    [
        ("On trouve −3x + 2.", "On trouve moins 3x + 2."),
        ("a − b = 4", "a moins b = 4"),
        ("a - b = 4", "a moins b = 4"),
        ("x-3 et 2x-y", "x moins 3 et 2x moins y"),
        ("$-3x - 5$", "moins 3x moins 5"),
        ("il vaut -2,5 m", "il vaut moins 2,5 mètres"),
        ("(a+b)-c", "(a+b) moins c"),
        ("la somme de $U_p$ à $U_n$", "la somme de u pé à u enne"),
        ("U_p, U_n et x_0", "u pé, u enne et ix 0"),
        ("$U_{n+1}$ et $U_{n-1}$", "u indice enne plus 1 et u indice enne moins 1"),
        ("k₁ et k₂", "ka 1 et ka 2"),
        ("$R_A$", "erre a"),
    ],
)
def test_minus_signs_and_subscripts_are_said(say: str, said: str):
    assert spoken_text(say) == said


@pytest.mark.parametrize(
    "say",
    ["Peut-être, a-t-il raison", "C'est-à-dire la moitié", "Jean-Paul", "le 2 mai, vingt-trois"],
)
def test_hyphens_of_words_are_not_minus_signs(say: str):
    assert "moins" not in spoken_text(say)


def test_up_is_never_said_the_english_way():
    for say in ["$U_p$", "U_p", "Uₚ"]:
        words = spoken_text(say).lower().split()
        assert "up" not in words and words == ["u", "pé"]


def test_a_list_bullet_is_not_a_minus():
    assert spoken_text("- une puce") == "une puce"


def test_gribou_question_says_minus_and_subscripts():
    said = question_text("Combien vaut $U_{n+1} - U_n$ ?")
    assert "u indice enne plus 1 moins u enne" in said


# --- 2. and 3. the validator: k·m, « etc. » ------------------------------------------------


def said(beat_say: str, *actions: dict) -> dict:
    raw = lesson(list(actions))
    raw["steps"][0]["beats"][0]["say"] = beat_say
    return raw


def problems(raw: dict) -> str:
    with pytest.raises(ScenarioInvalid) as err:
        check_scenario(raw)
    return " ".join(str(i) for i in err.value.issues)


def math(el_id: str, tex: str) -> dict:
    return {"do": "draw", "el": {"type": "math", "id": el_id, "tex": tex}}


def test_k_times_m_written_km_is_refused():
    msg = problems(said("La force vaut k fois m.", math("m1", "F = km")))
    assert "product_letters" in msg and "k·m" in msg


def test_k_times_m_written_with_a_dot_is_accepted():
    check_scenario(said("La force vaut k fois m.", math("m1", r"F = k \cdot m")))
    check_scenario(said("La force vaut k fois m.", text("t1", "F = k·m")))


def test_km_without_k_times_m_said_is_left_alone():
    check_scenario(said("La distance vaut trois kilomètres.", text("t1", "d = 3 km")))


@pytest.mark.parametrize(
    "words", ["les vecteurs, les forces, etc.", "et ainsi de suite", "les masses et tout."]
)
def test_etc_is_refused_in_the_voice(words: str):
    assert "etc_style" in problems(said(f"On a {words}", text("t1")))


def test_etc_is_refused_on_the_board():
    assert "etc_style" in problems(said("On écrit la liste.", text("t1", "Forces, masses, etc.")))


def test_a_list_announced_by_par_exemple_is_accepted():
    check_scenario(said("Par exemple, la masse et tout le reste.", text("t1")))


# --- 4. figures -----------------------------------------------------------------------------


def _header(n: int, **kw) -> Header:
    plan = [
        {"id": f"s{i}", "title": f"P{i}", "kind": "explain", "dur": 30} for i in range(1, n + 1)
    ]
    raw = {"version": 1, "lang": "fr", "layout": "cahier", "title": "T", "mode": "exercise"}
    return Header.model_validate({**raw, "plan": plan, **kw})


def _step(sid: str, drawn: bool) -> Step:
    do = [text(f"t_{sid}")] + ([figure(f"f_{sid}", [circle(f"c_{sid}")])] if drawn else [])
    return Step.model_validate(
        {"id": sid, "kind": "explain", "beats": [{"say": "On regarde.", "do": do}]}
    )


def test_situation_schema_is_asked_in_the_first_step():
    header = _header(5, schema_situation=True)
    assert "situation_schema" in figure_error(header, [], _step("s1", False))
    assert figure_error(header, [], _step("s1", True)) == ""
    # nothing to draw (unit conversion): no schema forced
    assert figure_error(_header(5), [], _step("s1", False)) == ""


def test_a_lesson_draws_at_least_two_figures():
    header = _header(4)
    none = [_step("s1", False), _step("s2", False)]
    assert not figures_needed(header, none[:1], "s2")  # s3 and s4 can still draw them
    assert figures_needed(header, none, "s3")
    assert "too_few_figures" in figure_error(header, none, _step("s3", False))
    assert figure_error(header, none, _step("s3", True)) == ""
    one = [_step("s1", True), _step("s2", False), _step("s3", False)]
    assert "too_few_figures" in figure_error(header, one, _step("s4", False))


def test_the_next_step_is_asked_a_figure():
    from app.generation.fil import FilSession
    from app.generation.prompts import LessonRequest, fil_next_message

    session = FilSession(LessonRequest("Résoudre 3x + 5 = 20.", "exercise", "", "explique"))
    session.header = _header(3)
    session.steps = [_step("s1", False), _step("s2", False)]
    assert "cette étape en dessine une" in fil_next_message(session, "s2", "s3")
    session.steps = [_step("s1", True), copy.deepcopy(_step("s2", True))]
    session.steps[1].id = "s2"
    assert "cette étape en dessine une" not in fil_next_message(session, "s2", "s3")
