"""Orchestrates the 4-agent policy brief pipeline.

Flow:
    issue + audience
        -> [input guardrail]  (attached to the search agent)
        -> Research Agent      (3 parallel web searches -> ResearchOutput)
        -> Framing Agent       (FramedOutput)
        -> Evaluator Agent     (EvaluationOutput)
        -> Writer Agent        (PolicyBrief)
        -> format_brief        (markdown string)

This is deterministic sequential orchestration: each agent's structured output
is fed as input to the next. (CLAUDE.md calls these "handoffs"; we use explicit
orchestration rather than LLM-driven handoffs because the data flow is fixed,
which is more reliable for a pipeline.)
"""

import os
from datetime import date as _date
from typing import AsyncIterator

from agents import (
    InputGuardrailTripwireTriggered,
    set_default_openai_key,
    set_tracing_disabled,
)

from brief_agents.evaluator import run_evaluation
from brief_agents.framer import run_framing
from brief_agents.researcher import run_research
from brief_agents.writer import run_writer
from models.schemas import TopicCheck
from tools.formatting import format_brief


def _today() -> str:
    """Human-friendly date, e.g. 'June 2026'."""
    return _date.today().strftime("%B %Y")


def _blocked_message(reason: str) -> str:
    return (
        "## ⚠️ Request blocked\n\n"
        "This issue could not be processed by the policy brief generator.\n\n"
        f"**Reason:** {reason}\n\n"
        "Please enter a genuine social, economic, or governance policy issue "
        "(for example: *healthcare access in rural areas*)."
    )


def _missing_key_message() -> str:
    return (
        "## 🔑 OpenAI API key required\n\n"
        "This demo runs on **your own** OpenAI API key — it is used only for this "
        "session and is never stored.\n\n"
        "Paste your key (it starts with `sk-`) into the **OpenAI API key** field, "
        "then click **Generate Brief**.\n\n"
        "You can create a key at "
        "[platform.openai.com/api-keys](https://platform.openai.com/api-keys)."
    )


def _configure_openai(api_key: str) -> None:
    """Point the Agents SDK + tool clients at this session's API key.

    The Agents SDK uses a process-global default client, so callers must ensure
    only one pipeline runs at a time when keys differ (the Gradio UI serializes
    generations for this reason). Tracing is disabled so the visitor's key is
    never used to upload traces.
    """
    os.environ["OPENAI_API_KEY"] = api_key
    set_default_openai_key(api_key, use_for_tracing=False)
    set_tracing_disabled(True)


def _ensure_openai(api_key: str) -> str | None:
    """Configure the given key, or fall back to an env key (local/CLI use).

    Returns an error-markdown string if no usable key is available, else None.
    """
    if api_key:
        _configure_openai(api_key)
        return None
    if os.environ.get("OPENAI_API_KEY"):
        return None
    return _missing_key_message()


async def run(issue: str, audience: str, api_key: str = "") -> str:
    """Run the full pipeline and return the final brief as markdown.

    ``api_key`` is the visitor's OpenAI key (bring-your-own-key). If empty, an
    ``OPENAI_API_KEY`` from the environment is used (local / CLI runs).

    Never raises for expected conditions (blocked input, empty input, missing
    key, runtime errors) — always returns a markdown string for display.
    """
    issue = (issue or "").strip()
    audience = (audience or "Community").strip()
    api_key = (api_key or "").strip()

    if not issue:
        return _blocked_message("No issue was provided.")

    key_error = _ensure_openai(api_key)
    if key_error:
        return key_error

    try:
        # 1 + 2. Guardrail (inside the search agent) + parallel research.
        research = await run_research(issue, audience)

        # 3. Frame for the audience.
        framed = await run_framing(research, audience)

        # 4. Evaluate for bias / logical gaps.
        evaluation = await run_evaluation(framed)

        # 5. Write the final structured brief.
        brief = await run_writer(framed, evaluation, issue, audience, _today())

        # 6. Render deterministically to markdown.
        return format_brief(brief)

    except InputGuardrailTripwireTriggered as exc:
        reason = "This topic was flagged as inappropriate for a policy brief."
        info = getattr(exc.guardrail_result.output, "output_info", None)
        if isinstance(info, TopicCheck) and info.reasoning:
            reason = info.reasoning
        return _blocked_message(reason)

    except Exception as exc:  # noqa: BLE001 - surface any runtime error to the UI
        return (
            "## ❌ Something went wrong\n\n"
            "The pipeline failed while generating the brief.\n\n"
            f"**Error:** `{type(exc).__name__}: {exc}`\n\n"
            "Check that the OpenAI API key you entered is valid and has access "
            "to `gpt-4o` and web search, then try again."
        )


# Ordered pipeline stages, used to drive the live progress indicator in the UI.
STAGES: list[tuple[str, str]] = [
    ("research", "🔍 Researching the issue (3 parallel web searches)…"),
    ("framing", "✍️ Framing the argument for your audience…"),
    ("evaluation", "🧭 Evaluating for bias and logical gaps…"),
    ("writing", "📝 Writing the final policy brief…"),
]


async def run_streaming(
    issue: str, audience: str, api_key: str = ""
) -> AsyncIterator[tuple[str, str]]:
    """Run the pipeline, yielding ``(stage_key, payload)`` as each stage progresses.

    Yields one update *before* each stage starts (``payload`` = the human status
    string for that stage) and a final ``("done", markdown)`` or
    ``("error", markdown)`` update carrying the rendered result.

    ``api_key`` is the visitor's bring-your-own OpenAI key; if empty, an
    ``OPENAI_API_KEY`` from the environment is used.

    This lets the UI show which agent is currently working without changing the
    plain :func:`run` entry point used by the CLI and tests.
    """
    issue = (issue or "").strip()
    audience = (audience or "Community").strip()
    api_key = (api_key or "").strip()

    if not issue:
        yield "error", _blocked_message("No issue was provided.")
        return

    key_error = _ensure_openai(api_key)
    if key_error:
        yield "error", key_error
        return

    try:
        yield "research", STAGES[0][1]
        research = await run_research(issue, audience)

        yield "framing", STAGES[1][1]
        framed = await run_framing(research, audience)

        yield "evaluation", STAGES[2][1]
        evaluation = await run_evaluation(framed)

        yield "writing", STAGES[3][1]
        brief = await run_writer(framed, evaluation, issue, audience, _today())

        yield "done", format_brief(brief)

    except InputGuardrailTripwireTriggered as exc:
        reason = "This topic was flagged as inappropriate for a policy brief."
        info = getattr(exc.guardrail_result.output, "output_info", None)
        if isinstance(info, TopicCheck) and info.reasoning:
            reason = info.reasoning
        yield "error", _blocked_message(reason)

    except Exception as exc:  # noqa: BLE001 - surface any runtime error to the UI
        yield "error", (
            "## ❌ Something went wrong\n\n"
            "The pipeline failed while generating the brief.\n\n"
            f"**Error:** `{type(exc).__name__}: {exc}`\n\n"
            "Check that the OpenAI API key you entered is valid and has access "
            "to `gpt-4o` and web search, then try again."
        )


if __name__ == "__main__":
    # Quick CLI smoke test:  python pipeline.py "AI regulation and ethics" Legislators
    import asyncio
    import sys

    from dotenv import load_dotenv

    load_dotenv(override=True)

    _issue = sys.argv[1] if len(sys.argv) > 1 else "AI regulation and ethics"
    _audience = sys.argv[2] if len(sys.argv) > 2 else "Legislators"
    print(asyncio.run(run(_issue, _audience)))
