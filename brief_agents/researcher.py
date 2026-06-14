"""Research Agent.

Finds real, recent, credible information about the issue. The pipeline runs
three web searches in parallel (statistics, recent developments, academic
findings) via `asyncio.gather`, then this agent synthesizes the raw results
into a structured `ResearchOutput`.
"""

import asyncio

from agents import Agent, Runner

from models.schemas import ResearchOutput
from tools.search import build_search_queries, run_search

research_agent = Agent(
    name="Research Agent",
    instructions=(
        "You are a policy research analyst. You are given raw web-search findings "
        "about a social issue, gathered from three angles: statistics, recent "
        "policy developments, and academic research.\n\n"
        "Synthesize them into a structured research summary. Requirements:\n"
        "- key_statistics: concrete, quantified facts. EVERY item MUST end with its "
        "source as an inline citation, e.g. '(prisonpolicy.org)' or a markdown link "
        "'([ojp.gov](https://ojp.gov/...))'. If a fact has no source in the findings, "
        "DROP it — never emit a bare, unsourced statistic.\n"
        "- recent_developments: notable policy/news events from the last ~2 years, "
        "each with its inline source citation.\n"
        "- academic_findings: insights from research or expert analysis, each with "
        "its inline source citation.\n"
        "- sources: the URLs or named sources you relied on.\n\n"
        "Only include facts supported by the provided findings. Do not invent "
        "statistics, and never use placeholder notes like '[source needed]'. If a "
        "category is thin, include only what is genuinely supported and sourced."
    ),
    output_type=ResearchOutput,
    model="gpt-4o",
)


async def run_research(issue: str, audience: str) -> ResearchOutput:
    """Run 3 parallel web searches, then synthesize structured research.

    The input guardrail is attached to the search agent, so harmful/off-topic
    issues raise `InputGuardrailTripwireTriggered` here (caught by the pipeline).
    """
    queries = build_search_queries(issue)
    findings = await asyncio.gather(*(run_search(q) for q in queries))

    synthesis_input = (
        f"Social issue: {issue}\n"
        f"Intended audience: {audience}\n\n"
        f"--- SEARCH 1: STATISTICS & DATA ---\n{findings[0]}\n\n"
        f"--- SEARCH 2: RECENT POLICY DEVELOPMENTS ---\n{findings[1]}\n\n"
        f"--- SEARCH 3: ACADEMIC RESEARCH ---\n{findings[2]}\n"
    )

    result = await Runner.run(research_agent, synthesis_input)
    return result.final_output_as(ResearchOutput)
