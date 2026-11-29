"""The single place where external providers (LLM, TTS, STT) are reached.

Every provider is chosen by configuration (`LLM_PROVIDER`, `TTS_PROVIDER`,
`STT_PROVIDER`) through `get_llm()`, `get_tts()` and `get_stt()`, and every
call goes through `limits.CallLimiter` (concurrency cap, timeout, retries).
Nothing else in the codebase may import a provider SDK.
"""

from app.providers.errors import (
    ProviderError,
    ProviderHTTPError,
    ProviderRetriesExhaustedError,
    ProviderTimeoutError,
    UnknownProviderError,
)
from app.providers.llm import get_llm
from app.providers.stt import get_stt
from app.providers.tts import get_tts

__all__ = [
    "ProviderError",
    "ProviderHTTPError",
    "ProviderRetriesExhaustedError",
    "ProviderTimeoutError",
    "UnknownProviderError",
    "get_llm",
    "get_stt",
    "get_tts",
]
