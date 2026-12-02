"""S10b: any link (a document, a video or audio file, a video site), the flat time per link,
the Gemini file API (simulated: no real call)."""

import asyncio
import io
import json
import struct
from pathlib import Path

import httpx2 as httpx
import pytest
from PIL import Image

from app.config import Settings
from app.entree import links, store, video, web
from app.entree.files import InputError
from app.providers import simulated
from app.providers.gemini_llm import GeminiLLM, video_part
from app.providers.llm import VideoPart
from app.providers.registry import get_registry
from app.providers.simulated import SimulatedLLM
from tests.test_s09 import pdf_with_text

PUBLIC = "93.184.216.34"
MB = 1024 * 1024


async def _resolve(host: str, port: int) -> list[str]:
    return {"interne.test": ["10.0.0.7"]}.get(host, [PUBLIC])


def _client(routes: dict[str, httpx.Response]) -> httpx.AsyncClient:
    def handler(request: httpx.Request) -> httpx.Response:
        res = routes[str(request.url)]
        try:  # a fresh answer each time (a link is opened, then downloaded)
            return httpx.Response(res.status_code, headers=res.headers, content=res.content)
        except httpx.ResponseNotRead:  # streamed: served once
            return res

    return httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False)


def _box(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(payload), kind) + payload


def mp4(seconds: int) -> bytes:
    """A tiny MP4: its `moov` (with the duration) after its data, like most files."""
    mvhd = _box(b"mvhd", b"\0" * 12 + struct.pack(">II", 600, seconds * 600) + b"\0" * 80)
    return _box(b"ftyp", b"isom\0\0\0\0isom") + _box(b"mdat", b"\0" * 2000) + _box(b"moov", mvhd)


def png() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (400, 300), "white").save(out, "PNG")
    return out.getvalue()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        video_cache_dir=str(tmp_path / "cache"),
        lien_media_dir=str(tmp_path / "media"),
        lien_media_max_mo=1,
        entree_taille_max_mo=1,
    )


class Watching(SimulatedLLM):
    """The simulated Gemini, keeping the requests it got."""

    requests: list = []

    async def complete(self, request):
        type(self).requests.append(request)
        return await super().complete(request)


def _open(url: str, routes: dict, settings: Settings) -> web.Opened:
    return asyncio.run(links.open_target(url, settings, client=_client(routes), resolver=_resolve))


def _media(target: web.Target, routes: dict, settings: Settings, **kw) -> video.VideoReading:
    spec = get_registry().get("gemini-flash")
    return asyncio.run(
        links.read_media_link(
            target,
            settings,
            spec=spec,
            llm=Watching(),
            client=_client(routes),
            resolver=_resolve,
            **kw,
        )  # fmt: skip
    )


@pytest.fixture(autouse=True)
def _fast(monkeypatch):
    monkeypatch.setattr(video, "POLL_S", 0.0)
    Watching.requests = []
    simulated.DELETED.clear()


# --- what a link aims at -------------------------------------------------------------------------


def test_kinds_from_the_announced_type_then_the_extension():
    kind = lambda url, ctype: (web.target_of(url, ctype) or web.Target("", "?", "", "")).kind  # noqa: E731
    assert kind("https://a.test/x", "text/html") == "page"
    assert kind("https://a.test/td.pdf", "application/pdf") == "document"
    assert kind("https://a.test/f", "image/png") == "document"
    assert kind("https://a.test/c.mp4", "video/mp4") == "media"
    assert kind("https://a.test/c.mp3", "application/octet-stream") == "media"
    assert kind("https://a.test/td.docx", "application/octet-stream") == "document"
    assert kind("https://a.test/x.zip", "application/zip") == "?"
    assert web.target_of("https://a.test/c%20b.mp3", "").ctype == "audio/mpeg"
    assert web.target_of("https://a.test/c%20b.mp3", "").name == "c b.mp3"


def test_a_link_to_a_pdf(settings):
    url = "https://cours.test/td/derivees.pdf"
    data = pdf_with_text(["Exercice 1. Calcule la dérivée de x^2 + 3x." * 8])
    routes = {url: httpx.Response(200, headers={"content-type": "application/pdf"}, content=data)}
    opened = _open(url, routes, settings)
    assert opened.target.kind == "document" and opened.target.name == "derivees.pdf"
    doc = asyncio.run(links.document_of(opened, settings))
    assert doc.kind == "pdf" and doc.url == url and "Exercice 1" in doc.pages[0].text


def test_a_link_to_an_image(settings):
    url = "https://cours.test/photo"
    routes = {url: httpx.Response(200, headers={"content-type": "image/png"}, content=png())}
    doc = asyncio.run(links.document_of(_open(url, routes, settings), settings))
    assert doc.kind == "image" and doc.pages[0].image is not None and doc.url == url


def test_a_document_too_big_is_refused(settings):
    url = "https://cours.test/gros.pdf"
    big = b"%PDF-" + b"0" * (MB + 10)
    routes = {url: httpx.Response(200, headers={"content-type": "application/pdf"}, content=big)}
    with pytest.raises(InputError) as err:
        _open(url, routes, settings)
    assert err.value.status == 413 and "dépasse 1 Mo" in str(err.value)


def test_a_redirect_to_a_private_address_is_refused(settings):
    url = "https://cours.test/video.mp4"
    routes = {url: httpx.Response(302, headers={"location": "http://interne.test/v.mp4"})}
    with pytest.raises(web.WebError) as err:
        _open(url, routes, settings)
    assert err.value.code == "adresse_privee"


def test_a_video_site_page_without_text_asks_for_the_transcription(settings):
    url = "https://vimeo.com/123456"
    html = (
        "<html><head><title>Cours</title><meta property='og:type' content='video.other'>"
        "</head><body><main><h1>Les dérivées</h1><div id='player'></div></main></body></html>"
    )
    routes = {url: httpx.Response(200, headers={"content-type": "text/html"}, text=html)}
    opened = _open(url, routes, settings)
    with pytest.raises(web.WebError) as err:
        asyncio.run(links.document_of(opened, settings))
    assert err.value.code == "video_site"
    assert str(err.value) == (
        "Je ne peux pas lire cette vidéo depuis ce site : colle sa transcription, "
        "ou envoie le fichier vidéo."
    )
    # with its text (a transcription shown on the page): read like any page
    words = "La dérivée mesure la pente de la tangente en un point de la courbe. " * 8
    routes[url] = httpx.Response(
        200, headers={"content-type": "text/html"}, text=html.replace("</h1>", f"</h1><p>{words}")
    )
    doc = asyncio.run(links.document_of(_open(url, routes, settings), settings))
    assert doc.kind == "web" and "tangente" in doc.pages[0].text


# --- a video or audio file ------------------------------------------------------------------------


def test_a_link_to_an_mp4(settings):
    url = "https://cours.test/derivee.mp4"
    routes = {url: httpx.Response(200, headers={"content-type": "video/mp4"}, content=mp4(1200))}
    target = _open(url, routes, settings).target
    assert target.kind == "media" and links.kind_of(target) == "video"
    assert links.media_info(target, settings).counted_minutes == 5  # announced before launch
    got = _media(target, routes, settings)
    assert got.doc.kind == "video" and got.doc.name == "derivee.mp4" and got.doc.url == url
    assert got.counted_minutes == 5 and got.records[0].role == "lecture:video"
    part = Watching.requests[0].messages[0].videos[0]
    assert part.mime_type == "video/mp4" and part.url.startswith("https://simule.test/files/")
    assert (part.start_s, part.end_s, part.fps) == (0, None, 0.15)  # 20 min: the whole file
    # the file is gone, at Gemini and here
    assert simulated.DELETED == [part.url.removeprefix("https://simule.test/")]
    assert not any(Path(settings.lien_media_dir, "griboard-media").iterdir())
    # read again by anyone: from the cache, 0 min
    assert links.media_info(target, settings).cached
    again = _media(target, routes, settings)
    assert again.cached and again.counted_minutes == 0 and len(Watching.requests) == 1


def test_a_long_mp4_is_read_for_its_first_hour(settings):
    url = "https://cours.test/long.mp4"
    routes = {url: httpx.Response(200, headers={"content-type": "video/mp4"}, content=mp4(5400))}
    assert video.mp4_seconds  # the duration is read in the file itself
    _media(_open(url, routes, settings).target, routes, settings)
    part = Watching.requests[0].messages[0].videos[0]
    assert (part.start_s, part.end_s) == (0, 3600)
    _media(_open(url, routes, settings).target, routes, settings, start="1:00:00", end="1:20:00")
    part = Watching.requests[1].messages[0].videos[0]
    assert (part.start_s, part.end_s) == (3600, 4800)


def test_mp4_duration(tmp_path: Path):
    path = tmp_path / "v.mp4"
    path.write_bytes(mp4(754))
    assert video.mp4_seconds(path) == 754
    path.write_bytes(b"not a video at all")
    assert video.mp4_seconds(path) is None


def test_a_link_to_an_mp3(settings):
    url = "https://radio.test/podcast/episode-12.mp3"
    routes = {
        url: httpx.Response(
            200, headers={"content-type": "application/octet-stream"}, content=b"ID3" + b"\0" * 500
        )
    }
    target = _open(url, routes, settings).target
    assert links.kind_of(target) == "audio" and target.ctype == "audio/mpeg"
    got = _media(target, routes, settings)
    assert got.counted_minutes == 5
    part = Watching.requests[0].messages[0].videos[0]
    # S10c: its duration cannot be read: its first hour is asked by its offsets, no frames
    assert part.mime_type == "audio/mpeg" and part.clip and part.end_s == 3600
    assert video_part(part) == {
        "fileData": {"mimeType": "audio/mpeg", "fileUri": part.url},
        "videoMetadata": {"endOffset": "3600s"},
    }
    assert len(simulated.DELETED) == 1


def test_a_media_file_too_big(settings):
    url = "https://cours.test/gros.mp4"
    announced = httpx.Response(
        200, headers={"content-type": "video/mp4", "content-length": str(5 * MB)}, content=b""
    )
    with pytest.raises(InputError) as err:
        _open(url, {url: announced}, settings)
    assert err.value.status == 413 and "envoie le fichier vidéo" in str(err.value)

    async def chunks():  # no Content-Length: stopped while downloading
        for _ in range(20):
            yield b"\0" * (100 * 1024)

    silent = httpx.Response(200, headers={"content-type": "video/mp4"}, content=chunks())
    target = web.Target(url, "media", "video/mp4", "gros.mp4")
    with pytest.raises(InputError) as err:
        _media(target, {url: silent}, settings)
    assert err.value.code == "taille"
    assert not any(Path(settings.lien_media_dir, "griboard-media").iterdir())
    assert not simulated.DELETED  # nothing was sent


def test_the_file_is_deleted_at_gemini_even_when_the_summary_fails(settings, monkeypatch):
    async def refuse(self, request):
        raise RuntimeError("400 INVALID_ARGUMENT")

    monkeypatch.setattr(Watching, "complete", refuse)
    url = "https://cours.test/c.mp4"
    routes = {url: httpx.Response(200, headers={"content-type": "video/mp4"}, content=mp4(60))}
    with pytest.raises(InputError) as err:
        _media(web.Target(url, "media", "video/mp4", "c.mp4"), routes, settings)
    assert err.value.code == "lecture" and len(simulated.DELETED) == 1


# --- Gemini's file API (REST shape, no network) ----------------------------------------------


def test_gemini_upload_state_and_delete(tmp_path: Path):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        url = str(request.url)
        if url.endswith("/upload/v1beta/files"):
            return httpx.Response(200, headers={"x-goog-upload-url": "https://up.test/s1"})
        if url == "https://up.test/s1":
            file = {"name": "files/abc", "uri": "https://g.test/files/abc", "state": "PROCESSING",
                    "mimeType": "video/mp4"}  # fmt: skip
            return httpx.Response(200, json={"file": file})
        if request.method == "GET":
            return httpx.Response(200, json={"name": "files/abc", "uri": "u", "state": "ACTIVE"})
        return httpx.Response(200, json={})

    path = tmp_path / "v.mp4"
    path.write_bytes(mp4(30))
    llm = GeminiLLM("k", "https://g.test", transport=httpx.MockTransport(handler))

    async def run():
        stored = await llm.upload_file(path, "video/mp4", "cours.mp4")
        state = await llm.file_state(stored.name)
        await llm.delete_file(stored.name)
        return stored, state

    stored, state = asyncio.run(run())
    assert stored.name == "files/abc" and stored.state == "PROCESSING" and state.state == "ACTIVE"
    start, send, ask, delete = seen
    assert start.headers["x-goog-upload-protocol"] == "resumable"
    assert start.headers["x-goog-upload-command"] == "start"
    assert start.headers["x-goog-upload-header-content-length"] == str(path.stat().st_size)
    assert start.headers["x-goog-upload-header-content-type"] == "video/mp4"
    assert json.loads(start.content) == {"file": {"display_name": "cours.mp4"}}
    assert send.headers["x-goog-upload-command"] == "upload, finalize"
    assert send.headers["x-goog-upload-offset"] == "0"
    assert str(ask.url) == "https://g.test/v1beta/files/abc"
    assert delete.method == "DELETE" and str(delete.url) == "https://g.test/v1beta/files/abc"
    part = VideoPart("https://g.test/files/abc", 0, 600, 0.15, "video/mp4")
    assert video_part(part) == {
        "fileData": {"mimeType": "video/mp4", "fileUri": "https://g.test/files/abc"},
        "videoMetadata": {"endOffset": "600s", "fps": 0.15},
    }


# --- the routes -----------------------------------------------------------------------------------


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app

    for key, value in {
        "LLM_PROVIDER": "simule",
        "TTS_PROVIDER": "fake",
        "DATABASE_URL": "",
        "VIDEO_CACHE_DIR": str(tmp_path / "video"),
        "LIEN_MEDIA_DIR": str(tmp_path / "media"),
    }.items():
        monkeypatch.setenv(key, value)
    routes = {
        "https://cours.test/c.mp4": lambda: httpx.Response(
            200, headers={"content-type": "video/mp4"}, content=mp4(600)
        ),
        "https://cours.test/td.pdf": lambda: httpx.Response(
            200,
            headers={"content-type": "application/pdf"},
            content=pdf_with_text(["Exercice 1. Calcule 2 + 2, puis justifie." * 8]),
        ),
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return routes[str(request.url)]()

    async def public(host, port, resolver=None):
        return [PUBLIC]

    monkeypatch.setattr(web, "checked_addresses", public)
    monkeypatch.setattr(
        web,
        "guarded_client",
        lambda resolver=None: httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )
    get_settings.cache_clear()
    store._UPLOADS.clear()
    try:
        yield TestClient(app)
    finally:
        get_settings.cache_clear()
        store._UPLOADS.clear()


def test_route_info_says_what_the_link_is(client):
    info = client.post("/entree/lien/info", json={"lien": "https://cours.test/c.mp4"}).json()
    assert info["kind"] == "video" and info["counted_minutes"] == 5 and not info["cached"]
    info = client.post("/entree/lien/info", json={"lien": "https://cours.test/td.pdf"}).json()
    assert info["kind"] == "document" and info["counted_minutes"] == 0 and info["title"] == "td.pdf"


def test_route_reads_a_document_and_a_video_file(client):
    body = client.post("/entree/lien", json={"lien": "https://cours.test/td.pdf"}).json()
    assert body["status"] == "lu" and body["kind"] == "pdf" and body["minutes"] == 0
    assert body["url"] == "https://cours.test/td.pdf"
    body = client.post("/entree/lien", json={"lien": "https://cours.test/c.mp4"}).json()
    assert body["status"] == "lu" and body["kind"] == "video" and body["minutes"] == 5
    assert len(simulated.DELETED) == 1
    again = client.post("/entree/lien/info", json={"lien": "https://cours.test/c.mp4"}).json()
    assert again["cached"] and again["counted_minutes"] == 0
