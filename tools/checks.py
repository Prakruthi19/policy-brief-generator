"""Quality-check tools used by the Evaluator Agent.

Both tools make a lightweight gpt-4o-mini call to analyze a block of text and
return a list of issues. They use the async OpenAI client directly (a function
tool is free to do any work it likes) and return clean Python lists.
"""

import json

from agents import function_tool
from openai import AsyncOpenAI

_CHECK_MODEL = "gpt-4o-mini"


def _client() -> AsyncOpenAI:
    """Build a fresh client per call so it always uses the current session's key.

    With bring-your-own-key, ``OPENAI_API_KEY`` is reset per request (see
    ``pipeline._configure_openai``); a cached client would pin the first key, so
    we create one on each call. ``AsyncOpenAI()`` reads the key from the env.
    """
    return AsyncOpenAI()


async def _analyze(text: str, system_prompt: str, key: str) -> list[str]:
    """Run a single gpt-4o-mini JSON analysis and return the list under `key`."""
    if not text or not text.strip():
        return []

    response = await _client().chat.completions.create(
        model=_CHECK_MODEL,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text},
        ],
    )
    content = response.choices[0].message.content or "{}"
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return []
    items = data.get(key, [])
    return [str(item) for item in items] if isinstance(items, list) else []


async def check_bias_text(text: str) -> list[str]:
    """Flag biased, loaded, or one-sided language in the text.

    Plain async function (callable from orchestration code). Returns a list of
    short strings, each naming a flagged phrase and why it is problematic;
    empty list if the text reads as balanced.
    """
    return await _analyze(
        text,
        system_prompt=(
            "You are a neutrality auditor for policy writing. Identify biased, "
            "loaded, emotionally manipulative, or one-sided language in the user's "
            "text. Respond ONLY as JSON of the form "
            '{"flags": ["<phrase> — <why it is biased>", ...]}. '
            "If the text is balanced and neutral, return an empty list."
        ),
        key="flags",
    )


async def check_logical_gaps_text(text: str) -> list[str]:
    """Identify claims made without supporting evidence or with weak logic.

    Plain async function (callable from orchestration code). Returns a list of
    short strings, each describing a gap; empty list if every claim is
    adequately supported.
    """
    return await _analyze(
        text,
        system_prompt=(
            "You are a critical-thinking auditor for policy writing. Identify "
            "claims made without supporting evidence, unsupported causal leaps, "
            "missing context, or logical fallacies in the user's text. Respond "
            'ONLY as JSON of the form {"gaps": ["<gap description>", ...]}. '
            "If the reasoning is sound and well-supported, return an empty list."
        ),
        key="gaps",
    )


# `@function_tool` wrappers, kept available for LLM-driven tool calling. The
# evaluator now calls the plain functions above deterministically (see
# brief_agents/evaluator.py) — mirroring how the Research Agent pre-runs its web
# searches — which avoids the gpt-4o-mini tool-call loop that otherwise blew past
# the Runner's max-turns limit.
check_bias = function_tool(check_bias_text)
check_logical_gaps = function_tool(check_logical_gaps_text)
