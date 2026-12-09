"""S13r: no thinking for the start and the interventions, the first sentence of an oral
answer streamed, the board shown (oral first), a short title sentence. No paid call."""

import asyncio

from app.generation.judge import (
    decide_stream,
    first_sentence_of_dit,
    intervene_message,
    read_decided,
)
from app.providers.anthropic_llm import AnthropicLLM
from app.providers.llm import LLMMessage, LLMRequest, LLMResponse, Usage
from app.providers.registry import get_registry
from app.voice.tutors import start_texts
from tests.contract import decided


def _params(model: str, **kw) -> dict:
    llm = AnthropicLLM.__new__(AnthropicLLM)
    return llm.params(LLMRequest([LLMMessage("user", "x")], model=model, **kw))


def test_haiku_without_thinking_when_asked() -> None:
    assert _params("claude-haiku-5-5", no_thinking=True)["thinking"] == {"type": "disabled"}
    assert "thinking" not in _params("claude-haiku-5-5")
    # Opus / Sonnet 5.5 refuse `disabled`: never sent to them
    assert "thinking" not in _params("claude-sonnet-5-5", no_thinking=True)


def test_first_sentence_of_dit_while_streamed() -> None:
    assert first_sentence_of_dit('{"forme": "orale", "dit": "Parce que le cône') is None
    part = '{"forme": "orale", "dit": "Parce que le cône tient trois fois. Regarde'
    assert first_sentence_of_dit(part) == "Parce que le cône tient trois fois."
    assert first_sentence_of_dit('{"dit": "Oui !"}') == "Oui !"


class _Stream:
    def __init__(self, text: str) -> None:
        self.text = text

    async def stream(self, request):
        for i in range(0, len(self.text), 7):
            yield self.text[i : i + 7]
        yield LLMResponse(text=self.text, model="haiku", usage=Usage())


def test_decide_stream_sends_the_first_sentence_then_the_board_to_show() -> None:
    answer = decided(
        forme="orale",
        dit="Trois cônes remplissent le cylindre. Donc un tiers.",
        montrer=["f1"],
        transition="Je reprends.",
    )
    spec = get_registry().get("haiku")

    async def run() -> list:
        out = []
        async for kind, value in decide_stream(
            "pourquoi un tiers ?",
            statement="Volume du cône",
            plan=["Le volume"],
            step_title="Le volume",
            sentence="Le volume vaut un tiers…",
            spec=spec,
            llm=_Stream(answer),
            board=[("f1", "V = \\frac{1}{3} B h")],
        ):
            out.append((kind, value))
        return out

    got = asyncio.run(run())
    kinds = [k for k, _ in got]
    assert kinds.index("debut") < kinds.index("decision")
    assert dict(got)["debut"] == "Trois cônes remplissent le cylindre."  # I2: informative
    decision = dict(got)["decision"]
    assert decision.forme == "orale" and decision.montrer == ["f1"]


def test_the_board_is_in_the_message_as_data() -> None:
    msg = intervene_message(
        "pourquoi un tiers ?",
        statement="s",
        plan=[],
        step_title="t",
        sentence="",
        board=[("f1", "V = B h / 3")],
    )
    assert "<tableau>" in msg and "- f1 : V = B h / 3" in msg
    assert read_decided(decided(forme="tableau", dit="x", montrer=["f1"])) is not None
    assert read_decided('{"forme": "tableau", "dit": "x"}') is None  # I2: no decision, refused


def test_the_title_sentence_is_short() -> None:
    texts = start_texts("L'effet Doppler", ["a", "b"], objectifs=["comprendre", "calculer"])
    assert texts[0] == "Aujourd'hui, on voit l'effet Doppler."
