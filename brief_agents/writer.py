"""Writer Agent.

Produces the final clean policy brief as a structured `PolicyBrief`. The
markdown rendering itself is done deterministically by `format_brief` in the
pipeline, so layout is always correct.
"""

from agents import Agent, Runner

from models.schemas import EvaluationOutput, FramedOutput, PolicyBrief

writer_agent = Agent(
    name="Writer Agent",
    instructions=(
        "You are a senior policy writer. Using the framed content and the "
        "evaluator's feedback, write the final policy brief.\n\n"
        "- If the evaluator did NOT pass the content, use its revised_content and "
        "suggestions as guidance; otherwise polish the framed content. Do NOT copy "
        "the evaluator's text verbatim if it contains bracketed editorial notes.\n"
        "- title: a clean, specific title for the issue.\n"
        "- executive_summary: 2-3 crisp sentences.\n"
        "- background: tight context, why it matters now.\n"
        "- key_evidence: the strongest facts. EVERY item MUST keep its inline source "
        "citation. Drop any fact that has no source rather than including it.\n"
        "- recommendations: 3 specific, actionable policy recommendations.\n"
        "- call_to_action: what this audience should do next.\n\n"
        "Keep it to roughly one page. Be professional, concrete, and neutral. "
        "Echo back the provided audience and date verbatim. NEVER write placeholder "
        "or editorial notes such as '[source needed]', '[further analysis required]', "
        "or '[citation needed]' — if you cannot source or substantiate a claim, omit "
        "it entirely."
    ),
    output_type=PolicyBrief,
    model="gpt-4o",
)


async def run_writer(
    framed: FramedOutput,
    evaluation: EvaluationOutput,
    issue: str,
    audience: str,
    date: str,
) -> PolicyBrief:
    """Compose the final structured policy brief."""
    writer_input = (
        f"Issue: {issue}\n"
        f"Audience: {audience}\n"
        f"Date: {date}\n\n"
        f"FRAMED CONTENT (JSON):\n{framed.model_dump_json(indent=2)}\n\n"
        f"EVALUATION (JSON):\n{evaluation.model_dump_json(indent=2)}"
    )
    result = await Runner.run(writer_agent, writer_input)
    return result.final_output_as(PolicyBrief)
