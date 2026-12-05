"""Start the API (`uv run python serve.py [--port 8000]`).

On Windows, asyncio's default loop (ProactorEventLoop) cannot run psycopg in async mode:
every database write failed (voice cache, voice journal, lesson records) and some routes
answered 500. The API is served here on a SelectorEventLoop, which psycopg supports.
"""

import argparse
import asyncio
import selectors
import sys

import uvicorn


def _loop() -> asyncio.AbstractEventLoop:
    if sys.platform == "win32":
        return asyncio.SelectorEventLoop(selectors.SelectSelector())
    return asyncio.new_event_loop()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = uvicorn.Server(uvicorn.Config("app.main:app", host=args.host, port=args.port))
    asyncio.run(server.serve(), loop_factory=_loop)


if __name__ == "__main__":
    main()
