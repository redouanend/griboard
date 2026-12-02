"""S10: a public YouTube video -> a structured summary (Gemini) -> the same reading.

- The link is sent to Gemini (ROLE_VIDEO, through the adapter module): nothing is downloaded
  here, no unofficial subtitle tool. Low resolution (VIDEO_RESOLUTION), few frames (VIDEO_FPS,
  ≈ 1 every 5 to 10 s), VIDEO_DUREE_MAX_MIN minutes at most: beyond, the student chooses an
  extract (start and end, in seconds). Prompt: docs/PROMPT_VIDEO.md.
- The summary is kept per video and extract (`VideoCache`, files in VIDEO_CACHE_DIR): a video
  already read costs nothing. The cache is shared between students (the video is public).
- Counted time (decision of 02/12/2026): ≈ VIDEO_MINUTES_PAR_TRANCHE minute of the student's
  time per VIDEO_TRANCHE_MIN minutes of video read; nothing for a video in the cache. Quotas come
  with block J: the minutes are only recorded with the cost of the lesson and shown.
- Before the reading (`info`): the title (YouTube oEmbed) and the duration, from the YouTube
  Data API when YOUTUBE_API_KEY is set, else the `duration` of the public watch page (schema.org
  markup); unknown: the student is told « jusqu'à … ».
- Fallback: a private, unlisted or refused video: a message and « colle la transcription ».
"""

import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from app.entree import web
from app.entree.files import Document, InputError
from app.entree.office import plain
from app.generation.journal import CallRecord
from app.providers.llm import LLMMessage, LLMProvider, VideoPart, request_for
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
    minutes_per_slice: int = 1
    slice_min: int = 5

    def counted_minutes(self, seconds: int) -> int:
        """Minutes of the student's time for `seconds` of video read."""
        if seconds <= 0:
            return 0
        return math.ceil(seconds / (self.slice_min * 60)) * self.minutes_per_slice


@dataclass
class Extract:
    start_s: int = 0
    end_s: int | None = None

    def length(self, duration: int | None) -> int | None:
        end = self.end_s if self.end_s is not None else duration
        return None if end is None else max(0, end - self.start_s)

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
        res = await client.get(url, headers={"user-agent": web.USER_AGENT})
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


def video_message(vid: str, extract: Extract, rules: Rules) -> LLMMessage:
    part = VideoPart(watch_url(vid), extract.start_s, extract.end_s, rules.fps)
    span = f"de {clock(extract.start_s)}" + (
        f" à {clock(extract.end_s)}" if extract.end_s is not None else " à la fin"
    )
    return LLMMessage("user", f"Résume la vidéo ({span}) selon tes règles.", videos=(part,))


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
    """The summary of a video (from the cache, or by `llm`), as a Document to read."""
    summary = cache.get(vid, extract)
    records: list[CallRecord] = []
    cached = summary is not None
    if summary is None:
        request = request_for(spec, video_prompt(), [video_message(vid, extract, rules)])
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
                "Je n'ai pas pu regarder cette vidéo (privée, non répertoriée ou refusée).",
                "lecture",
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
        records.append(record)
        summary = Summary(
            vid, extract.key, title, text, _seconds_read(text, length), record.cost_usd
        )
        cache.put(summary, extract)
    doc = plain(summary.text, kind="video", name=summary.title or title, label="résumé de la vidéo")
    doc.url = watch_url(vid) + (f"&t={extract.start_s}s" if extract.start_s else "")
    minutes = 0 if cached else rules.counted_minutes(summary.duration_s)
    return VideoReading(doc, summary, cached, minutes, records)


def estimate_tokens(seconds: int, rules: Rules) -> int:
    """Rough input tokens of a video read (doc « Media resolution »: 70 tokens per frame at low
    resolution, 25 tokens per second of audio)."""
    return int(seconds * (rules.fps * 70 + 25))
