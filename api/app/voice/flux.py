"""SV5: the sentences being said in pieces (streamed synthesis), served while they come.

A sentence of a lesson said by a provider that streams (VOIX_FLUX, `LessonVoice`) is given to
the player as soon as its first piece is there: same URL as the cached file
(`/api/voix/lecon/<hash>.wav`). Until the whole sentence is cached, `GET` on that URL reads
this buffer: a WAV header of unknown length (the browser plays a growing WAV) then the PCM
pieces as they arrive, the connection kept open until the last one. Once the sentence is
cached (loudness brought to VOIX_SONIE_LUFS), the file is served as before.

One buffer per fingerprint and process; the browser may ask the URL several times (preload,
then play): each reader starts from the first byte.

SV6: a stream cut after its first piece. The URL was already given to the player, so it must
not die: the sentence said again, whole, by a backup voice is served under the same URL
(`replace` / `replaced`, kept for the life of the process); without a backup voice the URL
is known as cut (`mark_cut` / `is_cut`): the route answers 410 with a clear message and the
player shows the subtitle alone.
"""

import asyncio
import struct
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

UNKNOWN_SIZE = 0xFFFFFFFF  # a streamed WAV: the sizes are not known yet


def stream_header(rate: int = 24_000, channels: int = 1, bits: int = 16) -> bytes:
    """A WAV header whose sizes say « unknown » (as a streamed WAV is written)."""
    block = channels * bits // 8
    header = b"RIFF" + struct.pack("<I", UNKNOWN_SIZE) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, channels, rate, rate * block, block, bits)
    return header + b"data" + struct.pack("<I", UNKNOWN_SIZE)


@dataclass
class FluxAudio:
    """One sentence being said: its pieces so far, and whether the last one came."""

    rate: int = 24_000
    pieces: list[bytes] = field(default_factory=list)
    done: bool = False
    failed: bool = False
    changed: asyncio.Event = field(default_factory=asyncio.Event)

    def push(self, pcm: bytes, rate: int | None = None) -> None:
        if not self.pieces and rate:
            self.rate = rate
        if pcm:
            self.pieces.append(pcm)
            self._wake()

    def close(self, failed: bool = False) -> None:
        self.done, self.failed = True, failed
        self._wake()

    def _wake(self) -> None:
        self.changed.set()
        self.changed = asyncio.Event()

    @property
    def size(self) -> int:
        return sum(len(p) for p in self.pieces)

    async def read(self, wait_s: float = 30.0) -> AsyncIterator[bytes]:
        """The header, then every piece from the first, waiting for the next ones (at most
        `wait_s` between two pieces), until the sentence is over."""
        yield stream_header(self.rate)
        sent = 0
        while True:
            while sent < len(self.pieces):
                yield self.pieces[sent]
                sent += 1
            if self.done:
                return
            event = self.changed
            if sent < len(self.pieces):
                continue
            try:
                await asyncio.wait_for(event.wait(), wait_s)
            except TimeoutError:
                return


_LIVE: dict[str, FluxAudio] = {}


# SV6: fingerprint of a cut sentence -> (fingerprint, extension) of the file said by a backup
# voice; the cut sentences that no backup voice said. Bounded: the oldest entries leave first.
_REPLACED: dict[str, tuple[str, str]] = {}
_CUT: dict[str, None] = {}
KEPT = 5000


def _bound(table: dict) -> None:
    while len(table) > KEPT:
        del table[next(iter(table))]


def open_flux(digest: str) -> FluxAudio:
    flux = FluxAudio()
    _LIVE[digest] = flux
    _CUT.pop(digest, None)  # said again: the URL lives again
    return flux


def replace(digest: str, by: str, ext: str) -> None:
    """SV6: the cut sentence `digest` was said again by a backup voice (file `by`.`ext`)."""
    _CUT.pop(digest, None)
    _REPLACED[digest] = (by, ext)
    _bound(_REPLACED)


def replaced(digest: str) -> tuple[str, str] | None:
    return _REPLACED.get(digest)


def mark_cut(digest: str) -> None:
    """SV6: the stream of `digest` was cut and nothing replaces it yet."""
    _CUT[digest] = None
    _bound(_CUT)


def is_cut(digest: str) -> bool:
    return digest in _CUT


def forget(digest: str) -> None:
    """SV6: the sentence is whole in the cache under its own fingerprint."""
    _CUT.pop(digest, None)
    _REPLACED.pop(digest, None)


def live(digest: str) -> FluxAudio | None:
    """The sentence `digest` being said in pieces now (None: not streamed, or over)."""
    return _LIVE.get(digest)


def close_flux(digest: str, flux: FluxAudio, failed: bool = False) -> None:
    flux.close(failed)
    if _LIVE.get(digest) is flux:
        del _LIVE[digest]
