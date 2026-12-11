"""Q1: the recordings of the corpus, checked locally (synthetic files: never a real voice)."""

import asyncio
import io
import json
import math
import struct
import wave

from app.generation import audio_oral


def _wav(path, speech_s: float, rate: int = 16000) -> None:
    silence = [0] * int(0.5 * rate)
    tone = [int(8000 * math.sin(2 * math.pi * 220 * i / rate)) for i in range(int(speech_s * rate))]
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack(f"<{len(silence) * 2 + len(tone)}h", *silence, *tone, *silence))


def _folder(tmp_path, shift: int = 0):
    said = audio_oral.sentences()
    numbers = sorted(said)[:12]
    for i, n in enumerate(numbers):
        source = numbers[min(len(numbers) - 1, max(0, i + shift))]
        _wav(tmp_path / f"{n}.wav", 0.11 * audio_oral.syllables(said[source]) + 0.1)
    return tmp_path


def test_aligned_files_are_told_aligned(tmp_path) -> None:
    out = io.StringIO()
    found = audio_oral.check(_folder(tmp_path), out)
    assert found["fichiers"] == 12 and found["aligne"] and not found["erreurs"]
    assert found["decalages"][0] > 0.9


def test_shifted_files_are_doubtful(tmp_path) -> None:
    found = audio_oral.check(_folder(tmp_path, shift=1), io.StringIO())
    assert not found["aligne"]


def test_transcribed_with_the_configured_recognition(tmp_path) -> None:
    folder = _folder(tmp_path)
    found = asyncio.run(audio_oral.transcribe(folder, io.StringIO()))  # STT_PROVIDER=fake
    assert found["fichiers"] == 12 and found["cout_usd"] == 0
    texts = json.loads((folder / "transcriptions.json").read_text(encoding="utf-8"))
    assert len(texts) == 12
    assert audio_oral.main([str(tmp_path / "absent")]) == 2
