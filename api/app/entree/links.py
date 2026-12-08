"""S10b: any link the student pastes, told apart then read (shared by the routes and `comparer`).

| The link aims at...                       | What happens                                       |
| a YouTube video                           | `video.read_video` (the link goes to Gemini)       |
| a video or audio file (`video/*`...)      | downloaded, `video.read_media` (Gemini file API)   |
| a document (PDF, image, Word, slides...)  | downloaded (20 MB), `files.load`: the usual reading |
| an HTML page                              | its main text (`web.page_document`)                |

All through `web` (public addresses only, every redirect checked). Counted time: a flat
LIEN_VIDEO_FORFAIT_MIN for a video (0 when its summary is cached), LIEN_TEXTE_FORFAIT_MIN for a
text.
"""

import asyncio
import os
import tempfile
from pathlib import Path

from app.config import Settings
from app.entree import video, web
from app.entree.files import Document, load
from app.providers.llm import LLMProvider
from app.providers.registry import ModelSpec


def rules_of(settings: Settings) -> video.Rules:
    return video.Rules(
        max_s=settings.video_duree_max_min * 60,
        fps=settings.video_fps,
        resolution=settings.video_resolution,
        flat_min=settings.lien_video_forfait_min,
    )


def cache_of(settings: Settings) -> video.VideoCache:
    return video.VideoCache(Path(settings.video_cache_dir))


def kind_of(target: web.Target) -> str:
    """What the student is told the link is: "video", "audio", "document" or "page"."""
    if target.kind == "media":
        return "audio" if target.audio else "video"
    return target.kind


async def open_target(url: str, settings: Settings, **kw) -> web.Opened:
    return await web.open_link(
        url,
        doc_max=settings.entree_taille_max_mo * 1024 * 1024,
        media_max=settings.lien_media_max_mo * 1024 * 1024,
        **kw,
    )


async def document_of(opened: web.Opened, settings: Settings, pages: str = "") -> Document:
    """The Document of a page or a document given by its link (errors: InputError)."""
    target = opened.target
    if target.kind == "page":
        return web.page_document(target.url, target.ctype, opened.text)
    doc = await asyncio.to_thread(
        load,
        opened.data,
        max_bytes=settings.entree_taille_max_mo * 1024 * 1024,
        max_pages=settings.entree_pages_max,
        ask_pages=settings.entree_pages_demande,
        pages=pages,
        name=target.name,
    )
    doc.url = target.url
    return doc


def media_info(target: web.Target, settings: Settings) -> video.Info:
    """What a video or audio file will count, before it is launched (its duration is known
    only once downloaded)."""
    cached = cache_of(settings).known(target.url)
    return video.Info(
        id="",
        url=target.url,
        title=target.name,
        duration_s=None,
        cached=cached,
        counted_minutes=rules_of(settings).counted_minutes(cached),
        kind=kind_of(target),
    )


async def read_media_link(
    target: web.Target,
    settings: Settings,
    *,
    spec: ModelSpec,
    llm: LLMProvider,
    start: str = "",
    end: str = "",
    lesson: str = "",
    **kw,
) -> video.VideoReading:
    """A video or audio file: downloaded, summed up (cache or Gemini), deleted here."""
    folder = Path(settings.lien_media_dir or tempfile.gettempdir()) / "griboard-media"
    path, digest = await web.download_media(
        target.url, folder, media_max=settings.lien_media_max_mo * 1024 * 1024, **kw
    )
    try:
        return await video.read_media(
            path,
            digest,
            url=target.url,
            mime_type=target.ctype,
            name=target.name,
            start=start,
            end=end,
            spec=spec,
            llm=llm,
            cache=cache_of(settings),
            rules=rules_of(settings),
            lesson=lesson,
        )
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
