"""V5 (not committed): a soft refusal of the start's header (Q11 level, Q12 stops, R43 order)
drops the plan of the notion (Q7), although its call was paid."""
from app.generation import rappels
from tests.test_q7_pedagogie import SlowPlan, _start


def test_a_soft_refusal_of_the_header_keeps_the_plan_of_the_notion() -> None:
    rappels.ASK_LEVEL = True  # as in production (tests/conftest.py turns it off)
    llm = SlowPlan()
    session = _start(llm)
    roles = [(r.role or r.label if hasattr(r, "label") else r.role) for r in session.records]
    print("calls:", roles, "level_asked:", session.level_asked, "stops_asked:", session.stops_asked)
    print("plan_notion:", session.plan_notion)
    assert llm.plans == 1
    assert session.level_asked or session.stops_asked, "no soft refusal in this run"
    assert session.plan_notion.get("utilise") is True, session.plan_notion
