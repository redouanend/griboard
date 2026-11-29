"""Lesson scenario: schema v1 (models), structural checks (check), geometry (validate), export.

The names exported here are the structural checks (they raise ScenarioInvalid); the full
validation with geometry and automatic fixes is app.scenario.validate (returns a Report).
"""

from .check import Issue, ScenarioInvalid, validate_header, validate_scenario, validate_step
from .models import SCHEMA_VERSION, Header, Scenario, Step

__all__ = [
    "SCHEMA_VERSION",
    "Header",
    "Issue",
    "Scenario",
    "ScenarioInvalid",
    "Step",
    "validate_header",
    "validate_scenario",
    "validate_step",
]
