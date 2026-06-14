"""Web search building block for the Research Agent.

The OpenAI Agents SDK ships a hosted `WebSearchTool()`. We attach it to a small
`search_agent`; the pipeline runs three of these concurrently (one per query
angle) with `asyncio.gather`, demonstrating parallel async tool execution.
"""

from agents import Agent, Runner, WebSearchTool

from brief_agents.guardrail import topic_guardrail

# Small agent whose only job is to run one web search and summarize results.
search_agent = Agent(
    name="Web Searcher",
    instructions=(
        "You are a meticulous research assistant. Use the web search tool to "
        "find the most relevant, recent, and credible information for the given "
        "query. Prefer authoritative sources (government, academic, major news). "
        "Return a concise summary of the top findings as plain text, and include "
        "the source name or URL inline for every concrete fact or statistic."
    ),
    tools=[WebSearchTool()],
    model="gpt-4o",
    # The input guardrail blocks harmful / off-topic issues before any
    # expensive research work runs.
    input_guardrails=[topic_guardrail],
)


def build_search_queries(issue: str) -> list[str]:
    """The three research angles searched in parallel."""
    return [
        f"{issue} statistics data 2024 2025",
        f"{issue} recent policy developments",
        f"{issue} academic research findings",
    ]


async def run_search(query: str) -> str:
    """Run a single web search and return the summarized findings as text."""
    result = await Runner.run(search_agent, query)
    return str(result.final_output)
