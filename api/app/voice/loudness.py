"""P2 (feedback 92): every sentence said at the same loudness, as it enters the voice cache.

`ffmpeg loudnorm` in two passes (EBU R128): the first measures the integrated loudness, the
true peak and the range; the second applies one linear gain (`linear=true`: the voice keeps its
dynamics, the timings of the words do not move) towards VOIX_SONIE_LUFS (−16 LUFS by default)
with a true peak at −1.5 dBTP at most. The audio keeps its format and its sample rate (WAV in
16-bit PCM, MP3 re-encoded at 128 kb/s).

Never stops a lesson: no ffmpeg, a silent or too short sound, an ffmpeg error or a timeout give
the audio back unchanged (logged once for a missing ffmpeg). A silent WAV (the fake voice of
the tests) is seen by the code and never sent to ffmpeg.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import shutil
import struct
import subprocess

log = logging.getLogger(__name__)

TARGET_LUFS = -16.0
TRUE_PEAK_DBTP = -1.5
LOUDNESS_RANGE = 11.0
TIMEOUT_S = 20.0
SILENT_LUFS = -60.0  # quieter than this: silence or noise, left as it is
MP3_BITRATE = "128k"
_warned = False


def available() -> bool:
    return shutil.which("ffmpeg") is not None


def _silent_wav(audio: bytes) -> bool:
    """A 16-bit PCM WAV whose samples are all zero (the fake voice): nothing to normalize."""
    if audio[:4] != b"RIFF" or audio[8:12] != b"WAVE":
        return False
    i = 12
    while i + 8 <= len(audio):
        kind, size = audio[i : i + 4], struct.unpack("<I", audio[i + 4 : i + 8])[0]
        if kind == b"data":
            return not any(audio[i + 8 : i + 8 + size])
        i += 8 + size + (size & 1)
    return False


async def _ffmpeg(args: list[str], audio: bytes) -> tuple[int, bytes, str]:
    # Run in a thread, not with asyncio subprocesses: on Windows, uvicorn's selector event loop
    # cannot start subprocesses (NotImplementedError, an empty message), which made every live
    # sentence fail once ffmpeg was installed (trial of 12/12 17 h 45)
    try:
        done = await asyncio.to_thread(
            subprocess.run,
            ["ffmpeg", "-hide_banner", "-nostats", *args],
            input=audio,
            capture_output=True,
            timeout=TIMEOUT_S,
        )
    except subprocess.TimeoutExpired as error:
        raise TimeoutError(f"ffmpeg over {TIMEOUT_S} s") from error
    return done.returncode or 0, done.stdout, done.stderr.decode("utf-8", "replace")


def _filter(target: float) -> str:
    return f"loudnorm=I={target:g}:TP={TRUE_PEAK_DBTP:g}:LRA={LOUDNESS_RANGE:g}"


def _measured(stderr: str) -> dict | None:
    """The JSON block `loudnorm` prints at the end of its pass (print_format=json)."""
    found = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr)
    if not found:
        return None
    try:
        return json.loads(found.group(0))
    except ValueError:
        return None


def _rate(stderr: str) -> str:
    found = re.search(r"Audio: [^\n]*?(\d{4,6}) Hz", stderr)
    return found.group(1) if found else "24000"


async def measure(audio: bytes, target: float = TARGET_LUFS) -> dict | None:
    """The first pass: `input_i` (integrated loudness, LUFS), `input_tp` (true peak, dBTP),
    `input_lra`, `input_thresh`, `target_offset`, and the sample rate (`rate`)."""
    if not available():
        return None
    code, _, err = await _ffmpeg(
        ["-i", "pipe:0", "-af", _filter(target) + ":print_format=json", "-f", "null", "-"],
        audio,
    )
    found = _measured(err) if code == 0 else None
    if found is not None:
        found["rate"] = _rate(err)
    return found


async def loudness(audio: bytes) -> float | None:
    """The integrated loudness of a sound (LUFS), None when it cannot be measured."""
    found = await measure(audio)
    try:
        return float(found["input_i"]) if found else None
    except (TypeError, ValueError):
        return None


def _number(found: dict, key: str) -> float | None:
    try:
        value = float(found[key])
    except (KeyError, TypeError, ValueError):
        return None
    return value if value == value and abs(value) != float("inf") else None


async def normalize(audio: bytes, mime_type: str, target: float = TARGET_LUFS) -> bytes:
    """The audio at `target` LUFS (true peak −1.5 dBTP at most), same format; unchanged when it
    cannot be done (see the module docstring)."""
    global _warned
    if not audio or _silent_wav(audio):
        return audio
    if not available():
        if not _warned:
            log.warning("voice loudness: ffmpeg not found, sentences kept as said")
            _warned = True
        return audio
    try:
        found = await measure(audio, target)
        values = {k: _number(found or {}, k) for k in ("input_i", "input_tp", "input_lra")}
        thresh = _number(found or {}, "input_thresh")
        if found is None or any(v is None for v in values.values()) or thresh is None:
            return audio  # too short or silent: nothing measured
        if values["input_i"] < SILENT_LUFS:
            return audio
        if abs(values["input_i"] - target) < 0.3 and values["input_tp"] <= TRUE_PEAK_DBTP:
            return audio  # already there
        second = (
            f"{_filter(target)}:measured_I={values['input_i']:g}:measured_TP={values['input_tp']:g}"
            f":measured_LRA={values['input_lra']:g}:measured_thresh={thresh:g}"
            f":offset={_number(found, 'target_offset') or 0:g}:linear=true"
        )
        mp3 = mime_type == "audio/mpeg"
        codec = (
            ["-c:a", "libmp3lame", "-b:a", MP3_BITRATE, "-f", "mp3"]
            if mp3
            else ["-c:a", "pcm_s16le", "-f", "wav"]
        )
        code, out, err = await _ffmpeg(
            ["-i", "pipe:0", "-af", second, "-ar", found["rate"], "-map_metadata", "-1"]
            + codec
            + ["pipe:1"],
            audio,
        )
        if code != 0 or not out:
            log.warning("voice loudness: ffmpeg failed (%s)", err.strip().splitlines()[-1:])
            return audio
        if not mp3:
            out = _fixed_wav(out)
        return out
    except Exception as error:  # noqa: BLE001 - never a sentence lost for its loudness
        log.warning("voice loudness: %s", repr(error))
        return audio


def _fixed_wav(data: bytes) -> bytes:
    """ffmpeg writing a WAV to a pipe cannot seek back: its RIFF and data sizes are left at
    0xFFFFFFFF. They are written here (the player and `wav_duration` read them)."""
    if data[:4] != b"RIFF":
        return data
    out = bytearray(data)
    out[4:8] = struct.pack("<I", len(out) - 8)
    i = 12
    while i + 8 <= len(out):
        kind = bytes(out[i : i + 4])
        size = struct.unpack("<I", out[i + 4 : i + 8])[0]
        if kind == b"data":
            out[i + 4 : i + 8] = struct.pack("<I", len(out) - i - 8)
            break
        i += 8 + size + (size & 1)
    return bytes(out)


MIME = {"mp3": "audio/mpeg", "wav": "audio/wav"}


async def normalize_cache(folder, target: float = TARGET_LUFS, say=print) -> tuple[int, int, int]:
    """`cli normaliser`: every sentence of the cache folder brought to `target` (no call to a
    provider): (normalized, already at the target or nothing to do, failed). A sentence already
    done at this target (`sonie` in its `.json`) is skipped; the audio is replaced whole
    (written beside, then renamed), its metadata last."""
    from pathlib import Path

    folder = Path(folder)
    done = kept = failed = 0
    for meta_path in sorted(folder.glob("*.json")):
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            ext = str(meta["ext"])
        except (OSError, ValueError, KeyError, TypeError):
            failed += 1
            continue
        audio_path = meta_path.with_suffix(f".{ext}")
        if meta.get("sonie") == target or not audio_path.is_file() or ext not in MIME:
            kept += 1
            continue
        audio = audio_path.read_bytes()
        out = await normalize(audio, MIME[ext], target)
        if out is not audio:
            tmp = audio_path.with_suffix(f".{ext}.tmp")
            tmp.write_bytes(out)
            tmp.replace(audio_path)
            done += 1
        else:
            kept += 1  # silent, too short or already at the target
        meta["sonie"] = target
        meta_path.write_text(json.dumps(meta, ensure_ascii=False), "utf-8")
    say(f"Normalisées : {done}, inchangées : {kept}, illisibles : {failed} ; dossier : {folder}")
    return done, kept, failed
