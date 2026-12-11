"""R20: the e2e door (POST /generation/essai/redemarrage) is refused on the public site."""

from app.config import Settings
from app.providers.check import production_problems


def test_the_restart_door_is_a_production_problem() -> None:
    base = Settings(_env_file=None)  # type: ignore[call-arg]
    prod = base.model_copy(update={"env": "production", "essai_redemarrage": True})
    problems = production_problems(prod)
    assert any("ESSAI_REDEMARRAGE" in p for p in problems)
    dev = base.model_copy(update={"essai_redemarrage": True})
    assert not any("ESSAI_REDEMARRAGE" in p for p in production_problems(dev))
