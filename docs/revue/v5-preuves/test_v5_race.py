"""V5 (not committed): R42 x S13 (keep). The step written ahead is validated against the live
`session.steps` while a mini-step (keep=True, cut) has put the head of the cut step in it."""
import asyncio
from dataclasses import replace

from app.generation import fil
from app.generation.fil import FilGenerator, FilSession
from app.providers.simulated import SimulatedLLM
from tests.test_fil import CAHIER_REQ
from tests.test_generation import HAIKU, SONNET, limited


class Gate(SimulatedLLM):
    def __init__(self):
        super().__init__()
        self.n = 0
        self.armed = False
        self.mini_called = asyncio.Event()
        self.s2_validated = asyncio.Event()

    async def _hold(self):
        if not self.armed:
            return
        self.n += 1
        if self.n == 1:  # the step s2 written ahead: its answer comes once q1 is being asked
            await asyncio.wait_for(self.mini_called.wait(), 10)
        elif self.n == 2:  # the mini-step: answered once s2 was validated
            self.mini_called.set()
            try:
                await asyncio.wait_for(self.s2_validated.wait(), 10)
            except TimeoutError:
                pass

    async def complete(self, request):
        await self._hold()
        return await super().complete(request)

    def stream(self, request):
        inner = super().stream

        async def gen():
            await self._hold()
            async for item in inner(request):
                yield item

        return gen()


def test_step_written_ahead_is_checked_against_the_cut_board(monkeypatch):
    async def go():
        llm = Gate()
        g = FilGenerator(
            replace(HAIKU, forced=False), replace(SONNET, forced=False),
            llm_for=lambda spec: limited(llm),
        )
        session = FilSession(CAHIER_REQ, "interactif")
        _ = [e async for e in g.start(session)]
        await g.drain()
        whole = len(session.steps[0].beats)
        assert whole >= 2
        seen = []
        loop = asyncio.get_running_loop()
        real = fil.validate_step

        def spy(raw, header, previous, *a, **k):
            if isinstance(raw, dict) and raw.get("id") == "s2":
                seen.append([(s.id, len(s.beats)) for s in previous])
                loop.call_soon_threadsafe(llm.s2_validated.set)
            return real(raw, header, previous, *a, **k)

        monkeypatch.setattr(fil, "validate_step", spy)
        llm.armed = True
        ahead = asyncio.create_task(g.next_step(session, "s1", []))  # R42: asked at s1's start
        await asyncio.sleep(0.05)
        out = await g.ask(session, "s1", "Montre le calcul", [], keep=True, cut=0)
        await ahead
        assert out["type"] == "step", out
        assert seen, "s2 was not validated"
        print("board seen by the validation of s2:", seen, "whole s1 =", whole, "beats")
        assert all(s[0] == ("s1", whole) for s in seen), (
            f"s2 validated against a cut s1: {seen} (s1 has {whole} beats)"
        )

    asyncio.run(go())
