"""Provider errors, shared by every adapter.

Real adapters (S08, S11) translate their SDK errors into these classes so that
the limiter can decide what to retry without knowing the SDK.
"""


class ProviderError(Exception):
    """Base class for every provider failure."""


class UnknownProviderError(ProviderError, ValueError):
    """The configuration names a provider that does not exist."""

    def __init__(self, kind: str, name: str, known: list[str]) -> None:
        choices = ", ".join(sorted(known))
        super().__init__(
            f"Unknown {kind} provider {name!r}: set {kind.upper()}_PROVIDER to one of: {choices}"
        )
        self.kind = kind
        self.name = name


class ProviderHTTPError(ProviderError):
    """An HTTP-level error from a provider. 429 and 5xx are retried."""

    def __init__(self, status: int, message: str = "", retry_after_s: float | None = None) -> None:
        super().__init__(f"HTTP {status}" + (f": {message}" if message else ""))
        self.status = status
        self.retry_after_s = retry_after_s

    @property
    def retryable(self) -> bool:
        return self.status == 429 or 500 <= self.status <= 599


class ProviderConnectionError(ProviderHTTPError):
    """R37: the connection to the provider broke (HTTP transport error: reset, read error,
    protocol error), before or during the reading of the answer. A 503, retried like one.
    `usage`: the tokens spent before the cut, as far as the adapter knows them (a stream cut
    after its first event: the input read by the provider, the partial output); None if
    unknown."""

    def __init__(self, message: str = "", usage: object = None) -> None:
        super().__init__(503, f"connection error: {message}" if message else "connection error")
        self.usage = usage


class ProviderCreditError(ProviderHTTPError):
    """R21: the account at the provider has no credit left (HTTP 402 `payment_required` of
    Speechify, or a 4xx that says so). Never retried: every next call would fail the same way.
    `skipped`: raised by `LimitedTTS` without any call, the provider being known out of credit."""

    def __init__(self, status: int, message: str = "", skipped: bool = False) -> None:
        super().__init__(status, message)
        self.skipped = skipped

    @property
    def retryable(self) -> bool:
        return False


class ProviderTimeoutError(ProviderError):
    """A call took longer than PROVIDER_TIMEOUT_S."""


class ProviderRetriesExhaustedError(ProviderError):
    """Every attempt failed with a retryable error; the last one is chained."""

    def __init__(self, provider: str, attempts: int, last: ProviderHTTPError) -> None:
        super().__init__(f"{provider}: gave up after {attempts} attempts (last error: {last})")
        self.provider = provider
        self.attempts = attempts
        self.last = last


class ProviderConfigError(ProviderError):
    """A provider cannot be used as configured (missing API key...)."""


class ProviderPrefillError(ProviderConfigError):
    """The conversation ends with an assistant message (prefill) and the model refuses it
    (S08m: `prefill = false` in modeles.toml). Raised before any call; not retried."""


class ProviderRefusalError(ProviderError):
    """The model declined to answer (safety classifier). Not retried."""

    def __init__(self, provider: str, detail: str = "") -> None:
        super().__init__(f"{provider}: the model refused" + (f" ({detail})" if detail else ""))
        self.provider = provider
        self.detail = detail
