"""Budget guard of paid runs: an estimate before each call, a clean stop before the budget is
exceeded, the real cost added after each call."""

from dataclasses import dataclass, field

from app.providers.llm import LLMRequest, rough_tokens
from app.providers.registry import ModelSpec, Usage, cost

DEFAULT_OUTPUT_TOKENS = 12000  # a lesson scenario, before any measure on the model


class BudgetExceeded(Exception):
    def __init__(self, spent: float, estimate: float, budget: float) -> None:
        super().__init__(
            f"budget: {spent:.4f} $ spent + {estimate:.4f} $ estimated > {budget:.2f} $"
        )
        self.spent = spent
        self.estimate = estimate
        self.budget = budget


@dataclass
class Budget:
    limit_usd: float
    spent_usd: float = 0.0
    # mean output tokens seen per model (first drafts and repairs mixed)
    outputs: dict[str, list[int]] = field(default_factory=dict)
    _cached: set[str] = field(default_factory=set)

    def expected_output(self, spec: ModelSpec, request: LLMRequest) -> int:
        seen = self.outputs.get(spec.name)
        guess = round(sum(seen) / len(seen)) if seen else DEFAULT_OUTPUT_TOKENS
        if len(request.messages) > 1:
            guess = guess // 2  # a repair returns a few steps
        return min(request.max_tokens, guess)

    def estimate(self, spec: ModelSpec, request: LLMRequest) -> float:
        system = rough_tokens(request.system) if request.system else 0
        rest = sum(rough_tokens(m.content) for m in request.messages)
        cached = spec.name in self._cached
        usage = Usage(
            input_tokens=rest,
            cache_read_tokens=system if cached else 0,
            cache_write_tokens=0 if cached else system,
            output_tokens=self.expected_output(spec, request),
        )
        return cost(spec, usage)

    def check(self, spec: ModelSpec, request: LLMRequest) -> float:
        """Raise BudgetExceeded if this call could take the total over the limit."""
        estimate = self.estimate(spec, request)
        if self.spent_usd + estimate > self.limit_usd:
            raise BudgetExceeded(self.spent_usd, estimate, self.limit_usd)
        return estimate

    def spend(self, spec: ModelSpec, usage: Usage) -> float:
        amount = cost(spec, usage)
        self.spent_usd += amount
        self.outputs.setdefault(spec.name, []).append(usage.output_tokens)
        self._cached.add(spec.name)
        return amount
