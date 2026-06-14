"""Pydantic schemas and shared constants for the policy brief generator."""

from models.schemas import (
    EvaluationOutput,
    FramedOutput,
    PolicyBrief,
    ResearchOutput,
    TopicCheck,
)

# Preset social issues offered in the UI.
PRESET_ISSUES = [
    "Climate change and renewable energy transition",
    "Healthcare access in rural areas",
    "Criminal justice reform and mass incarceration",
    "AI regulation and ethics",
    "Student debt and higher education affordability",
]

# Supported target audiences.
AUDIENCES = ["Legislators", "Community", "Press"]

__all__ = [
    "EvaluationOutput",
    "FramedOutput",
    "PolicyBrief",
    "ResearchOutput",
    "TopicCheck",
    "PRESET_ISSUES",
    "AUDIENCES",
]
