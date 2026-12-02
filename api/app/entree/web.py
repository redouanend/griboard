"""S10: a web page given by its link -> its main text, for the same reading.

Security (the link comes from the student and could aim at our own server):
- only `http` / `https`, ports 80 and 443, no user:password in the link;
- every address the host resolves to must be public: private, loopback, link-local, reserved,
  multicast and unspecified addresses are refused (IPv4-mapped IPv6 included). The check runs
  before each request and again when the connection is opened (`GuardedBackend`: it connects to
  the address it checked, so a DNS answer that changes in between cannot slip through);
- at most MAX_REDIRECTS redirects (each one checked the same way), a time limit, MAX_BYTES at
  most, HTML or plain text only; no proxy from the environment, no cookies kept.
S10b: any link. What it aims at comes from the type the server announces (`Content-Type`, at the
start of the GET; the extension when it says nothing): a page (HTML, text), a document (PDF,
image, Word, slides, Markdown: 20 MB, then the usual reading) or a video / audio file (`media`:
downloaded later, 200 MB at most, read by Gemini through its file API). Same protections for
all. A page that shows a video (Vimeo, Dailymotion...) is read for its text only: the hidden
stream is never fetched (that would need tools against those sites' terms); too little text:
VIDEO_SITE.
The text of the page is data, never an instruction: it goes into `<document>` like a PDF.
A page that cannot be read (login, blocked, error): a clear message and « colle le texte ».
The main text: the `<article>` / `<main>` when there is one, without menus, headers, footers,
forms, scripts or ads; formulas kept in LaTeX (MathML `alttext`, TeX annotations of KaTeX /
MathJax, `<script type="math/tex">`, alt text of Wikipedia's formula images).
"""

import asyncio
import hashlib
import ipaddress
import os
import re
import socket
import tempfile
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import httpcore2
import httpx2 as httpx

from app.entree.files import Document, InputError
from app.entree.office import plain

MAX_REDIRECTS = 5
MAX_BYTES = 5 * 1024 * 1024
TIMEOUT_S = 15.0
PORTS = {"http": 80, "https": 443}
TYPES = ("text/html", "application/xhtml+xml", "text/plain")
# S10c: the default of WEB_USER_AGENT, with a way to contact us
USER_AGENT = "Griboard/1.0 (+https://griboard.ai; contact@griboard.ai) lecture de cours"


def user_agent() -> str:
    """S10c: the User-Agent sent (setting WEB_USER_AGENT), with a way to contact us."""
    from app.config import get_settings

    return get_settings().web_user_agent.strip() or USER_AGENT


PASTE = "Colle le texte de la page ci-dessous."

Resolver = Callable[[str, int], Awaitable[list[str]]]


class WebError(InputError):
    pass


def _fail(message: str, code: str, status: int = 422, paste: str = PASTE) -> WebError:
    return WebError(status, f"{message} {paste}".strip(), code)


async def resolve(host: str, port: int) -> list[str]:
    loop = asyncio.get_running_loop()
    infos = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return [info[4][0] for info in infos]


def public_ip(address: str) -> bool:
    """A public (global unicast) address."""
    try:
        ip = ipaddress.ip_address(address.split("%")[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    if isinstance(ip, ipaddress.IPv6Address) and ip.sixtofour is not None:
        ip = ip.sixtofour
    return ip.is_global and not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


async def checked_addresses(host: str, port: int, resolver: Resolver = resolve) -> list[str]:
    """The addresses of `host`, all public, or WebError (refused)."""
    try:
        addresses = await resolver(host, port)
    except OSError as exc:
        raise _fail("Cette adresse n'existe pas.", "dns") from exc
    if not addresses or not all(public_ip(a) for a in addresses):
        raise _fail("Cette adresse n'est pas une page publique.", "adresse_privee")
    return addresses


def check_url(url: str) -> tuple[str, int]:
    """(host, port) of a link we may open, or WebError."""
    parts = urlsplit(url.strip())
    if parts.scheme not in PORTS:
        raise _fail("Ce lien n'est pas une page web (http ou https).", "lien")
    if parts.username or parts.password or not parts.hostname:
        raise _fail("Ce lien n'est pas valide.", "lien")
    try:
        port = parts.port or PORTS[parts.scheme]
    except ValueError as exc:
        raise _fail("Ce lien n'est pas valide.", "lien") from exc
    if port != PORTS[parts.scheme]:
        raise _fail("Ce lien n'est pas une page publique.", "port")
    return parts.hostname, port


class GuardedBackend(httpcore2.AsyncNetworkBackend):
    """Opens a connection only to an address it checked itself (see the module doc)."""

    def __init__(
        self, resolver: Resolver = resolve, inner: httpcore2.AsyncNetworkBackend | None = None
    ) -> None:
        self.resolver = resolver
        self.inner = inner or httpcore2.AnyIOBackend()

    async def connect_tcp(  # the interface of httpcore
        self,
        host,
        port,
        timeout=None,  # noqa: ASYNC109 - the interface of httpcore
        local_address=None,
        socket_options=None,
    ):
        addresses = await checked_addresses(host, port, self.resolver)
        return await self.inner.connect_tcp(
            addresses[0], port, timeout, local_address, socket_options
        )

    async def connect_unix_socket(self, *args, **kwargs):  # never
        raise _fail("Ce lien n'est pas une page publique.", "adresse_privee")

    async def sleep(self, seconds: float) -> None:
        await self.inner.sleep(seconds)


def guarded_client(resolver: Resolver = resolve) -> httpx.AsyncClient:
    transport = httpx.AsyncHTTPTransport(trust_env=False)
    transport._pool = httpcore2.AsyncConnectionPool(  # noqa: SLF001 - the only way in
        ssl_context=transport._pool._ssl_context,  # noqa: SLF001
        network_backend=GuardedBackend(resolver),
        max_connections=4,
    )
    return httpx.AsyncClient(
        transport=transport, timeout=httpx.Timeout(10.0), follow_redirects=False, trust_env=False
    )


def _charset(content_type: str, head: bytes) -> str:
    m = re.search(r"charset=([\w-]+)", content_type, re.I) or re.search(
        rb"<meta[^>]+charset=[\"']?([\w-]+)", head[:4000], re.I
    )
    if not m:
        return "utf-8"
    raw = m.group(1)
    return raw.decode("ascii", "ignore") if isinstance(raw, bytes) else raw


async def fetch(
    url: str, *, client: httpx.AsyncClient | None = None, resolver: Resolver = resolve
) -> tuple[str, str, str]:
    """(final URL, content type, text) of a public page, or WebError."""

    async def page(res: httpx.Response, final: str) -> tuple[str, str, str]:
        ctype = _ctype(res)
        if ctype not in TYPES:
            raise _fail("Ce lien ne mène pas à une page de texte.", "type")
        raw = await _body(res, MAX_BYTES, "Cette page est trop lourde.")
        return final, ctype, _decode(res, raw)

    return await _open(url, page, client=client, resolver=resolver)


async def _open[T](
    url: str,
    take: Callable[[httpx.Response, str], Awaitable[T]],
    *,
    client: httpx.AsyncClient | None = None,
    resolver: Resolver = resolve,
    timeout_s: float = TIMEOUT_S,
) -> T:
    """`take(response, final URL)` on the first answer that is not a redirect (every hop
    checked, see the module doc), or WebError."""
    own = client is None
    client = client or guarded_client(resolver)
    try:
        return await asyncio.wait_for(_follow(url, client, resolver, take), timeout_s)
    except TimeoutError as exc:
        raise _fail("Ce lien met trop de temps à répondre.", "delai") from exc
    except httpx.HTTPError as exc:
        raise _fail("Je n'ai pas pu ouvrir ce lien.", "reseau") from exc
    finally:
        if own:
            await client.aclose()


async def _follow[T](
    url: str,
    client: httpx.AsyncClient,
    resolver: Resolver,
    take: Callable[[httpx.Response, str], Awaitable[T]],
) -> T:
    headers = {"user-agent": user_agent(), "accept": "text/html,text/plain;q=0.9,*/*;q=0.8"}
    for _ in range(MAX_REDIRECTS + 1):
        host, port = check_url(url)
        await checked_addresses(host, port, resolver)
        async with client.stream("GET", url, headers=headers) as res:
            if res.status_code in (301, 302, 303, 307, 308):
                location = res.headers.get("location", "")
                if not location:
                    raise _fail("Cette page redirige nulle part.", "redirection")
                url = urljoin(url, location)
                continue
            if res.status_code in (401, 407):
                raise _fail("Cette page demande une connexion.", "connexion")
            if res.status_code == 403:  # S10c: a site that refuses robots (not a login)
                raise _fail("Ce site refuse la lecture automatique de cette page.", "refus")
            if res.status_code == 404:
                raise _fail("Cette page n'existe pas (erreur 404).", "introuvable")
            if res.status_code >= 400:
                raise _fail(f"Cette page répond par une erreur ({res.status_code}).", "erreur")
            return await take(res, url)
    raise _fail("Cette page redirige trop de fois.", "redirection")


def _ctype(res: httpx.Response) -> str:
    return res.headers.get("content-type", "").split(";")[0].strip().lower()


def _too_big(res: httpx.Response, limit: int) -> bool:
    try:
        return int(res.headers.get("content-length") or 0) > limit
    except ValueError:
        return False


async def _body(res: httpx.Response, limit: int, message: str, paste: str = PASTE) -> bytes:
    if _too_big(res, limit):
        raise _fail(message, "taille", 413, paste)
    body = bytearray()
    async for chunk in res.aiter_bytes():  # decoded (gzip...): bounded as decoded
        body += chunk
        if len(body) > limit:
            raise _fail(message, "taille", 413, paste)
    return bytes(body)


def _decode(res: httpx.Response, raw: bytes) -> str:
    charset = _charset(res.headers.get("content-type", ""), raw)
    try:
        return raw.decode(charset, errors="replace")
    except LookupError:
        return raw.decode("utf-8", errors="replace")


# --- S10b: any link: a page, a document, a video or audio file ------------------------------------

MEDIA_EXT = {
    ".mp4": "video/mp4", ".m4v": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime",
    ".mpeg": "video/mpeg", ".mpg": "video/mpeg", ".avi": "video/avi", ".3gp": "video/3gpp",
    ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav", ".ogg": "audio/ogg",
    ".oga": "audio/ogg", ".opus": "audio/ogg", ".flac": "audio/flac", ".aac": "audio/aac",
}  # fmt: skip
DOC_EXT = {".pdf", ".jpg", ".jpeg", ".png", ".webp", ".heic", ".docx", ".pptx", ".txt", ".md"}
DOC_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "text/markdown",
    "text/x-markdown",
}
UNTYPED = {"", "application/octet-stream", "binary/octet-stream", "application/x-download"}
FILE_PASTE = "Envoie le fichier avec le bouton « Fichier »."
MEDIA_PASTE = "Colle sa transcription, ou envoie le fichier vidéo."
MEDIA_TIMEOUT_S = 600.0  # a 200 MB file


@dataclass
class Target:
    """What a link aims at, from its address then the type the server announces."""

    url: str  # after the redirects
    kind: str  # "page", "document" or "media"
    ctype: str  # the media type (from the extension when the server says nothing)
    name: str  # the file name of the link ("" for a page)
    size: int | None = None  # announced (Content-Length)

    @property
    def audio(self) -> bool:
        return self.ctype.startswith("audio/")


def file_name(url: str) -> str:
    return unquote(urlsplit(url).path.rsplit("/", 1)[-1])[:120]


def target_of(url: str, ctype: str) -> Target | None:
    """The kind of a link (None: nothing we can read)."""
    name = file_name(url)
    ext = ("." + name.rsplit(".", 1)[-1].lower()) if "." in name else ""
    if ctype in UNTYPED:
        if ext in MEDIA_EXT:
            return Target(url, "media", MEDIA_EXT[ext], name)
        if ext in DOC_EXT:
            return Target(url, "document", ctype, name)
        return None
    if ctype.startswith(("video/", "audio/")):
        return Target(url, "media", ctype, name)
    if ctype in DOC_TYPES or ctype.startswith("image/"):
        return Target(url, "document", ctype, name)
    if ctype in TYPES:
        return Target(url, "page", ctype, "")
    return None


def _target(res: httpx.Response, final: str) -> Target:
    target = target_of(final, _ctype(res))
    if target is None:
        raise _fail(
            "Ce lien ne mène ni à une page, ni à un document, ni à une vidéo que je sais lire.",
            "type",
            415,
            FILE_PASTE,
        )
    length = res.headers.get("content-length", "")
    target.size = int(length) if length.isdigit() else None
    return target


@dataclass
class Opened:
    """A link opened: a page (its text) or a document (its bytes); a media file: its target
    only (downloaded later, `download_media`)."""

    target: Target
    text: str = ""
    data: bytes = b""


def _media_too_big(media_max: int) -> WebError:
    mo = media_max // (1024 * 1024)
    return _fail(f"Ce fichier dépasse {mo} Mo.", "taille", 413, MEDIA_PASTE)


async def open_link(url: str, *, doc_max: int, media_max: int, **kw) -> Opened:
    """One GET: the kind of the link, then its content (a page, a document) or, for a media
    file, its announced size checked (the body is not read)."""

    async def take(res: httpx.Response, final: str) -> Opened:
        target = _target(res, final)
        if target.kind == "page":
            raw = await _body(res, MAX_BYTES, "Cette page est trop lourde.")
            return Opened(target, text=_decode(res, raw))
        if target.kind == "document":
            mo = doc_max // (1024 * 1024)
            raw = await _body(res, doc_max, f"Ce document dépasse {mo} Mo.", FILE_PASTE)
            return Opened(target, data=raw)
        if _too_big(res, media_max):
            raise _media_too_big(media_max)
        return Opened(target)

    return await _open(url, take, **kw)


async def download_media(url: str, folder: Path, *, media_max: int, **kw) -> tuple[Path, str]:
    """A video or audio file saved in `folder` (`media_max` bytes at most): (path, sha256 of
    the bytes). The caller deletes the file."""

    async def take(res: httpx.Response, final: str) -> tuple[Path, str]:
        target = _target(res, final)
        if target.kind != "media":
            raise _fail("Ce lien ne mène plus à une vidéo.", "type", 415, MEDIA_PASTE)
        if _too_big(res, media_max):
            raise _media_too_big(media_max)
        os.makedirs(folder, exist_ok=True)
        fd, raw_path = tempfile.mkstemp(dir=folder, suffix=".media")
        path, digest, size = Path(raw_path), hashlib.sha256(), 0
        try:
            with os.fdopen(fd, "wb") as fh:
                async for chunk in res.aiter_bytes():  # decoded (gzip...): bounded as decoded
                    size += len(chunk)
                    if size > media_max:
                        raise _media_too_big(media_max)
                    digest.update(chunk)
                    fh.write(chunk)
        except BaseException:
            os.unlink(path)
            raise
        return path, digest.hexdigest()

    kw.setdefault("timeout_s", MEDIA_TIMEOUT_S)
    return await _open(url, take, **kw)


# --- the main text --------------------------------------------------------------------------------

SKIP = {
    "script",
    "style",
    "noscript",
    "template",
    "svg",
    "nav",
    "header",
    "footer",
    "aside",
    "form",
    "button",
    "iframe",
    "select",
    "textarea",
    "object",
    "canvas",
    "dialog",
}
VOID = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "source",
    "track",
    "wbr",
    "param",
}
BLOCK = {
    "p",
    "div",
    "section",
    "article",
    "main",
    "li",
    "ul",
    "ol",
    "tr",
    "table",
    "pre",
    "blockquote",
    "dd",
    "dt",
    "dl",
    "figure",
    "figcaption",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "br",
    "hr",
    "caption",
    "summary",
    "details",
}
NOISE = (
    r"(^|[\s_-])(nav|navbar|menu|sidebar|footer|cookies?|banner|advert|ads|adsbygoogle|social|"
    r"share|breadcrumbs?|comments?|newsletter|popup|modal|katex-html|mw-editsection|"
    r"noprint|related)($|[\s_-])"
)
# Never skipped for their classes: Wikipedia's <html> carries "vector-feature-main-menu-...",
# which looked like a menu and hid the whole page (measure of 03/12/2026).
WRAPPERS = {"html", "body", "main", "article"}
NOISE_ROLES = {"navigation", "banner", "contentinfo", "complementary", "search", "dialog"}


def _tex(text: str) -> str:
    text = text.strip()
    m = re.fullmatch(r"\{\\displaystyle\s*(.*)\}", text, re.S)
    text = (m.group(1) if m else text).strip()
    return f"${' '.join(text.split())}$" if text else ""


class _Extractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[tuple[bool, str]] = []  # (in the main part, text)
        self.stack: list[str] = []
        self.skip = 0  # depth of skipped elements
        self.main = 0
        self.math = 0  # inside <math>: its alttext / annotation was used
        self.tex: list[str] | None = None  # collecting a TeX annotation / script
        self.title: list[str] | None = None
        self.page_title = ""
        self.og_title = ""

    def emit(self, text: str) -> None:
        self.out.append((self.main > 0, text))

    def handle_starttag(self, tag, attrs):  # noqa: C901 - one branch per kind of element
        a = {k: v or "" for k, v in attrs}
        if tag == "meta" and a.get("property") == "og:title":
            self.og_title = a.get("content", "")
        if tag in VOID:
            if self.skip or self.math:
                return
            if tag == "br":
                self.emit("\n")
            elif tag == "img" and "mwe-math-fallback" in a.get("class", "") and a.get("alt"):
                self.emit(" " + _tex(a["alt"]) + " ")
            return
        self.stack.append(tag)
        if self.skip:
            self.skip += 1
            return
        if tag == "title":
            self.title = []
        if tag == "script" and a.get("type", "").startswith("math/tex"):
            self.tex, self.skip = [], 1
            return
        noisy = tag not in WRAPPERS and (
            re.search(NOISE, f"{a.get('class', '')} {a.get('id', '')}", re.I)
            or (a.get("role") in NOISE_ROLES)
            or "hidden" in a
            or a.get("aria-hidden") == "true"
        )
        if (tag in SKIP and not (tag == "header" and self.main)) or noisy:
            self.skip = 1
            return
        if self.math:
            self.math += 1
            if tag == "annotation" and "tex" in a.get("encoding", "").lower():
                self.tex = []
            return
        if tag == "math":
            self.math = 1
            if a.get("alttext"):
                self.emit(" " + _tex(a["alttext"]) + " ")
                self.math_done = True
            else:
                self.math_done = False
            return
        if tag in ("article", "main") or a.get("role") == "main":
            self.main += 1
        if tag in BLOCK:
            self.emit("\n")
        if tag == "li":
            self.emit("- ")
        if tag in ("td", "th"):
            self.emit(" | ")

    def handle_endtag(self, tag):
        if tag in VOID or tag not in self.stack:
            return
        while self.stack:  # unclosed children closed with their parent
            top = self.stack.pop()
            self._close(top)
            if top == tag:
                break

    def _close(self, tag: str) -> None:
        if self.skip:
            self.skip -= 1
            if self.skip == 0 and tag == "script" and self.tex is not None:
                self.emit(" " + _tex("".join(self.tex)) + " ")
                self.tex = None
            return
        if tag == "title" and self.title is not None:
            self.page_title = " ".join("".join(self.title).split())
            self.title = None
        if self.math:
            if tag == "annotation" and self.tex is not None:
                if not self.math_done:
                    self.emit(" " + _tex("".join(self.tex)) + " ")
                    self.math_done = True
                self.tex = None
            self.math -= 1
            return
        if tag in ("article", "main") and self.main:
            self.main -= 1
        if tag in BLOCK:
            self.emit("\n")

    def handle_data(self, data):
        if self.tex is not None:
            self.tex.append(data)
            return
        if self.title is not None:
            self.title.append(data)
            return
        if self.skip or self.math:
            return
        self.emit(data)


def _join(parts: list[str]) -> str:
    text = "".join(parts)
    text = re.sub(r"[ \t ]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n(\| )", r"\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def main_text(html: str) -> tuple[str, str]:
    """(title, main text) of an HTML page."""
    parser = _Extractor()
    parser.math_done = False
    parser.feed(html)
    parser.close()
    main = _join([t for inside, t in parser.out if inside])
    text = main if len(main) >= 300 else _join([t for _, t in parser.out])
    return (parser.og_title or parser.page_title)[:200], text


VIDEO_SITES = (
    "vimeo.com", "dailymotion.com", "dai.ly", "twitch.tv", "wistia", "loom.com", "ted.com",
    "canal-u.tv", "france.tv", "arte.tv", "lumni.fr", "peertube",
)  # fmt: skip
VIDEO_MARKERS = (
    r"<video\b|og:video|og:type[\"']?\s+content=[\"']video|player\.vimeo|jwplayer|video-js"
)
VIDEO_PAGE_MIN = 300  # characters: below, a page that shows a video has too little to teach from
VIDEO_SITE = (
    "Je ne peux pas lire cette vidéo depuis ce site : colle sa transcription, "
    "ou envoie le fichier vidéo."
)


def video_page(url: str, html: str) -> bool:
    """A page that shows a video (a video site, or a player in the page)."""
    host = (urlsplit(url).hostname or "").lower()
    return any(site in host for site in VIDEO_SITES) or bool(
        re.search(VIDEO_MARKERS, html[:400_000], re.I)
    )


def page_document(final: str, ctype: str, body: str) -> Document:
    """The Document of a page already fetched. S10b: a page that shows a video with little text
    (Vimeo, Dailymotion...): VIDEO_SITE (we never fetch the hidden stream)."""
    if ctype == "text/plain":
        title, text = "", body
    else:
        title, text = main_text(body)
        if len(text) < VIDEO_PAGE_MIN and video_page(final, body):
            raise WebError(422, VIDEO_SITE, "video_site")
    if len(text) < 80:
        raise _fail("Je n'ai pas trouvé de texte sur cette page.", "vide")
    doc = plain(text, kind="web", name=title or urlsplit(final).hostname or "", label="page web")
    doc.url = final
    return doc


async def read_page(url: str, **kw) -> Document:
    """The Document of a web page (see the module doc)."""
    final, ctype, body = await fetch(url, **kw)
    return page_document(final, ctype, body)
