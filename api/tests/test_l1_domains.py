"""L1: the prompt keeps a fixed symbol index (general, genie-civil, the pictos line); the
detailed list of a domain is added after the cached base, only to the lessons of that domain,
chosen without any model call. No paid call."""

import json
import re
import shutil
from pathlib import Path

import pytest

from app.generation import prompts as gen_prompts
from app.generation.domains import MAX_DOMAINS, choose_domains
from app.generation.fil import FilGenerator, FilSession
from app.generation.loop import Generator
from app.generation.progressive import ProgressiveGenerator
from app.generation.prompts import LessonRequest, lesson_domains, lesson_extra
from app.providers.simulated import ScriptedLLM, _long_enough
from app.scenario import library as lib
from app.scenario import prompt
from tests.test_generation import HAIKU, RAW, dumps, limited

ROOT = Path(__file__).parents[2]
ENONCES = ROOT / "docs" / "recette" / "ENONCES.md"
BASE_MAX = 12000
DOMAIN_MAX = 18000  # 09/12 (Redouane): base ≈ 12 000 + one domain ≈ 6 000 at most


def _clear() -> None:
    lib.library.cache_clear()
    lib.library_files.cache_clear()
    lib.aliases.cache_clear()
    prompt._domain_block.cache_clear()


def fake_symbol(domain: str, i: int) -> dict:
    return {
        "name": f"{domain.replace('-', '_')}_{i}",
        "doc": f"Symbole {i}, origine au centre.",
        "alias": {"fr": [f"objet {domain} {i}", f"chose {i}", "appareil"]},
        "source": "Griboard",
        "licence": "Griboard (dessin original)",
        "priority": "P2",
        "params": {"w": {"default": 80, "min": 20, "max": 300}},
        "items": [{"type": "rect", "x": "-w/2", "y": -20, "w": "w", "h": 40, "main": True}],
        "anchors": {"center": [0, 0], "top": [0, -20], "bottom": [0, 20]},
    }


def write_domain(folder: Path, stem: str, n: int, domain: str | None = None) -> None:
    data = {"domain": domain or stem, "symbols": [fake_symbol(stem, i) for i in range(n)]}
    (folder / f"{stem}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def lib_dir(tmp_path, monkeypatch):
    """A copy of the real library, in which a test adds domain files."""
    folder = tmp_path / "symbols"
    shutil.copytree(lib.LIB_DIR, folder)
    monkeypatch.setattr(lib, "LIB_DIR", folder)
    _clear()
    yield folder
    monkeypatch.undo()
    _clear()


# --- 1. a fixed base index -----------------------------------------------------------------


def test_the_base_index_ignores_the_domain_files(lib_dir) -> None:
    text = prompt.PROMPT_FILE.read_text(encoding="utf-8")
    write_domain(lib_dir, "electricite", 150)
    write_domain(lib_dir, "medecine", 150)
    write_domain(lib_dir, "commerce", 150, domain="commerce-gestion")
    _clear()
    assert {"electricite", "medecine", "commerce"} <= set(prompt.domain_files())
    # the generated prompt does not change, whatever the number of domain files
    assert prompt.render(text) == text
    block = prompt.index_block()
    assert "lib:electricite_0" not in block and "commerce-gestion" not in block
    assert prompt.prompt_sizes(prompt.render(text))["tokens_without_examples"] < BASE_MAX


def test_the_base_lists_general_genie_civil_and_the_pictos_rule() -> None:
    block = prompt.index_block()
    files = lib.library_files()
    for stem in prompt.BASE_FILES:
        for name in files[stem]:
            assert f"`lib:{name}`" in block
    assert "**pictos** (pictogrammes" in block
    assert set(prompt.domain_files()).isdisjoint({*prompt.BASE_FILES, "pictos"})


# --- 2. the block of a domain --------------------------------------------------------------


def test_domain_index_has_the_base_format_and_skips_base_and_absent_files(lib_dir) -> None:
    write_domain(lib_dir, "electricite", 3)
    write_domain(lib_dir, "medecine", 2)
    _clear()
    block = prompt.domain_index(("electricite", "general", "pictos", "absent", "electricite"))
    assert block.count("### Symboles `lib:` du domaine") == 1
    assert (
        "- `lib:electricite_2` (objet electricite 2, chose 2, appareil) — w: 20–300 (80)" in block
    )
    assert "accroches : center, top, bottom ; origine au centre ; emprise x -44..44" in block
    assert "lib:nuage" not in block and "lib:medecine_0" not in block
    two = prompt.domain_index(("medecine", "electricite"))
    assert two.index("domaine medecine") < two.index("domaine electricite")
    assert prompt.domain_index(()) == "" and prompt.domain_index(("absent",)) == ""


def test_each_domain_alone_with_the_base_stays_under_18000_tokens(lib_dir) -> None:
    base = prompt.prompt_sizes(prompt.PROMPT_FILE.read_text(encoding="utf-8"))
    write_domain(lib_dir, "faux-domaine", 30)
    _clear()
    for stem in prompt.domain_files():
        total = base["tokens_without_examples"] + prompt.estimate_tokens(
            prompt.domain_index((stem,))
        )
        assert total < DOMAIN_MAX, f"{stem}: base + domaine = {total} jetons (max {DOMAIN_MAX})"


# --- 3. the domains of a lesson, without any call --------------------------------------------


def statement(num: int) -> str:
    for line in ENONCES.read_text(encoding="utf-8").splitlines():
        m = re.match(rf"\| {num} \| [^|]+ \|[^|]+\|[^|]+\| ([^|]+) \|", line)
        if m:
            return m.group(1).strip()
    raise AssertionError(f"statement {num} not found")


@pytest.mark.parametrize(
    "num, expected",
    [
        (1, ("maths-info-eco",)),  # maths
        (3, ("mecanique-si",)),  # civil engineering (the genie-civil file is in the base)
        (6, ("electricite",)),  # capacitor charge
        (8, ("chimie",)),  # titration
        (10, ("informatique", "maths-info-eco")),  # backpropagation
        (12, ("humanites",)),  # La Fontaine
        (14, ("maths-info-eco", "commerce")),  # tax on a market
        (16, ("svt", "medecine")),  # blood sugar regulation
    ],
)
def test_domains_of_eight_statements_of_the_acceptance_set(num, expected) -> None:
    assert choose_domains(statement(num)) == expected


def test_unknown_subject_gives_no_domain_and_mixed_two_at_most() -> None:
    assert choose_domains("Bonjour, peux-tu m'aider ?") == ()
    mixed = choose_domains(
        "Circuit RC et condensateur ; titrage acido-basique (pH) ; poème de La Fontaine ; "
        "taxe sur le marché ; glycémie et insuline"
    )
    assert 1 <= len(mixed) <= MAX_DOMAINS
    # `ph` is a whole word: « phrase » is not chemistry
    assert choose_domains("Analyse cette phrase.") == ()


def test_the_title_and_the_available_files_count() -> None:
    assert choose_domains("Explique ce document.", title="Le bilan comptable") == ("commerce",)
    # a domain without its file is dropped: the other domain of the subject remains
    assert choose_domains(statement(16), available=["medecine"]) == ("medecine",)
    assert choose_domains(statement(6), available=[]) == ()


# --- 4. the system prompt of a lesson -------------------------------------------------------

CIRCUIT = LessonRequest("Charge d'un condensateur dans un circuit RC : u_C(t) ?")


def test_lesson_extra_puts_the_domain_before_the_tone(lib_dir) -> None:
    write_domain(lib_dir, "electricite", 2)
    _clear()
    assert lesson_domains(CIRCUIT) == ("electricite",)
    extra = lesson_extra(CIRCUIT, tone="TON DU TUTEUR")
    assert extra.index("lib:electricite_0") < extra.index("TON DU TUTEUR")
    # no domain file (the main branch today): the tone alone
    assert lesson_extra(LessonRequest("Bonjour"), tone="TON") == "TON"
    assert lesson_extra(LessonRequest("Bonjour")) == ""


def _check(requests, system: str) -> None:
    assert requests
    for req in requests:
        assert req.system == system  # the cached base, same bytes for every lesson
        assert "lib:electricite_0" in req.system_extra


async def test_progressive_loop_and_fil_send_the_domain_after_the_base(lib_dir) -> None:
    write_domain(lib_dir, "electricite", 2)
    _clear()
    raw = _long_enough(json.loads(json.dumps(RAW)))
    # progressive
    script = ScriptedLLM(replies=[dumps(raw)])
    g = ProgressiveGenerator([HAIKU], llm_for=lambda s: limited(script), system="BASE")
    _ = [e async for e in g.events(CIRCUIT)]
    _check(script.requests, "BASE")
    # loop (whole scenario)
    script = ScriptedLLM(replies=[dumps(raw)])
    await Generator([HAIKU], llm_for=lambda s: limited(script), system="BASE").run(CIRCUIT)
    _check(script.requests, "BASE")
    # fil: chosen once for the session, the tone after it
    header, steps = raw["header"], raw["steps"]
    script = ScriptedLLM(replies=[dumps({"header": header, "steps": [steps[0]]})])
    fil = FilGenerator(HAIKU, llm_for=lambda s: limited(script), system="BASE", tone="TON")
    session = FilSession(CIRCUIT)
    _ = [e async for e in fil.start(session)]
    assert session.domains == ("electricite",)
    _check(script.requests, "BASE")
    assert script.requests[0].system_extra.endswith("TON")


def test_one_entry_point_in_prompts() -> None:
    for name in ("progressive", "loop", "fil"):
        source = (ROOT / "api" / "app" / "generation" / f"{name}.py").read_text(encoding="utf-8")
        assert "lesson_extra" in source and "domain_index" not in source
    assert gen_prompts.lesson_extra is lesson_extra
