"""Final brief formatting.

`format_brief` is a pure-Python function that deterministically assembles a
`PolicyBrief` into clean, professional markdown. Formatting is done in code
(not by the LLM) so the final layout is 100% reliable.
"""

import re

from models.schemas import PolicyBrief

# Strips internal editorial placeholders that occasionally leak from the LLM
# (e.g. "[source needed]", "[further analysis required]", "[citation needed]")
# so they never reach the final brief. The negative lookahead `(?!\()` protects
# real markdown links like `[ojp.gov](https://…)`, whose `]` is followed by `(`.
_PLACEHOLDER_RE = re.compile(
    r"\s*\[[^\[\]]*?(?:needed|required|citation|source|tbd|pending|"
    r"to be determined|further analysis|further research|verif)[^\[\]]*?\](?!\()",
    re.IGNORECASE,
)


def _clean(text: str) -> str:
    """Remove bracketed editorial placeholders and tidy whitespace."""
    cleaned = _PLACEHOLDER_RE.sub("", text)
    # Tidy any spacing left before punctuation or doubled spaces.
    cleaned = re.sub(r"\s+([.,;:])", r"\1", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip()


def format_brief(brief: PolicyBrief) -> str:
    """Assemble a PolicyBrief into a formatted markdown string."""

    def bullets(items: list[str]) -> str:
        cleaned = [_clean(item) for item in items]
        cleaned = [c for c in cleaned if c]
        if not cleaned:
            return "_None provided._"
        return "\n".join(f"- {item}" for item in cleaned)

    def numbered(items: list[str]) -> str:
        cleaned = [_clean(item) for item in items]
        cleaned = [c for c in cleaned if c]
        if not cleaned:
            return "_None provided._"
        return "\n".join(f"{i}. {item}" for i, item in enumerate(cleaned, start=1))

    return f"""# POLICY BRIEF: {_clean(brief.title)}

**Prepared for:** {brief.audience}
**Date:** {brief.date}

---

## Executive Summary

{_clean(brief.executive_summary)}

## Background

{_clean(brief.background)}

## Key Evidence

{bullets(brief.key_evidence)}

## Policy Recommendations

{numbered(brief.recommendations)}

## Call to Action

{_clean(brief.call_to_action)}
"""
