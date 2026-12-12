"""Trial of 12/12 17 h 45: on Windows every live sentence failed with an empty message once
ffmpeg was installed (asyncio subprocesses not supported by the selector loop). Loudness must
never lose a sentence, whatever ffmpeg raises."""

import asyncio
import io
import wave

from app.voice import loudness


def _tone_wav() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x10\x27" * 16000)
    return buf.getvalue()


def test_any_ffmpeg_error_keeps_the_sentence(monkeypatch):
    async def broken(args, audio):
        raise NotImplementedError

    monkeypatch.setattr(loudness, "available", lambda: True)
    monkeypatch.setattr(loudness, "_ffmpeg", broken)
    audio = _tone_wav()
    assert asyncio.run(loudness.normalize(audio, "audio/wav")) == audio


def test_ffmpeg_runs_in_a_thread_not_an_asyncio_subprocess(monkeypatch):
    seen = {}

    def fake_run(cmd, input, capture_output, timeout):  # noqa: A002
        seen["cmd"] = cmd

        class Done:
            returncode, stdout, stderr = 0, b"out", b""

        return Done()

    monkeypatch.setattr(loudness.subprocess, "run", fake_run)
    monkeypatch.setattr(
        asyncio, "create_subprocess_exec", lambda *a, **k: (_ for _ in ()).throw(AssertionError)
    )
    code, out, err = asyncio.run(loudness._ffmpeg(["-version"], b""))
    assert (code, out, err) == (0, b"out", "") and seen["cmd"][0] == "ffmpeg"
