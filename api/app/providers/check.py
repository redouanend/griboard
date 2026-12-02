"""Startup check of the configured providers (S11h): a misspelled name is reported at once."""

import logging

from app.config import Settings
from app.providers import llm, stt, tts

log = logging.getLogger("griboard.providers")


def unknown_providers(settings: Settings) -> list[str]:
    """One clear line per provider name of the configuration that does not exist."""
    wanted = (
        # `registre`: each model / voice of the registry says which provider it uses
        ("LLM_PROVIDER", settings.llm_provider, [*llm._FACTORIES, "registre"]),
        ("TTS_PROVIDER", settings.tts_provider, [*tts._FACTORIES, "registre"]),
        ("STT_PROVIDER", settings.stt_provider, stt._FACTORIES),
    )
    return [
        f"{var}={name!r} is unknown: use one of {', '.join(sorted(known))}"
        for var, name, known in wanted
        if name.strip().lower() not in known
    ]


def report_unknown_providers(settings: Settings) -> list[str]:
    problems = unknown_providers(settings)
    for line in problems:
        log.error("Provider configuration: %s", line)
    return problems
