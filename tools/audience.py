"""Audience profiling tool.

A static lookup (no API call) that tells the Framing Agent how to tailor tone,
language, concerns, and call-to-action for each target audience.
"""

from agents import function_tool

AUDIENCE_PROFILES: dict[str, dict] = {
    "legislators": {
        "tone": "formal, data-driven, action-oriented",
        "concerns": ["cost", "feasibility", "constituent impact", "legal framework"],
        "language_level": "professional",
        "cta": "sponsor legislation, allocate funding",
    },
    "community": {
        "tone": "accessible, empathetic, empowering",
        "concerns": ["daily life impact", "fairness", "local relevance"],
        "language_level": "plain english",
        "cta": "attend town halls, contact representatives",
    },
    "press": {
        "tone": "newsworthy, concise, quotable",
        "concerns": ["newsworthiness", "human interest", "controversy"],
        "language_level": "journalistic",
        "cta": "publish story, request interviews",
    },
}


def get_profile(audience: str) -> dict:
    """Plain-Python lookup (usable outside the agent runtime)."""
    return AUDIENCE_PROFILES.get(
        audience.strip().lower(), AUDIENCE_PROFILES["community"]
    )


@function_tool
def get_audience_profile(audience: str) -> dict:
    """Return tone, key concerns, language level, and call-to-action for an audience.

    Args:
        audience: One of "legislators", "community", or "press" (case-insensitive).
    """
    return get_profile(audience)
