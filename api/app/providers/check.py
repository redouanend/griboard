"""Startup check of the configured providers (S11h): a misspelled name is reported at once."""

import logging

from app.config import Settings, production
from app.providers import email, google_oauth, llm, payments, stt, tts

log = logging.getLogger("griboard.providers")


def unknown_providers(settings: Settings) -> list[str]:
    """One clear line per provider name of the configuration that does not exist."""
    wanted = (
        # `registre`: each model / voice of the registry says which provider it uses
        ("LLM_PROVIDER", settings.llm_provider, [*llm._FACTORIES, "registre"]),
        ("TTS_PROVIDER", settings.tts_provider, [*tts._FACTORIES, "registre"]),
        ("STT_PROVIDER", settings.stt_provider, stt._FACTORIES),
        ("EMAIL_PROVIDER", settings.email_provider, email._FACTORIES),
        ("GOOGLE_OAUTH_PROVIDER", settings.google_oauth_provider, google_oauth._FACTORIES),
        ("STRIPE_PROVIDER", settings.stripe_provider, payments._FACTORIES),
    )
    return [
        f"{var}={name!r} is unknown: use one of {', '.join(sorted(known))}"
        for var, name, known in wanted
        if name.strip().lower() not in known
    ]


# S13k2: the providers that never call a paid service (the e2e run only against them)
# B0a: no e-mail sent, no call to Google either
FREE = {
    "llm": ("fake", "simule"),
    "tts": ("fake",),
    "stt": ("fake",),
    "live": ("off",),
    "email": ("fake",),
    "google": ("fake",),
    "paiement": ("fake",),  # B0c: no call to Stripe
}


def provider_modes(settings: Settings) -> dict[str, str]:
    """Which providers answer (names of the configuration only: never a key nor a URL)."""
    return {
        "llm": settings.llm_provider.strip().lower(),
        "tts": settings.tts_provider.strip().lower(),
        "stt": settings.stt_provider.strip().lower(),
        "live": "gemini" if settings.live_enabled else "off",
        "email": settings.email_provider.strip().lower(),
        "google": settings.google_oauth_provider.strip().lower(),
        "paiement": settings.stripe_provider.strip().lower(),
    }


def simulated(settings: Settings) -> bool:
    """True when no call of this API can be paid: every provider is a simulated one."""
    return all(name in FREE[kind] for kind, name in provider_modes(settings).items())


def report_unknown_providers(settings: Settings) -> list[str]:
    problems = unknown_providers(settings)
    for line in problems:
        log.error("Provider configuration: %s", line)
    return problems


# B0f (review B0, C1): on the public site these must be real, or anyone signs in under any
# address (admin included) or buys an offer without paying. A missing line of the .env of the
# VPS left them at their default, `fake`: the API now refuses to start instead.
REAL_IN_PRODUCTION = (
    ("GOOGLE_OAUTH_PROVIDER", "google_oauth_provider"),
    ("STRIPE_PROVIDER", "stripe_provider"),
    ("EMAIL_PROVIDER", "email_provider"),
)


class SimulatedInProduction(RuntimeError):
    """The public site configured with a simulated provider: the API does not start."""


def production_problems(settings: Settings) -> list[str]:
    if not production(settings):
        return []
    problems = [
        f"{var}={getattr(settings, field)!r} is simulated: the public site needs the real one"
        for var, field in REAL_IN_PRODUCTION
        if getattr(settings, field).strip().lower() == "fake"
    ]
    if settings.essai_redemarrage:  # R20: the e2e door that empties the lessons' memory
        problems.append("ESSAI_REDEMARRAGE=true is an e2e door: never on the public site")
    return problems


def check_production(settings: Settings) -> None:
    problems = production_problems(settings)
    for line in problems:
        log.critical("Provider configuration: %s", line)
    if problems:
        raise SimulatedInProduction("; ".join(problems))


def simulation_allowed(settings: Settings, provider: str) -> bool:
    """The test doors of a simulated provider (`email_simule`, `/paiement/simule`): only with
    that provider `fake`, and never on the public site."""
    return provider.strip().lower() == "fake" and not production(settings)
