"""MOB2: where the time goes between step 1 and step 2 (« Je prépare la suite… »).

A client that does what the site does, against an API already running with the SIMULATED
providers and realistic delays (never a paid call: the command refuses an API that does not
say `simulated`):

    LLM_PROVIDER=simule TTS_PROVIDER=fake SIMULE_TTFT_S=1.5 SIMULE_TOKENS_S=60 SIMULE_TTS_S=2 …
    uv run uvicorn app.main:app --port 8181
    uv run python -m app.scenario.mesure_suite --api http://localhost:8181 [--avance-auto]

Timeline printed (seconds from the start): step 1's first beat, step 1 whole, step 2 asked
(at step 1's start, `attendu: false`, as the site does), step 2 written, its voice ready, and
the moment step 1 has been played (its voice's length). The wait is what is left.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from typing import TYPE_CHECKING
from urllib.parse import parse_qs, urlsplit

if TYPE_CHECKING:  # httpx is a dev dependency only (not in the production image)
    import httpx


def _lines(text: str) -> list[dict]:
    out = []
    for line in text.splitlines():
        line = line.removeprefix("data:").strip()
        if line.startswith("{"):
            out.append(json.loads(line))
    return out


def _said(voice: dict) -> float:
    """Seconds of speech of a voice answer (its beats, or a part of the opening)."""
    beats = voice.get("beats")
    if isinstance(beats, list):
        return sum((b or {}).get("duration", 0.0) for b in beats)
    return float(voice.get("duration") or 0.0)


async def _keep_cookies(res: httpx.Response) -> None:
    """The API's cookies are `Secure`: kept here for a local http API."""
    for raw in res.headers.get_list("set-cookie"):
        name, _, rest = raw.partition("=")
        value = rest.split(";", 1)[0].strip('"')
        if value:
            _JAR[name] = value
        else:
            _JAR.pop(name, None)


_JAR: dict[str, str] = {}


async def _send_cookies(req: httpx.Request) -> None:
    if _JAR:
        req.headers["cookie"] = "; ".join(f"{k}={v}" for k, v in _JAR.items())


async def _sign_in(c: httpx.AsyncClient) -> dict:
    start = await c.get("/auth/google", params={"age": "17", "next": "/", "cgu": "1"})
    query = {k: v[0] for k, v in parse_qs(urlsplit(start.headers["location"]).query).items()}
    await c.get("/auth/google/callback", params=query)
    token = _JAR.get("gb_csrf", "")
    return {"X-CSRF-Token": token}


async def run(api: str, statement: str, awaited: bool = False) -> dict[str, float]:
    import httpx  # dev dependency: this tool is never run in production

    hooks = {"request": [_send_cookies], "response": [_keep_cookies]}
    async with httpx.AsyncClient(base_url=api, timeout=300, event_hooks=hooks) as c:
        health = (await c.get("/health")).json()
        if not health.get("simulated"):
            raise SystemExit("API not simulated: refused (never a paid call)")
        headers = await _sign_in(c)
        t0 = time.monotonic()
        marks: dict[str, float] = {}
        events: list[dict] = []
        sid = ""
        step1_started = asyncio.Event()
        step1: dict = {}

        async def start() -> None:
            nonlocal sid
            body = {"statement": statement, "fil_mode": "interactif"}
            async with c.stream("POST", "/generation/fil", json=body, headers=headers) as res:
                async for line in res.aiter_lines():
                    for ev in _lines(line):
                        events.append(ev)
                        kind = ev.get("type")
                        if kind == "session":
                            sid = ev["id"]
                        if kind == "header":
                            marks.setdefault("en-tête (plan)", time.monotonic() - t0)
                        step = ev.get("step") if isinstance(ev.get("step"), dict) else None
                        if step and step.get("id") not in ("accueil", "programme", "_debut"):
                            if kind == "temps":
                                marks.setdefault("étape 1 : 1er temps", time.monotonic() - t0)
                                step1_started.set()
                            if kind == "step":
                                marks["étape 1 entière"] = time.monotonic() - t0
                                step1.update(step)
                                step1_started.set()

        starting = asyncio.create_task(start())
        await step1_started.wait()
        # the site: the voice of step 1, then step 1 plays (its first beat once voiced)
        assert sid, "the event « session » comes first"
        first_id = "s1"
        # the opening (greeting, then the programme read aloud) plays first
        hello = (await c.get(f"/generation/fil/{sid}/voix/_debut")).json()
        heard = time.monotonic() - t0
        plan = (await c.get(f"/generation/fil/{sid}/voix/_plan")).json()
        opening = sum(_said(v) for v in (hello, plan))
        marks["ouverture (bonjour, programme) dite"] = heard + opening
        v1 = (await c.get(f"/generation/fil/{sid}/voix/{first_id}")).json()
        marks["étape 1 : voix reçue"] = time.monotonic() - t0
        play_start = max(
            marks["étape 1 : voix reçue"], marks["ouverture (bonjour, programme) dite"]
        )
        if play_start > time.monotonic() - t0:
            await asyncio.sleep(play_start - (time.monotonic() - t0))
        marks["étape 1 se joue"] = play_start
        # the site asks the step after it as soon as it starts (R42), not awaited (R47)
        marks["étape 2 demandée"] = time.monotonic() - t0
        body = {"after": first_id, "events": [], "voix_active": True, "attendu": awaited}
        out: dict = {}
        async with c.stream(
            "POST", f"/generation/fil/{sid}/suite/flux", json=body, headers=headers
        ) as res:
            async for line in res.aiter_lines():
                for ev in _lines(line):
                    if ev.get("type") == "temps":
                        n = len(ev.get("step", {}).get("beats", []))
                        marks.setdefault(f"étape 2 : temps {n} reçu", time.monotonic() - t0)
                    out = ev
        marks["étape 2 écrite (entière)"] = time.monotonic() - t0
        step2 = out.get("step", {}).get("id", "?")
        v2 = (await c.get(f"/generation/fil/{sid}/voix/{step2}")).json()
        marks["étape 2 : voix reçue"] = time.monotonic() - t0
        await starting
        _ = v2
        # step 1 played whole: the length of its voice, all beats (asked again, now whole)
        v1 = (await c.get(f"/generation/fil/{sid}/voix/{first_id}")).json()
        played = _said(v1)
        marks["étape 1 jouée (fin)"] = play_start + played
        marks["attente « Je prépare la suite »"] = max(
            0.0, marks["étape 2 : voix reçue"] - marks["étape 1 jouée (fin)"]
        )
        cost = await c.get(f"/generation/fil/{sid}/cout")
        if cost.status_code == 200:
            data = cost.json()
            print({k: data.get(k) for k in ("calls", "discarded", "discarded_causes", "refusals")})
        return marks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--api", default="http://localhost:8181")
    parser.add_argument("--enonce", default="Explique la descente de gradient.")
    parser.add_argument("--attendu", action="store_true", help="step 2 asked awaited")
    args = parser.parse_args()
    marks = asyncio.run(run(args.api, args.enonce, args.attendu))
    for name, at in sorted(marks.items(), key=lambda kv: kv[1] if "attente" not in kv[0] else 1e9):
        print(f"{at:7.1f} s  {name}")


if __name__ == "__main__":
    main()
