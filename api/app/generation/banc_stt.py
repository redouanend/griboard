"""STT1: the bench of the recognition in a stream (Soniox, Voxtral Realtime).

Each recording of the corpus (`docs/recette/audio/<dossier>/NN.wav`, never committed) is
streamed **at the speed of speech** to each provider, as the browser does (PCM 16 kHz mono,
chunks of 100 ms), followed by 1.5 s of silence (the provider decides the end of the speech
there, as with a microphone). For each file: the text, its word error rate against the
sentence, whether the direct order survives, and the **delay from the end of the speech
(energy of the recording) to the final text**. Target: < 0.5 s.

- `uv run python -m app.generation.banc_stt ..\\docs\\recette\\audio\\redouane-pc`: simulated
  (no network, no cost): checks the files and the output;
- `--reel` (run by Redouane): the real providers, through the adaptation module
  (`STT_PROVIDER` given here, keys of the `.env`); refused above `--budget` (0.10 $ by default,
  estimated from the seconds sent: Soniox ≈ 0.006 $, Voxtral ≈ 0.025 $ for 40 files).

The results are written to `banc-stt-<fournisseur>.json` in the folder (text, no voice; kept
local like `transcriptions.json`).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import struct
import sys
import wave
from pathlib import Path
from typing import Any

from app.generation import orders as direct
from app.generation.audio_oral import recordings, sentences, speech
from app.generation.traces import word_error_rate
from app.providers.stt_flux import (
    MISTRAL_FLUX_PRICE_PER_MIN,
    RATE,
    SONIOX_PRICE_PER_MIN,
    MistralFluxSTT,
    SonioxSTT,
)

TAIL_S = 1.5  # silence after the recording
PROVIDERS = {"soniox": SONIOX_PRICE_PER_MIN, "mistral-flux": MISTRAL_FLUX_PRICE_PER_MIN}
TARGET_MS = 500


def pcm16k(path: Path) -> bytes:
    """The recording as PCM 16 bits mono 16 kHz (first channel; linear interpolation), plus
    the silence of the end."""
    with wave.open(str(path)) as w:
        rate, channels, width, n = (
            w.getframerate(),
            w.getnchannels(),
            w.getsampwidth(),
            w.getnframes(),
        )
        raw = w.readframes(n)
    if width != 2:
        raise ValueError(f"{path.name}: {width * 8}-bit samples (16 expected)")
    samples = struct.unpack(f"<{n * channels}h", raw)[::channels]
    if rate != RATE:
        step = rate / RATE
        out = []
        pos = 0.0
        while pos < len(samples) - 1:
            i = int(pos)
            frac = pos - i
            out.append(int(samples[i] * (1 - frac) + samples[i + 1] * frac))
            pos += step
        samples = tuple(out)
    samples = (*samples, *([0] * int(TAIL_S * RATE)))
    return struct.pack(f"<{len(samples)}h", *samples)


def _pct(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(p * len(ordered)))]


async def bench(
    folder: Path,
    provider: str,
    stt: Any,
    out=None,
    pace: float = 1.0,
) -> dict:
    """Every recording of the folder through `stt` (a `LimitedSTT`, or an adapter in tests)."""
    out = out or sys.stdout
    said = sentences()
    rows = []
    for n, path in recordings(folder):
        if n not in said:
            continue
        found = speech(path)
        if "parole" not in found:
            print(f"{path.name:12} ignoré : {found.get('erreur')}", file=out)
            continue
        speech_end = found["secondes"] - found["apres"]
        run = await stt.run(pcm16k(path), pace)
        delay_ms = None if run.final_s is None else round((run.final_s - speech_end) * 1000)
        wer = word_error_rate(said[n], run.text)
        want, heard = direct.match(said[n]), direct.match(run.text)
        rows.append(
            {
                "fichier": path.name,
                "attendu": said[n],
                "texte": run.text,
                "tem": round(wer, 3),
                "ordre_garde": want == heard,
                "ordre": want is not None,
                "fin_parole_s": round(speech_end, 2),
                "final_ms": delay_ms,
                "premier_s": None if run.first_text_s is None else round(run.first_text_s, 2),
                "par_fournisseur": run.by_provider,
                "secondes": round(run.audio_s, 2),
                "cout_usd": run.cost_usd,
            }
        )
        print(
            f"{path.name:12} TEM {wer:5.0%} | fin → texte final {delay_ms} ms"
            f"{'' if run.by_provider else ' (fin par le silence)'} | {said[n]} → {run.text}",
            file=out,
        )
    delays = [r["final_ms"] for r in rows if r["final_ms"] is not None]
    orders = [r for r in rows if r["ordre"]]
    result = {
        "fournisseur": provider,
        "fichiers": len(rows),
        "tem": round(statistics.mean([r["tem"] for r in rows]), 4) if rows else None,
        "final_ms_p50": statistics.median(delays) if delays else None,
        "final_ms_p95": _pct(delays, 0.95),
        "sous_cible": sum(1 for d in delays if d < TARGET_MS),
        "fin_par_fournisseur": sum(1 for r in rows if r["par_fournisseur"]),
        "ordres_gardes": sum(1 for r in orders if r["ordre_garde"]),
        "ordres": len(orders),
        "secondes": round(sum(r["secondes"] for r in rows), 1),
        "cout_usd": round(sum(r["cout_usd"] for r in rows), 5),
        "lignes": rows,
    }
    print(
        f"\n{provider} : {len(rows)} fichiers, TEM moyen {result['tem'] or 0:.1%}, "
        f"fin de parole → texte final p50 {result['final_ms_p50']} ms, "
        f"p95 {result['final_ms_p95']} ms, "
        f"sous {TARGET_MS} ms {result['sous_cible']}/{len(delays)}, "
        f"fin donnée par le fournisseur {result['fin_par_fournisseur']}/{len(rows)}, "
        f"ordres directs gardés {result['ordres_gardes']}/{len(orders)}, "
        f"{result['secondes']} s envoyées, coût {result['cout_usd']:.4f} $",
        file=out,
    )
    return result


def estimate(folder: Path, providers: list[str]) -> float:
    """The cost of the bench, from the seconds that will be sent."""
    said = sentences()
    seconds = 0.0
    for n, path in recordings(folder):
        if n in said:
            with wave.open(str(path)) as w:
                seconds += w.getnframes() / w.getframerate() + TAIL_S
    return sum(seconds / 60 * PROVIDERS[p] for p in providers)


# --- simulated providers (no network): the expected sentence, a word every 0.25 s ---------


class _FakeSocket:
    """A provider that answers with the expected sentence: provisional words while the audio
    comes, then the end 0.3 s after the last loud chunk."""

    def __init__(self, provider: str, sentence: str) -> None:
        self.provider = provider
        self.words = sentence.split()
        self.inbox: asyncio.Queue[str] = asyncio.Queue()
        self.heard = 0  # chunks of voice received
        self.quiet = 0
        self.emitted = 0  # words sent as deltas (Voxtral)
        self.ended = False

    async def send(self, message: str | bytes) -> None:
        if self.provider == "soniox":
            if isinstance(message, bytes):
                self._audio(message)
            elif message == "":
                self.inbox.put_nowait(json.dumps({"tokens": [], "finished": True}))
            elif "finalize" in message:
                self._end("<fin>")
            return
        msg = json.loads(message)
        if msg.get("type") == "input_audio.append":
            import base64

            self._audio(base64.b64decode(msg["audio"]))
        elif msg.get("type") == "input_audio.end":
            text = " ".join(self.words)
            self.inbox.put_nowait(json.dumps({"type": "transcription.done", "text": text}))

    def _audio(self, chunk: bytes) -> None:
        loud = any(abs(v) > 600 for v in struct.unpack(f"<{len(chunk) // 2}h", chunk))
        if loud:
            self.heard, self.quiet = self.heard + 1, 0
            k = min(len(self.words), self.heard * 2 // 5 + 1)
            if self.provider == "soniox":
                tokens = [{"text": " ".join(self.words[:k]), "is_final": False}]
                self.inbox.put_nowait(json.dumps({"tokens": tokens}))
            elif k > self.emitted:
                self._delta(k)
        elif self.heard:
            self.quiet += 1
            if self.quiet == 3 and not self.ended:
                self._end("<end>")

    def _delta(self, k: int) -> None:
        words = " ".join(self.words[self.emitted : k])
        delta = words if not self.emitted else f" {words}"
        self.emitted = k
        self.inbox.put_nowait(json.dumps({"type": "transcription.text.delta", "text": delta}))

    def _end(self, marker: str) -> None:
        if self.ended:  # the words are already final: only the marker
            if self.provider == "soniox":
                self.inbox.put_nowait(json.dumps({"tokens": [{"text": marker, "is_final": True}]}))
            return
        self.ended = True
        if self.provider == "soniox":
            text = " ".join(self.words)
            tokens = [{"text": text, "is_final": True}, {"text": marker, "is_final": True}]
            self.inbox.put_nowait(json.dumps({"tokens": tokens}))
        else:
            if self.emitted < len(self.words):
                self._delta(len(self.words))
            self.inbox.put_nowait(json.dumps({"type": "turn.end", "time_s": 0}))

    async def recv(self) -> str:
        return await self.inbox.get()

    async def close(self) -> None:
        return None


def simulated(provider: str, folder: Path) -> Any:
    """An adapter of `provider` whose socket answers with the sentence of each file in turn."""
    said = sentences()
    queue = [said[n] for n, _ in recordings(folder) if n in said]

    async def connect(url: str, headers: dict[str, str]) -> _FakeSocket:
        return _FakeSocket(provider, queue.pop(0) if queue else "")

    if provider == "soniox":
        return SonioxSTT("simule", connect=connect)
    return MistralFluxSTT("simule", connect=connect)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Banc de la reconnaissance en flux (STT1)")
    parser.add_argument("dossier", help="docs/recette/audio/<dossier>")
    parser.add_argument(
        "--fournisseur", choices=[*PROVIDERS, "tous"], default="tous", help="par défaut : tous"
    )
    parser.add_argument("--reel", action="store_true", help="les vrais fournisseurs (payant)")
    parser.add_argument("--budget", type=float, default=0.10, help="plafond en dollars")
    args = parser.parse_args(argv)
    folder = Path(args.dossier)
    if not folder.is_dir():
        print(f"Dossier introuvable : {folder}")
        return 2
    providers = list(PROVIDERS) if args.fournisseur == "tous" else [args.fournisseur]
    if not recordings(folder):
        print(f"Aucun enregistrement NN.wav dans {folder}")
        return 2
    cost = estimate(folder, providers)
    print(f"Coût estimé : {cost:.4f} $ ({', '.join(providers)})")
    if args.reel and cost > args.budget:
        print(f"Au-dessus du budget ({args.budget:.2f} $) : rien n'est envoyé.")
        return 3

    async def run_all() -> None:
        from app.config import get_settings
        from app.providers.stt import build_stt

        for provider in providers:
            if args.reel:
                settings = get_settings().model_copy(update={"stt_provider": provider})
                stt: Any = build_stt(settings)
            else:
                stt = simulated(provider, folder)
            found = await bench(folder, provider, stt)
            name = f"banc-stt-{provider}{'' if args.reel else '-simule'}.json"
            (folder / name).write_text(
                json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8"
            )

    asyncio.run(run_all())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
