"""Model registry: short names -> provider, exact id, settings and prices (config/modeles.toml).

The registry is configuration, not code: changing a model, its effort or its price never
touches Python. `cost()` turns a response's token counts into dollars with these prices.
"""

import tomllib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from app.config import Settings, get_settings

DEFAULT_FILE = Path(__file__).resolve().parents[2] / "config" / "modeles.toml"
PROVIDERS = ("anthropic", "gemini", "openrouter", "fake")


@dataclass(frozen=True)
class Prices:
    """Dollars per million tokens."""

    input: float
    cache_read: float
    cache_write: float
    output: float


@dataclass(frozen=True)
class ModelSpec:
    name: str
    provider: str
    id: str
    prices: Prices
    max_tokens: int = 32000
    effort: str = ""  # Anthropic output_config.effort
    thinking: str = ""  # Gemini thinkingLevel
    temperature: float | None = None
    providers: tuple[str, ...] = ()  # OpenRouter: allowed upstream providers
    forced: bool = False  # S08k: the answer of a lesson « au fil » follows a JSON schema
    prefill: bool = True  # S08m: false when the model refuses a last assistant message
    long_above: int = 0
    long_prices: Prices | None = None
    price_date: str = ""
    source: str = ""


@dataclass(frozen=True)
class Usage:
    """Token counts of one call, normalised across providers.

    `input_tokens` excludes the cached tokens (read or written); `output_tokens` includes
    thinking, which every provider bills as output; `thinking_tokens` is the part of it that
    was thinking, when the provider reports it.
    """

    input_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0

    @property
    def prompt_tokens(self) -> int:
        return self.input_tokens + self.cache_read_tokens + self.cache_write_tokens

    def __add__(self, other: "Usage") -> "Usage":
        return Usage(
            self.input_tokens + other.input_tokens,
            self.cache_read_tokens + other.cache_read_tokens,
            self.cache_write_tokens + other.cache_write_tokens,
            self.output_tokens + other.output_tokens,
            self.thinking_tokens + other.thinking_tokens,
        )


def cost(spec: ModelSpec, usage: Usage) -> float:
    """Dollars for one call."""
    p = spec.prices
    if spec.long_prices is not None and spec.long_above and usage.prompt_tokens > spec.long_above:
        p = spec.long_prices
    return (
        usage.input_tokens * p.input
        + usage.cache_read_tokens * p.cache_read
        + usage.cache_write_tokens * p.cache_write
        + usage.output_tokens * p.output
    ) / 1_000_000


@dataclass(frozen=True)
class DuoSpec:
    """Duo mode (S08c): the architect plans, the executor writes the JSON."""

    name: str
    architect: str
    executor: str
    strategy: str = "etapes"  # "etapes" (one executor call per step) or "bloc"


@dataclass(frozen=True)
class Registry:
    models: dict[str, ModelSpec]
    cascades: dict[str, tuple[str, ...]] = field(default_factory=dict)
    duos: dict[str, DuoSpec] = field(default_factory=dict)

    def get(self, name: str) -> ModelSpec:
        try:
            return self.models[name]
        except KeyError:
            known = ", ".join(sorted(self.models))
            raise KeyError(f"unknown model {name!r} (known: {known})") from None

    def chain(self, name: str) -> tuple[str, ...]:
        """The models tried in order for `name`: a cascade, or one model (a duo: architect
        then executor)."""
        if name in self.cascades:
            return self.cascades[name]
        if name in self.duos:
            return (self.duos[name].architect, self.duos[name].executor)
        self.get(name)
        return (name,)


def _prices(raw: dict) -> Prices:
    return Prices(
        float(raw["input"]),
        float(raw.get("cache_read", raw["input"])),
        float(raw.get("cache_write", raw["input"])),
        float(raw["output"]),
    )


def parse(data: dict) -> Registry:
    models = {}
    for name, raw in data.get("models", {}).items():
        if raw["provider"] not in PROVIDERS:
            raise ValueError(f"model {name!r}: unknown provider {raw['provider']!r}")
        models[name] = ModelSpec(
            name=name,
            provider=raw["provider"],
            id=raw["id"],
            prices=_prices(raw["prices"]),
            max_tokens=int(raw.get("max_tokens", 32000)),
            effort=raw.get("effort", ""),
            thinking=raw.get("thinking", ""),
            temperature=raw.get("temperature"),
            providers=tuple(raw.get("providers", ())),
            forced=bool(raw.get("format_force", False)),
            prefill=bool(raw.get("prefill", True)),
            long_above=int(raw.get("long_above", 0)),
            long_prices=_prices(raw["long_prices"]) if "long_prices" in raw else None,
            price_date=raw.get("price_date", ""),
            source=raw.get("source", ""),
        )
    cascades = {}
    for name, raw in data.get("cascades", {}).items():
        chain = tuple(raw["models"])
        for m in chain:
            if m not in models:
                raise ValueError(f"cascade {name!r}: unknown model {m!r}")
        cascades[name] = chain
    duos = {}
    for name, raw in data.get("duos", {}).items():
        for role in ("architecte", "executant"):
            if raw[role] not in models:
                raise ValueError(f"duo {name!r}: unknown model {raw[role]!r}")
        strategy = raw.get("strategie", "etapes")
        if strategy not in ("etapes", "bloc"):
            raise ValueError(f"duo {name!r}: unknown strategy {strategy!r}")
        duos[name] = DuoSpec(name, raw["architecte"], raw["executant"], strategy)
    return Registry(models, cascades, duos)


def load(path: Path | None = None) -> Registry:
    path = path or DEFAULT_FILE
    with path.open("rb") as f:
        return parse(tomllib.load(f))


@lru_cache
def _cached(path: str) -> Registry:
    return load(Path(path))


def get_registry(settings: Settings | None = None) -> Registry:
    settings = settings or get_settings()
    return _cached(settings.models_file or str(DEFAULT_FILE))
