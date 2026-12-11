"""Q1 (« entendre »): the recordings of the corpus (docs/recette/audio/<dossier>/NN.wav).

- `uv run python -m app.generation.audio_oral <dossier>`: checks, locally and without any
  network, that each file is the sentence of its number: the length of the speech (energy
  above a threshold) against the number of syllables of the sentence, for the files as they are
  and shifted by one or two (a shift shows as a better correlation elsewhere than at 0), and
  each file read (mono, rate, silence before and after);
- `--reel` (run by Redouane, ≈ 0,01 $ for 40 files): each file transcribed by the configured
  speech recognition (STT_PROVIDER=mistral: Voxtral, through the adaptation module), then the
  word error rate and whether the direct order survives; the transcripts are written to
  `transcriptions.json` in the folder (read by the e2e `oral-audio.spec.ts`).

The voices are never committed (`docs/recette/audio/**/*.wav` is ignored by git).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import re
import statistics
import struct
import sys
import wave
from pathlib import Path

from app.generation import corpus_oral
from app.generation import orders as direct
from app.generation.traces import flat_words, word_error_rate

FRAME_S = 0.02
_rx = re.compile  # a regular expression (never Python evaluation)
_VOWELS = _rx(r"[aeiouy]+")  # a pattern of ours (syllables, roughly)


def syllables(text: str) -> int:
    return sum(len(_VOWELS.findall(w)) or 1 for w in flat_words(text))


def speech(path: Path) -> dict:
    """The file read: length, rate, channels, the speech found on the energy, its edges."""
    with wave.open(str(path)) as w:
        rate, channels, width, n = (
            w.getframerate(),
            w.getnchannels(),
            w.getsampwidth(),
            w.getnframes(),
        )
        raw = w.readframes(n)
    if width != 2:
        return {"secondes": n / rate, "erreur": f"échantillons de {width * 8} bits (16 attendus)"}
    samples = struct.unpack(f"<{n * channels}h", raw)[::channels]
    win = max(1, int(rate * FRAME_S))
    rms = [
        math.sqrt(sum(x * x for x in samples[i : i + win]) / win) / 32768
        for i in range(0, max(1, len(samples) - win), win)
    ]
    peak = max(rms or [0.0])
    threshold = max(0.02, peak * 0.12)
    loud = [i for i, v in enumerate(rms) if v > threshold]
    if not loud:
        return {"secondes": n / rate, "taux": rate, "voies": channels, "erreur": "silence"}
    return {
        "secondes": round(n / rate, 2),
        "taux": rate,
        "voies": channels,
        "parole": round((loud[-1] - loud[0] + 1) * FRAME_S, 2),
        "avant": round(loud[0] * FRAME_S, 2),
        "apres": round((len(rms) - loud[-1]) * FRAME_S, 2),
        "pic": round(peak, 3),
    }


def _corr(x: list[float], y: list[float]) -> float:
    if len(x) < 3:
        return 0.0
    mx, my = statistics.mean(x), statistics.mean(y)
    num = sum((a - mx) * (b - my) for a, b in zip(x, y, strict=True))
    den = math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))
    return num / den if den else 0.0


def sentences() -> dict[str, str]:
    return {e["audio"]: e["texte"] for e in corpus_oral.load() if "audio" in e}


def recordings(folder: Path) -> list[tuple[str, Path]]:
    """(number, file) for NN.wav and NN-prenom.wav, in order."""
    out = []
    for p in sorted(folder.glob("*.wav")):
        m = re.match(r"^(\d\d)(?:-[\w-]+)?$", p.stem)
        if m:
            out.append((m.group(1), p))
    return out


def check(folder: Path, out=None) -> dict:
    """The local check of the alignment file / sentence (no network)."""
    out = out or sys.stdout
    said = sentences()
    rows = [(n, p, speech(p)) for n, p in recordings(folder) if n in said]
    kept = [(n, s) for n, _, s in rows if "parole" in s]
    numbers = [n for n, _ in kept]
    lengths = [s["parole"] for _, s in kept]
    by_shift = {}
    for shift in (-2, -1, 0, 1, 2):
        pairs = []
        for n, length in zip(numbers, lengths, strict=True):
            other = f"{int(n) + shift:02d}"
            if other in said:
                pairs.append((syllables(said[other]), length))
        by_shift[shift] = round(_corr([a for a, _ in pairs], [b for _, b in pairs]), 3)
    best = max(by_shift, key=lambda k: by_shift[k]) if by_shift else 0
    for n, p, s in rows:
        flag = f" ← {s['erreur']}" if "erreur" in s else ""
        print(
            f"{p.name:12} {s.get('secondes', 0):5.2f} s, parole {s.get('parole', 0):4.2f} s "
            f"(avant {s.get('avant', 0):.2f}, après {s.get('apres', 0):.2f}), "
            f"{syllables(said[n]):2d} syllabes | {said[n]}{flag}",
            file=out,
        )
    print(
        "\nCorrélation durée de parole / syllabes selon le décalage : "
        + ", ".join(f"{k:+d} → {v}" for k, v in by_shift.items()),
        file=out,
    )
    aligned = best == 0 and by_shift.get(0, 0) >= 0.4
    print(
        "Alignement fichier / phrase : "
        + ("cohérent (le meilleur accord est sans décalage)" if aligned else "DOUTEUX"),
        file=out,
    )
    return {
        "fichiers": len(rows),
        "decalages": by_shift,
        "aligne": aligned,
        "erreurs": [p.name for _, p, s in rows if "erreur" in s],
    }


async def transcribe(folder: Path, out=None) -> dict:
    """`--reel`: each file through the configured speech recognition (paid with Voxtral)."""
    from app.providers.stt import STTRequest, get_stt

    out = out or sys.stdout
    said = sentences()
    stt = get_stt()
    texts: dict[str, str] = {}
    rows = []
    cost = 0.0
    for n, p in recordings(folder):
        if n not in said:
            continue
        got = await stt.transcribe(STTRequest(p.read_bytes(), "audio/wav", "fr"))
        cost += got.cost_usd
        texts[p.name] = got.text
        want, heard = direct.match(said[n]), direct.match(got.text)
        rows.append((p.name, word_error_rate(said[n], got.text), want == heard, want))
        print(f"{p.name:12} TEM {rows[-1][1]:5.0%} | {said[n]} → {got.text}", file=out)
    (folder / "transcriptions.json").write_text(
        json.dumps(texts, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    orders = [r for r in rows if r[3] is not None]
    mean = statistics.mean([r[1] for r in rows]) if rows else 0.0
    print(
        f"\n{len(rows)} fichiers, TEM moyen {mean:.1%}, ordres directs qui survivent "
        f"{sum(r[2] for r in orders)}/{len(orders)}, ordre à tort "
        f"{sum(1 for r in rows if r[3] is None and not r[2])}, coût {cost:.4f} $ "
        f"({stt.name})",
        file=out,
    )
    return {"fichiers": len(rows), "tem": mean, "cout_usd": cost}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Enregistrements du corpus oral")
    parser.add_argument("dossier", help="docs/recette/audio/<dossier>")
    parser.add_argument("--reel", action="store_true", help="transcrire avec Voxtral (payant)")
    args = parser.parse_args(argv)
    folder = Path(args.dossier)
    if not folder.is_dir():
        print(f"Dossier introuvable : {folder}")
        return 2
    found = check(folder)
    if args.reel:
        asyncio.run(transcribe(folder))
    return 0 if found["aligne"] and not found["erreurs"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
