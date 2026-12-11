"""F1: the simulated bench of fluidity, before and after (no real call, nothing paid).

The real API runs in process (TestClient) with the simulated model, paced like the real one
(time to the first token, tokens per second, drawn for each trial within ranges seen in the
journals), and the fake voice slowed down like a real synthesis. A simulated browser:

- **a step written while the student waits** (the step after an answer that changed the game,
  a mode changed, the step after a question): from the call (the end of the step before) to
  the first word playable (a beat and its voice there), then each beat played in turn with
  its voice (pause of the player between two): the waits between two beats of the step;
- **an intervention** (`…/intervention/flux`): from the end of the speech to the first reaction
  heard (the first sentence of the answer with its voice, or, after, the acknowledgement at
  1.2 s when the answer is later) and to the first word of the answer.

« avant »: TEMPS_EN_FLUX=false and no acknowledgement; « après »: F1. Every delay is scaled
down by `K` (the times are given back at full scale).

    uv run python -m app.generation.banc_fluidite [--essais 12] [--graine 1]

Writes `api/var/banc_fluidite_<date>.md` (p50 / p95 before and after, the targets). The real
bench is a real lesson read in `/cout` → `fluidite` (Redouane).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from app.generation.fluidite import (
    BEAT_GAP_MAX_MS,
    FIRST_WORD_P95_MS,
    REACTION_P95_MS,
    percentile,
)
from app.voice.speech import spoken_text

K = 0.1  # every simulated delay scaled down 10 times
ACK_AFTER_S = 1.2  # web/src/lib/lesson/accuse.ts
ACK_PLAY_S = 0.05  # a cached phrase whose sound is already loaded
PAUSE_S = 0.6  # the player's pause after a sentence
TTFT = (0.6, 2.2)  # s: the model's first token (steps and decisions), drawn for each trial
TPS = (120.0, 220.0)  # tokens per second
TTS = (0.6, 2.2)  # s: one sentence said
QUESTIONS = (
    "pourquoi on divise par deux ?",
    "c'est quoi une dérivée ?",
    "je comprends pas",
    "tu peux me montrer un exemple ?",
)


@dataclass
class Result:
    first_word: list[float] = field(default_factory=list)  # s, step written while waited for
    beat_gaps: list[float] = field(default_factory=list)  # s, between two beats of a step
    reaction: list[float] = field(default_factory=list)  # s, end of speech → first reaction
    answer_word: list[float] = field(default_factory=list)  # s, end of speech → answer's word


def _lines(res) -> list[tuple[float, dict]]:
    out, buffer = [], ""
    for chunk in res.iter_text():
        buffer += chunk
        while "\n" in buffer:
            line, buffer = buffer.split("\n", 1)
            if line.strip():
                out.append((time.monotonic(), json.loads(line)))
    if buffer.strip():
        out.append((time.monotonic(), json.loads(buffer)))
    return out


SAID: dict[str, float] = {}  # the text said -> when its voice was ready (monotonic s)


def _said(texts: list[str], t0: float) -> float:
    """When the voices of all these sentences were ready (s after t0; 0: none to say)."""
    times = [SAID.get(spoken_text(t), t0) for t in texts if spoken_text(t)]
    return max(times, default=t0) - t0


def _step(client, sid: str, after: str, result: Result) -> str | None:
    """One step written while the student waits: its first word and its gaps (full scale)."""
    t0 = time.monotonic()
    with client.stream("POST", f"/generation/fil/{sid}/suite/flux", json={"after": after}) as res:
        lines = _lines(res)
    final = lines[-1][1] if lines else {}
    if final.get("type") != "step":
        return None
    step_id = final["step"]["id"]
    whole_at = lines[-1][0] - t0
    client.get(f"/generation/fil/{sid}/voix/{step_id}")  # every voice of the step said
    voice = client.get(f"/generation/fil/{sid}/voix/{step_id}").json()
    says = [b.get("say", "") for b in final["step"]["beats"]]
    beats = len(says)
    # the browser plays a step only with its whole voice (`voicedSteps`): each step received
    # (made of the beats so far, F1, or whole) once the voices of all its beats are there
    ready = [max(whole_at, _said(says, t0))] * beats
    for at, line in lines:
        if line.get("type") != "temps":
            continue
        n = len(line["step"]["beats"])
        when = max(at - t0, _said(says[:n], t0))
        for i in range(n):
            ready[i] = min(ready[i], when)
    for i in range(beats - 2, -1, -1):  # a beat is never played before the one before it
        ready[i] = min(ready[i], ready[i + 1])
    durations = [float(b["duration"]) if b else 0.0 for b in voice.get("beats") or []]
    durations = (durations + [0.0] * beats)[:beats]
    result.first_word.append(ready[0] / K)
    clock = ready[0]
    for i in range(1, beats):
        free = clock + (durations[i - 1] + PAUSE_S) * K
        result.beat_gaps.append(max(0.0, ready[i] - free) / K)
        clock = max(free, ready[i])
    return step_id


def _intervene(client, sid: str, after: str, text: str, result: Result, ack: bool) -> None:
    t0 = time.monotonic()
    with client.stream(
        "POST",
        f"/generation/fil/{sid}/intervention/flux",
        json={"after": after, "text": text, "sentence": ""},
    ) as res:
        lines = _lines(res)
    first = next((at for at, line in lines if line.get("type") == "debut"), None)
    end = lines[-1][0] if lines else time.monotonic()
    if first is None:  # no first sentence early: the answer's voice with the decision
        first = end
    word = (first - t0) / K
    reaction = word
    if ack and _kind(text) and word > ACK_AFTER_S:
        reaction = ACK_AFTER_S + ACK_PLAY_S
    result.answer_word.append(word)
    result.reaction.append(reaction)


def _kind(text: str) -> bool:
    """The kinds acknowledged (web/src/lib/lesson/accuse.ts: questions, requests, « je comprends
    pas »): every sentence of this bench is one."""
    return bool(text.strip())


def run(trials: int = 12, seed: int = 1) -> dict[str, Result]:
    from fastapi.testclient import TestClient

    import app.routes.generation as gen
    from app.config import get_settings
    from app.main import app
    from app.providers import tts as tts_module
    from app.providers.simulated import SimulatedLLM
    from app.providers.tts import FakeTTS

    real = FakeTTS.synthesize
    real_llm = gen.get_llm
    saved = dict(os.environ)
    out: dict[str, Result] = {}
    for label, streamed in (("avant", False), ("apres", True)):
        rng = random.Random(seed)
        result = out[label] = Result()
        # never a real provider nor a real database, whatever the .env says
        os.environ.update(
            {
                "TEMPS_EN_FLUX": "true" if streamed else "false",
                "LLM_PROVIDER": "simule",
                "TTS_PROVIDER": "fake",
                "STT_PROVIDER": "fake",
                "LIVE_ENABLED": "false",
                "DATABASE_URL": "",
                "VOIX_SONIE_LUFS": "0",
                "VOIX_CACHE_DIR": tempfile.mkdtemp(prefix=f"banc-fluidite-{label}-"),
            }
        )
        get_settings.cache_clear()
        llm = SimulatedLLM()
        gen.get_llm = lambda *a, _llm=llm, **k: _llm  # type: ignore[assignment]
        SAID.clear()
        tts_wait = {"s": 1.0}

        async def slow(self, request, _real=real, _wait=tts_wait):
            await asyncio.sleep(_wait["s"] * K)
            out = await _real(self, request)
            SAID.setdefault(request.text, time.monotonic())
            return out

        FakeTTS.synthesize = slow  # type: ignore[method-assign]
        try:
            with TestClient(app) as client:
                for trial in range(trials):
                    llm.ttft_s = rng.uniform(*TTFT) * K
                    llm.tokens_per_s = rng.uniform(*TPS) / K
                    tts_wait["s"] = rng.uniform(*TTS)
                    # every trial says its sentences anew (no cache from the trial before)
                    os.environ["VOIX_CACHE_DIR"] = tempfile.mkdtemp(prefix="banc-fluidite-")
                    get_settings.cache_clear()
                    tts_module._SHARED.clear()
                    gen._CACHES.clear()
                    SAID.clear()
                    res = client.post(
                        "/generation/fil",
                        json={"fil_mode": "expose", "statement": f"Essai {trial} : une pente."},
                    )
                    events = [
                        json.loads(x[5:]) for x in res.text.splitlines() if x.startswith("data:")
                    ]
                    if not events or events[-1].get("status") != "valide":
                        continue
                    sid = events[0]["id"]
                    step = _step(client, sid, "s1", result)
                    if step:
                        _intervene(
                            client, sid, step, QUESTIONS[trial % len(QUESTIONS)], result, streamed
                        )
        finally:  # everything as it was (the bench also runs in pytest)
            FakeTTS.synthesize = real  # type: ignore[method-assign]
            gen.get_llm = real_llm  # type: ignore[assignment]
            os.environ.clear()
            os.environ.update(saved)
            get_settings.cache_clear()
            tts_module._SHARED.clear()
            gen._CACHES.clear()
    return out


def _ms(value: float | None) -> str:
    return "-" if value is None else f"{value * 1000:.0f}"


def report(out: dict[str, Result]) -> str:
    rows = [
        ("1er mot d'une étape écrite pendant l'attente", "first_word"),
        ("attente entre deux temps d'une étape", "beat_gaps"),
        ("fin de parole → 1re réaction", "reaction"),
        ("fin de parole → 1er mot de la réponse", "answer_word"),
    ]
    lines = [
        f"# Banc de fluidité F1 (simulé) — {datetime.now():%d/%m/%Y %H:%M}",
        "",
        "Modèle simulé (1er jeton 0,6 à 2,2 s, 120 à 220 jetons/s), voix simulée (0,6 à 2,2 s "
        "par phrase), délais tirés à chaque essai ; temps en ms, à l'échelle réelle.",
        "",
        "| Mesure | avant p50 | avant p95 | après p50 | après p95 |",
        "|---|---|---|---|---|",
    ]
    for name, key in rows:
        before, after = getattr(out["avant"], key), getattr(out["apres"], key)
        lines.append(
            f"| {name} | {_ms(percentile(before, 50))} | {_ms(percentile(before, 95))} "
            f"| {_ms(percentile(after, 50))} | {_ms(percentile(after, 95))} |"
        )
    after = out["apres"]
    gaps = [g for g in after.beat_gaps if g * 1000 > BEAT_GAP_MAX_MS]
    lines += [
        "",
        f"- Cible 1re réaction p95 < {REACTION_P95_MS / 1000:.1f} s : "
        f"{_ms(percentile(after.reaction, 95))} ms.",
        f"- Cible 1er mot de la réponse p95 < {FIRST_WORD_P95_MS / 1000:.0f} s : "
        f"{_ms(percentile(after.answer_word, 95))} ms.",
        f"- Temps morts de plus d'1 s entre deux temps : {len(gaps)} sur {len(after.beat_gaps)}.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--essais", type=int, default=12)
    parser.add_argument("--graine", type=int, default=1)
    args = parser.parse_args()
    text = report(run(args.essais, args.graine))
    path = (
        Path(__file__).resolve().parents[2]
        / "var"
        / f"banc_fluidite_{datetime.now():%Y%m%d_%H%M}.md"
    )
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(text)
    print(f"Rapport : {path}")


if __name__ == "__main__":
    main()
