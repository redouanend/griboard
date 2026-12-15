"""V5 (not committed): SV5 voice in flux."""
import asyncio
from pathlib import Path

import pytest

from app.providers.errors import ProviderHTTPError
from app.providers.tts import TTSChunk, streamed_result
from app.voice import flux
from app.voice.lesson import LessonVoice, MemoryTtsJournal, VoiceCache
from tests.test_sv5_gemini_flux import LITE, TEXT, SlowStream
from tests.test_voices import limited


async def test_same_sentence_asked_again_while_its_stream_runs_is_paid_once(tmp_path: Path):
    inner = SlowStream()
    voice = LessonVoice(LITE, limited(inner), VoiceCache(tmp_path), MemoryTtsJournal())
    voice.flux = True
    a = await asyncio.wait_for(voice.say(TEXT, "s1-0"), 2)
    # the same beat asked again (F1: /voix/<step> asked at each « temps », then for the whole
    # step) while the first stream still runs
    b = await asyncio.wait_for(voice.say(TEXT, "s1-0"), 2)
    inner.go.set()
    await voice.drain()
    assert a is not None and b is not None
    assert len(inner.requests) == 1, f"{len(inner.requests)} paid streams for one sentence"


class CutStream(SlowStream):
    async def stream(self, request):
        self.requests.append(request)
        yield TTSChunk(b"\x01\x00" * 2400)
        await self.go.wait()
        raise ProviderHTTPError(503, "cut")


async def test_a_stream_cut_after_its_first_piece_leaves_a_dead_url(tmp_path: Path):
    inner = CutStream()
    voice = LessonVoice(LITE, limited(inner), VoiceCache(tmp_path), MemoryTtsJournal())
    voice.flux = True
    said = await asyncio.wait_for(voice.say(TEXT, "s1-0"), 2)
    inner.go.set()
    await voice.drain()
    # the player was given said.url with a duration: what does the URL serve now?
    assert flux.live(said.hash) is not None or voice.cache.get(said.hash) is not None, (
        "the URL given to the player answers 404: the beat is silent and its estimated "
        "duration stays in the step's voice"
    )
