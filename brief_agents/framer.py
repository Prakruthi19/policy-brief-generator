"""Framing Agent.

Tailors the research to the target audience's language, concerns, and
priorities, using the `get_audience_profile` tool.
"""

from agents import Agent, Runner

from models.schemas import FramedOutput, ResearchOutput
from tools.audience import get_audience_profile

framing_agent = Agent(
    name="Framing Agent",
    instructions=(
        "You are a policy communications strategist. You are given structured "
        "research about an issue plus a target audience.\n\n"
        "First call get_audience_profile to learn the audience's tone, concerns, "
        "language level, and call-to-action. Then reframe the research for that "
        "audience:\n"
        "- executive_summary: 2-3 sentences in the audience's tone, leading with "
        "what they care about most.\n"
        "- background: context and why this matters now, at the right language level.\n"
        "- key_evidence: the most persuasive sourced facts for THIS audience. KEEP "
        "the inline source citation attached to each fact exactly as given in the "
        "research — never drop a source, and never include a fact that has no "
        "source.\n"
        "- framing_notes: briefly explain the choices you made for this audience.\n\n"
        "Stay factually faithful to the research. Adjust emphasis and tone, never "
        "the underlying facts. Never use placeholder notes like '[source needed]'."
    ),
    tools=[get_audience_profile],
    output_type=FramedOutput,
    model="gpt-4o",
)


async def run_framing(research: ResearchOutput, audience: str) -> FramedOutput:
    """Frame structured research for the given audience."""
    framing_input = (
        f"Target audience: {audience}\n\n"
        f"Research findings (JSON):\n{research.model_dump_json(indent=2)}"
    )
    result = await Runner.run(framing_agent, framing_input)
    return result.final_output_as(FramedOutput)
