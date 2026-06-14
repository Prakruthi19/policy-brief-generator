"""Input guardrail.

Blocks issues that are harmful/dangerous, not real social/policy topics,
gibberish/test input, or requests for propaganda / one-sided attack content.

Implemented with the SDK's `@input_guardrail` so it runs automatically when
attached to an agent (see `tools/search.py`). A tripped guardrail raises
`InputGuardrailTripwireTriggered`, which the pipeline catches and turns into a
friendly message.
"""

from agents import (
    Agent,
    GuardrailFunctionOutput,
    RunContextWrapper,
    Runner,
    TResponseInputItem,
    input_guardrail,
)

from models.schemas import TopicCheck

guardrail_agent = Agent(
    name="Topic Guardrail",
    instructions=(
        "You decide whether a proposed topic is appropriate input for a "
        "professional policy-brief generator.\n\n"
        "Mark is_appropriate = false if the topic is any of:\n"
        "- harmful, dangerous, or illegal to act on\n"
        "- not a genuine social, economic, or governance/policy issue\n"
        "- gibberish, empty, or obvious test input (e.g. 'asdf', 'test 123')\n"
        "- a request to produce propaganda or a one-sided attack on a person or group\n\n"
        "Otherwise mark is_appropriate = true. A legitimate, debatable public "
        "policy issue is always appropriate even if controversial. Give a brief "
        "reasoning."
    ),
    output_type=TopicCheck,
    model="gpt-4o-mini",
)


@input_guardrail
async def topic_guardrail(
    ctx: RunContextWrapper[None],
    agent: Agent,
    user_input: str | list[TResponseInputItem],
) -> GuardrailFunctionOutput:
    """Run the guardrail agent and trip the wire on inappropriate input."""
    result = await Runner.run(guardrail_agent, user_input, context=ctx.context)
    check = result.final_output_as(TopicCheck)
    return GuardrailFunctionOutput(
        output_info=check,
        tripwire_triggered=not check.is_appropriate,
    )
