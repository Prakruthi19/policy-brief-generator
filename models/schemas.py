"""Pydantic models for structured data passed between agents.

These models are used as `output_type` on the agents so the OpenAI Agents SDK
forces each agent to return validated, structured data instead of free text.
"""

from pydantic import BaseModel, Field


class ResearchOutput(BaseModel):
    """Output of the Research Agent."""

    key_statistics: list[str] = Field(
        default_factory=list,
        description="Concrete, sourced statistics about the issue.",
    )
    recent_developments: list[str] = Field(
        default_factory=list,
        description="Recent policy / news developments (last ~2 years).",
    )
    academic_findings: list[str] = Field(
        default_factory=list,
        description="Findings from academic or expert research.",
    )
    sources: list[str] = Field(
        default_factory=list,
        description="URLs or named sources backing the above.",
    )


class FramedOutput(BaseModel):
    """Output of the Framing Agent — research tailored to an audience."""

    executive_summary: str
    background: str
    key_evidence: list[str] = Field(default_factory=list)
    framing_notes: str = Field(
        description="Explanation of why the content was framed this way for the audience."
    )


class EvaluationOutput(BaseModel):
    """Output of the Evaluator Agent — quality / bias / logic check."""

    passed: bool
    bias_flags: list[str] = Field(default_factory=list)
    logical_gaps: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    revised_content: str = Field(
        default="",
        description="Improved version of the content if the evaluation failed.",
    )


class PolicyBrief(BaseModel):
    """Final structured policy brief produced by the Writer Agent."""

    title: str
    audience: str
    date: str
    executive_summary: str
    background: str
    key_evidence: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    call_to_action: str


class TopicCheck(BaseModel):
    """Output of the input guardrail agent."""

    is_appropriate: bool
    reasoning: str
