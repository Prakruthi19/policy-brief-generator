"""Evaluator Agent.

Quality-checks the framed argument for bias and logical gaps. The two checks
(`check_bias_text` / `check_logical_gaps_text`) are run deterministically in
parallel here and their results are handed to the agent, which synthesizes the
final `EvaluationOutput` and a revised version if problems are found.

This mirrors the Research Agent: rather than letting the agent drive the tool
calls itself (gpt-4o-mini tended to re-call the checks in a loop and blow past
the Runner's max-turns limit), orchestration code runs each check exactly once.
"""

import asyncio

from agents import Agent, Runner

from models.schemas import EvaluationOutput, FramedOutput
from tools.checks import check_bias_text, check_logical_gaps_text

evaluator_agent = Agent(
    name="Evaluator Agent",
    instructions=(
        "You are an editorial quality reviewer for policy briefs. You are given "
        "framed brief content together with the results of an automated bias check "
        "and logical-gap check.\n\n"
        "Using those check results plus your own judgement, decide:\n"
        "- bias_flags: the biased/loaded phrases found (empty list if none).\n"
        "- logical_gaps: unsupported claims or reasoning gaps (empty list if none).\n"
        "- suggestions: concrete, actionable fixes.\n"
        "- passed: true only if there are no serious bias flags or logical gaps.\n"
        "- revised_content: if passed is false, provide a corrected version of the "
        "content that removes bias and closes the gaps; if passed is true, repeat "
        "the content unchanged.\n\n"
        "Be fair: controversial-but-supported claims are fine. Flag manipulation, "
        "not legitimate advocacy."
    ),
    output_type=EvaluationOutput,
    model="gpt-4o-mini",
)


async def run_evaluation(framed: FramedOutput) -> EvaluationOutput:
    """Evaluate the framed content for bias and logical gaps."""
    combined = (
        f"{framed.executive_summary}\n\n"
        f"{framed.background}\n\n"
        + "\n".join(framed.key_evidence)
    )

    # Run both checks exactly once, in parallel (mirrors the Research Agent's
    # parallel web searches). This avoids the agent looping over the tools.
    bias_flags, logical_gaps = await asyncio.gather(
        check_bias_text(combined),
        check_logical_gaps_text(combined),
    )

    evaluation_input = (
        "Review the following framed brief content:\n\n"
        f"EXECUTIVE SUMMARY:\n{framed.executive_summary}\n\n"
        f"BACKGROUND:\n{framed.background}\n\n"
        "KEY EVIDENCE:\n"
        + "\n".join(f"- {e}" for e in framed.key_evidence)
        + "\n\n--- AUTOMATED BIAS CHECK ---\n"
        + ("\n".join(f"- {f}" for f in bias_flags) or "(no bias flagged)")
        + "\n\n--- AUTOMATED LOGICAL-GAP CHECK ---\n"
        + ("\n".join(f"- {g}" for g in logical_gaps) or "(no gaps flagged)")
    )
    result = await Runner.run(evaluator_agent, evaluation_input)
    return result.final_output_as(EvaluationOutput)
