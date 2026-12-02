"""S10: a public YouTube video -> a structured summary (Gemini) -> the same reading.

- The link is sent to Gemini (ROLE_VIDEO, through the adapter module): nothing is downloaded
  here, no unofficial subtitle tool. Low resolution (VIDEO_RESOLUTION), few frames (VIDEO_FPS,
  ≈ 1 every 5 to 10 s), VIDEO_DUREE_MAX_MIN minutes at most: beyond, the student chooses an
  extract (start and end, in seconds). Prompt: docs/PROMPT_VIDEO.md.
- The summary is kept per video and extract (`VideoCache`, files in VIDEO_CACHE_DIR): a video
  already read costs nothing. The cache is shared between students (the video is public).
- Counted time (S10b, decision of 02/12/2026): a flat LIEN_VIDEO_FORFAIT_MIN minutes of the
  student's time per video read, whatever its length; nothing for a video in the cache. Quotas
  come with block J: the minutes are only recorded with the cost of the lesson and shown.
- S10c: an audio file bounded like a video (60 min at most, its first hour when longer): its
  duration read in the file (MP3, WAV, M4A), an MP3 or WAV cut here, another format asked to
  Gemini by its offsets (to confirm by a measure).
- S10b: a video or audio file given by its link (`read_media`): downloaded by `web`, sent to
  Gemini through its file API (the adapter module), summed up like a YouTube video, then deleted
  at Gemini and here. The summary is kept per fingerprint of the file.
- Before the reading (`info`): the title (YouTube oEmbed) and the duration, from the YouTube
  Data API when YOUTUBE_API_KEY is set, else the `duration` of the public watch page (schema.org
  markup); unknown: the student is told « jusqu'à … ».
- Fallback: a private, unlisted or refused video: a message and « colle la transcription ».
"""

import asyncio
import hashlib
import json
import logging
import re
import struct
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from app.entree import web
from app.entree.files import Document, InputError
from app.entree.office import plain
from app.generation.journal import CallRecord
from app.providers.llm import LLMMessage, LLMProvider, UploadedFile, VideoPart, request_for
from app.providers.registry import ModelSpec, cost

PROMPT_FILE = Path(__file__).resolve().parents[3] / "docs" / "PROMPT_VIDEO.md"
VIDEO_MARK = "Tu regardes une vidéo de cours envoyée par un élève"  # the simulated LLM knows it
SUMMARY_MAX_TOKENS = 8000
ID = r"[A-Za-z0-9_-]{11}"
HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
    "www.youtube-nocookie.com",
    "youtube-nocookie.com",
}
PASTE = "Colle la transcription de la vidéo ci-dessous."


class VideoError(InputError):
    pass


def _fail(message: str, code: str, status: int = 422) -> VideoError:
    return VideoError(status, f"{message} {PASTE}", code)


def video_id(url: str) -> str | None:
    """The id of a YouTube link (watch, youtu.be, shorts, embed, live), or None."""
    try:
        parts = urlsplit(url.strip())
    except ValueError:
        return None
    host = (parts.hostname or "").lower()
    if parts.scheme not in ("http", "https") or host not in HOSTS:
        return None
    if host == "youtu.be":
        cand = parts.path.strip("/").split("/")[0]
    elif parts.path == "/watch":
        cand = (parse_qs(parts.query).get("v") or [""])[0]
    else:
        m = re.match(r"/(?:shorts|embed|live|v)/([^/?#]+)", parts.path)
        cand = m.group(1) if m else ""
    return cand if re.fullmatch(ID, cand) else None


def watch_url(vid: str) -> str:
    return f"https://www.youtube.com/watch?v={vid}"


def iso_seconds(text: str) -> int | None:
    """ "PT1H2M5S" -> 3725."""
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", text.strip())
    if not m or not any(m.groups()):
        return None
    d, h, mi, s = (int(g or 0) for g in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + s


def clock(seconds: int) -> str:
    h, rest = divmod(int(seconds), 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def parse_clock(text: str) -> int | None:
    """ "12:30" / "1:02:03" / "90" -> seconds."""
    text = text.strip()
    if not text:
        return None
    if not re.fullmatch(r"\d{1,3}(:\d{1,2}){0,2}", text):
        raise InputError(422, "Écris le moment comme « 12:30 » (minutes:secondes).", "extrait")
    out = 0
    for part in text.split(":"):
        out = out * 60 + int(part)
    return out


@dataclass(frozen=True)
class Rules:
    """The settings of a video reading (`.env`)."""

    max_s: int = 3600
    fps: float = 0.15
    resolution: str = "MEDIA_RESOLUTION_LOW"
    flat_min: int = 5  # S10b: minutes of the student's time per video read (0 when cached)

    def counted_minutes(self, cached: bool) -> int:
        return 0 if cached else self.flat_min


@dataclass
class Extract:
    start_s: int = 0
    end_s: int | None = None

    def length(self, duration: int | None) -> int | None:
        end = self.end_s if self.end_s is not None else duration
        return None if end is None else max(0, end - self.start_s)

    def whole(self, duration: int | None) -> bool:
        """S10c: the extract is the whole file (known to be no longer than its end)."""
        if self.start_s:
            return False
        return self.end_s is None or (duration is not None and self.end_s >= duration)

    @property
    def key(self) -> str:
        return f"{self.start_s}-{'' if self.end_s is None else self.end_s}"


def extract_for(duration: int | None, start: str, end: str, rules: Rules) -> Extract:
    """The extract read: the whole video when short enough, else the student's choice."""
    ex = Extract(parse_clock(start) or 0, parse_clock(end))
    if ex.end_s is not None and ex.end_s <= ex.start_s:
        raise InputError(422, "La fin de l'extrait doit venir après son début.", "extrait")
    if duration is not None and ex.start_s >= duration:
        raise InputError(422, f"Cette vidéo dure {clock(duration)}.", "extrait")
    if duration is not None and ex.end_s is not None and ex.end_s > duration:
        ex.end_s = None
    length = ex.length(duration)
    if length is not None and length > rules.max_s:
        raise InputError(
            413,
            f"Cette vidéo dure {clock(length)} ; j'en lis {rules.max_s // 60} minutes au plus. "
            "Choisis un extrait (début et fin).",
            "duree_max",
        )
    if length is None and ex.end_s is None:  # unknown duration: the first hour at most
        ex.end_s = ex.start_s + rules.max_s
    return ex


@dataclass
class Info:
    """What the student sees before launching a video."""

    id: str
    url: str
    title: str = ""
    duration_s: int | None = None
    kind: str = "youtube"  # S10b: "youtube", "video" / "audio" (a file), "document", "page"
    cached: bool = False
    counted_minutes: int = 0  # for the extract read (0 when cached)
    needs_extract: bool = False

    def public(self) -> dict:
        return asdict(self)


# --- the cache ----------------------------------------------------------------------------------


@dataclass
class Summary:
    id: str
    extract: str
    title: str
    text: str
    duration_s: int  # of the extract read
    cost_usd: float = 0.0  # paid once, by the first reading


class VideoCache:
    """Summaries kept per video and extract (JSON files; shared: the videos are public)."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def _path(self, vid: str, extract: Extract) -> Path:
        key = hashlib.sha256(f"{vid}|{extract.key}".encode()).hexdigest()[:24]
        return self.folder / f"{key}.json"

    def get(self, vid: str, extract: Extract) -> Summary | None:
        path = self._path(vid, extract)
        if not path.is_file():
            return None
        try:
            return Summary(**json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError):
            return None

    def _alias(self, url: str) -> Path:
        return self.folder / f"lien-{hashlib.sha256(url.encode()).hexdigest()[:24]}.json"

    def remember(self, url: str, key: str, extract: Extract) -> None:
        """S10b: a file link -> the summary of its file (its fingerprint is known only once
        downloaded): « déjà lue » before launching."""
        self.folder.mkdir(parents=True, exist_ok=True)
        data = {"key": key, "start_s": extract.start_s, "end_s": extract.end_s}
        self._alias(url).write_text(json.dumps(data), encoding="utf-8")

    def known(self, url: str) -> bool:
        try:
            data = json.loads(self._alias(url).read_text(encoding="utf-8"))
            return self.get(data["key"], Extract(data["start_s"], data["end_s"])) is not None
        except (OSError, ValueError, KeyError, TypeError):
            return False

    def put(self, summary: Summary, extract: Extract) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self._path(summary.id, extract)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(summary), ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)


# --- before the reading -------------------------------------------------------------------------


async def _json(url: str, **kw) -> dict:
    client = kw.pop("client", None) or web.guarded_client(kw.get("resolver", web.resolve))
    try:
        res = await client.get(url, headers={"user-agent": web.user_agent()})
        if res.status_code != 200:
            return {}
        return res.json()
    except Exception:  # noqa: BLE001 - only a title / duration is missing
        return {}
    finally:
        await client.aclose()


async def metadata(vid: str, api_key: str = "", **kw) -> tuple[str, int | None]:
    """(title, duration in seconds or None) of a public video; ("", None) when unknown.
    A private or deleted video has no oEmbed: VideoError."""
    if api_key:
        data = await _json(
            "https://www.googleapis.com/youtube/v3/videos?part=contentDetails,snippet,status"
            f"&id={vid}&key={api_key}",
            **kw,
        )
        items = data.get("items") or []
        if data and not items:
            raise _fail("Cette vidéo n'est pas publique ou n'existe plus.", "privee")
        if items:
            item = items[0]
            if (item.get("status") or {}).get("privacyStatus") not in (None, "public"):
                raise _fail("Cette vidéo n'est pas publique.", "privee")
            title = (item.get("snippet") or {}).get("title", "")
            return title, iso_seconds((item.get("contentDetails") or {}).get("duration", ""))
    oembed = await _json(f"https://www.youtube.com/oembed?format=json&url={watch_url(vid)}", **kw)
    if not oembed:
        raise _fail("Je n'arrive pas à ouvrir cette vidéo (privée ou supprimée ?).", "privee")
    duration = None
    try:
        _, _, page = await web.fetch(watch_url(vid), **kw)
        m = re.search(r'itemprop="duration"\s+content="(P[^"]+)"', page)
        duration = iso_seconds(m.group(1)) if m else None
    except InputError:
        pass
    return str(oembed.get("title", ""))[:200], duration


# --- the reading --------------------------------------------------------------------------------


def video_prompt(path: Path = PROMPT_FILE) -> str:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    _, sep, body = text.partition("\n---\n")
    return (body if sep else text).strip() + "\n"


@dataclass
class VideoReading:
    doc: Document
    summary: Summary
    cached: bool
    counted_minutes: int
    records: list[CallRecord] = field(default_factory=list)


def _seconds_read(text: str, fallback: int) -> int:
    m = re.search(r"Durée lue\s*:\s*(\d{1,3}(?::\d{1,2}){1,2})", text)
    if m:
        try:
            return parse_clock(m.group(1)) or fallback
        except InputError:
            return fallback
    return fallback


async def _summarize(
    key: str,
    part: VideoPart,
    extract: Extract,
    *,
    title: str,
    duration: int | None,
    spec: ModelSpec,
    llm: LLMProvider,
    cache: VideoCache,
    rules: Rules,
    lesson: str,
) -> tuple[Summary, list[CallRecord]]:
    """A new summary by `llm` (one call), kept in the cache under `key`."""
    span = f"de {clock(extract.start_s)}" + (
        f" à {clock(extract.end_s)}" if extract.end_s is not None else " à la fin"
    )
    if not part.clip:
        span = "en entier"
    message = LLMMessage("user", f"Résume la vidéo ({span}) selon tes règles.", videos=(part,))
    request = request_for(spec, video_prompt(), [message])
    request = replace(
        request,
        max_tokens=min(request.max_tokens, SUMMARY_MAX_TOKENS),
        media_resolution=rules.resolution,
        json=False,
    )
    try:
        resp = await llm.complete(request)
    except Exception as exc:  # noqa: BLE001 - refused, private, too long: said to the student
        raise _fail(
            "Je n'ai pas pu regarder cette vidéo (privée, non répertoriée ou refusée).", "lecture"
        ) from exc
    text = resp.text.strip()
    if not text or text.startswith("HORS SUJET"):
        raise _fail("Cette vidéo ne ressemble pas à un cours.", "hors_sujet")
    length = extract.length(duration) or rules.max_s
    record = CallRecord(
        lesson=lesson,
        role="lecture:video",
        model=spec.name,
        model_id=spec.id,
        attempt=f"video:{clock(length)}",
        step="lecture",
        input_tokens=resp.usage.input_tokens,
        cache_read_tokens=resp.usage.cache_read_tokens,
        cache_write_tokens=resp.usage.cache_write_tokens,
        output_tokens=resp.usage.output_tokens,
        thinking_tokens=resp.usage.thinking_tokens,
        cost_usd=round(cost(spec, resp.usage), 6),
        ttft_s=round(resp.ttft_s, 3),
        total_s=round(resp.total_s, 3),
        outcome="ok",
    )
    summary = Summary(key, extract.key, title, text, _seconds_read(text, length), record.cost_usd)
    cache.put(summary, extract)
    return summary, [record]


def _reading(
    summary: Summary, records: list[CallRecord], url: str, title: str, rules: Rules
) -> VideoReading:
    doc = plain(summary.text, kind="video", name=summary.title or title, label="résumé de la vidéo")
    doc.url = url
    cached = not records
    return VideoReading(doc, summary, cached, rules.counted_minutes(cached), records)


async def read_video(
    vid: str,
    extract: Extract,
    *,
    title: str,
    duration: int | None,
    spec: ModelSpec,
    llm: LLMProvider,
    cache: VideoCache,
    rules: Rules,
    lesson: str = "",
) -> VideoReading:
    """The summary of a YouTube video (from the cache, or by `llm`), as a Document to read."""
    summary = cache.get(vid, extract)
    records: list[CallRecord] = []
    if summary is None:
        part = VideoPart(watch_url(vid), extract.start_s, extract.end_s, rules.fps)
        summary, records = await _summarize(
            vid, part, extract, title=title, duration=duration, spec=spec, llm=llm, cache=cache,
            rules=rules, lesson=lesson,
        )  # fmt: skip
    url = watch_url(vid) + (f"&t={extract.start_s}s" if extract.start_s else "")
    return _reading(summary, records, url, title, rules)


# --- S10b: a video or audio file given by its link ---------------------------------------------

POLL_S = 2.0  # the file API: its state asked every POLL_S seconds while PROCESSING
PROCESSING_MAX_S = 600.0
log = logging.getLogger(__name__)


def mp4_seconds(path: Path) -> int | None:
    """The duration of an MP4 / MOV / M4A file (its `mvhd` box), None when not found."""
    try:
        with path.open("rb") as fh:
            return _mp4_box(fh, path.stat().st_size, b"moov")
    except (OSError, ValueError, struct.error):
        return None


def _mp4_box(fh, end: int, want: bytes) -> int | None:
    while fh.tell() + 8 <= end:
        start = fh.tell()
        size, kind = struct.unpack(">I4s", fh.read(8))
        if size == 1:
            size = struct.unpack(">Q", fh.read(8))[0]
        elif size == 0:
            size = end - start
        if size < 8:
            return None
        if kind == want == b"moov":
            return _mp4_box(fh, start + size, b"mvhd")
        if kind == want == b"mvhd":
            version = fh.read(4)[0]
            if version == 1:
                fh.read(16)
                scale, length = struct.unpack(">IQ", fh.read(12))
            else:
                fh.read(8)
                scale, length = struct.unpack(">II", fh.read(8))
            return round(length / scale) if scale else None
        fh.seek(start + size)
    return None


# --- S10c: an audio file bounded like a video -----------------------------------------------------

# MPEG audio layer III: kbit/s by bitrate index, for MPEG-1 and for MPEG-2 / 2.5
_MP3_RATES = {
    1: (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320),
    2: (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160),
}
_MP3_HZ = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000), 0: (11025, 12000, 8000)}


def _mp3_start(fh) -> int:
    """Where the audio starts (after an ID3v2 tag)."""
    head = fh.read(10)
    if len(head) == 10 and head[:3] == b"ID3":
        size = (head[6] << 21) | (head[7] << 14) | (head[8] << 7) | head[9]
        return 10 + size + (10 if head[5] & 0x10 else 0)
    return 0


def mp3_seconds(path: Path) -> tuple[int, int] | None:
    """The duration of an MP3 file and where its audio starts: the frame count of its Xing /
    Info header (variable rate), else its size over the rate of its first frame."""
    try:
        size = path.stat().st_size
        with path.open("rb") as fh:
            start = _mp3_start(fh)
            fh.seek(start)
            data = fh.read(4096)
    except OSError:
        return None
    for i in range(len(data) - 4):
        b = data[i : i + 4]
        if b[0] != 0xFF or (b[1] & 0xE0) != 0xE0 or (b[1] >> 1) & 3 != 1:  # layer III only
            continue
        version = (b[1] >> 3) & 3  # 3: MPEG-1, 2: MPEG-2, 0: MPEG-2.5
        rate_i, hz_i = b[2] >> 4, (b[2] >> 2) & 3
        if version == 1 or rate_i in (0, 15) or hz_i == 3:
            continue
        kbps = _MP3_RATES[1 if version == 3 else 2][rate_i]
        hz = _MP3_HZ[version][hz_i]
        mono = (b[3] >> 6) == 3
        side = (17 if mono else 32) if version == 3 else (9 if mono else 17)
        tag = data[i + 4 + side : i + 4 + side + 12]
        if tag[:4] in (b"Xing", b"Info") and len(tag) == 12 and tag[7] & 1:
            frames = struct.unpack(">I", tag[8:12])[0]
            return round(frames * (1152 if version == 3 else 576) / hz), start + i
        return round((size - start - i) * 8 / (kbps * 1000)), start + i
    return None


def wav_seconds(path: Path) -> tuple[int, int, int, int] | None:
    """A WAV file: (duration, byte rate, block align, offset of the size of its `data`)."""
    try:
        with path.open("rb") as fh:
            if fh.read(12)[8:12] != b"WAVE":
                return None
            rate = align = 0
            while True:
                head = fh.read(8)
                if len(head) < 8:
                    return None
                kind, size = head[:4], struct.unpack("<I", head[4:])[0]
                if kind == b"fmt ":
                    fmt = fh.read(size)
                    rate, align = struct.unpack("<I", fmt[8:12])[0], fmt[12] | fmt[13] << 8
                    continue
                if kind == b"data":
                    if not rate:
                        return None
                    return round(size / rate), rate, max(1, align), fh.tell() - 4
                fh.seek(size + (size & 1), 1)
    except (OSError, IndexError, struct.error):
        return None


def audio_seconds(path: Path, mime_type: str) -> int | None:
    """The duration of an audio file when its format tells it (MP3, WAV, M4A / MP4)."""
    if mime_type in ("audio/mpeg", "audio/mp3"):
        found = mp3_seconds(path)
        return found[0] if found else None
    if mime_type in ("audio/wav", "audio/x-wav", "audio/wave"):
        wav = wav_seconds(path)
        return wav[0] if wav else None
    if mime_type in ("audio/mp4", "audio/m4a", "audio/x-m4a", "audio/aac"):
        return mp4_seconds(path)
    return None


def cut_audio(path: Path, mime_type: str, seconds: int) -> bool:
    """Keep only the first `seconds` of an MP3 or WAV file (in place, the local copy that is
    deleted after the reading); False for another format (the extract is asked to Gemini)."""
    if mime_type in ("audio/mpeg", "audio/mp3"):
        found = mp3_seconds(path)
        if not found or found[0] <= seconds:
            return found is not None
        duration, start = found
        keep = start + (path.stat().st_size - start) * seconds // duration
        with path.open("r+b") as fh:
            fh.truncate(keep)  # a decoder skips the last partial frame
        return True
    wav = wav_seconds(path) if mime_type in ("audio/wav", "audio/x-wav", "audio/wave") else None
    if wav is None:
        return False
    duration, rate, align, size_at = wav
    if duration <= seconds:
        return True
    data = rate * seconds // align * align
    with path.open("r+b") as fh:
        fh.seek(size_at)
        fh.write(struct.pack("<I", data))
        end = size_at + 4 + data
        fh.truncate(end)
        fh.seek(4)
        fh.write(struct.pack("<I", end - 8))
    return True


def media_extract(duration: int | None, start: str, end: str, rules: Rules) -> Extract:
    """The extract of a file: the student's choice, else the whole file up to the maximum (a
    longer or unknown one: its first VIDEO_DUREE_MAX_MIN minutes, said in the summary)."""
    try:
        return extract_for(duration, start, end, rules)
    except InputError as err:
        if err.code != "duree_max" or start.strip() or end.strip():
            raise
        return Extract(0, rules.max_s)


async def _active(llm: LLMProvider, file: UploadedFile) -> UploadedFile:
    waited = 0.0
    while file.state == "PROCESSING":
        if waited >= PROCESSING_MAX_S:
            raise _fail("Cette vidéo met trop de temps à être préparée.", "lecture")
        await asyncio.sleep(POLL_S)
        waited += POLL_S
        file = await llm.file_state(file.name)
    if file.state != "ACTIVE":
        raise _fail("Je n'ai pas pu ouvrir ce fichier vidéo.", "lecture")
    return file


async def read_media(
    path: Path,
    digest: str,
    *,
    url: str,
    mime_type: str,
    name: str,
    start: str = "",
    end: str = "",
    spec: ModelSpec,
    llm: LLMProvider,
    cache: VideoCache,
    rules: Rules,
    lesson: str = "",
) -> VideoReading:
    """The summary of a video or audio file (from the cache by its fingerprint, or Gemini
    through its file API). The file is deleted at Gemini as soon as the summary is made (the
    caller deletes the local one)."""
    audio = mime_type.startswith("audio/")
    if audio:  # S10c: bounded like a video (was: sent whole)
        duration = await asyncio.to_thread(audio_seconds, path, mime_type)
    else:
        duration = await asyncio.to_thread(mp4_seconds, path)
    extract = media_extract(duration, start, end, rules)
    clip = not audio
    if audio and not extract.whole(duration):
        # an MP3 or WAV cut here (its first part); another format: its offsets to Gemini
        cut_here = extract.start_s == 0 and extract.end_s is not None
        if not (cut_here and await asyncio.to_thread(cut_audio, path, mime_type, extract.end_s)):
            clip = True
    key = f"file:{digest}"
    summary = cache.get(key, extract)
    records: list[CallRecord] = []
    if summary is None:
        stored = await llm.upload_file(path, mime_type, name or "video")
        try:
            stored = await _active(llm, stored)
            fps = 0.0 if audio else rules.fps  # an audio file: offsets only, no frames
            part = VideoPart(stored.uri, extract.start_s, extract.end_s, fps, mime_type, clip=clip)
            summary, records = await _summarize(
                key, part, extract, title=name, duration=duration, spec=spec, llm=llm,
                cache=cache, rules=rules, lesson=lesson,
            )  # fmt: skip
        finally:
            try:
                await llm.delete_file(stored.name)
            except Exception:  # noqa: BLE001 - kept 48 h at most by Gemini anyway
                log.warning("media file %s not deleted at the provider", stored.name)
    cache.remember(url, key, extract)
    return _reading(summary, records, url, name, rules)


def estimate_tokens(seconds: int, rules: Rules) -> int:
    """Rough input tokens of a video read (doc « Media resolution »: 70 tokens per frame at low
    resolution, 25 tokens per second of audio)."""
    return int(seconds * (rules.fps * 70 + 25))
