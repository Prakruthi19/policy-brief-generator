"""Gradio UI for the Policy Brief Generator.

Run with:  python app.py
Then open the printed local URL in your browser.
"""

import gradio as gr
from dotenv import load_dotenv

from models import AUDIENCES, PRESET_ISSUES
from pipeline import STAGES, run_streaming

load_dotenv(override=True)

# ---------------------------------------------------------------------------
# Look & feel
# ---------------------------------------------------------------------------

THEME = gr.themes.Soft(
    primary_hue="indigo",
    secondary_hue="blue",
    neutral_hue="slate",
    font=[gr.themes.GoogleFont("Inter"), "ui-sans-serif", "system-ui", "sans-serif"],
)

CSS = """
#app-header {
    text-align: center;
    padding: 8px 0 2px 0;
}
#app-header h1 { margin-bottom: 4px; font-weight: 700; }
#app-header p { color: var(--body-text-color-subdued); margin-top: 0; }

#controls-card, #output-card {
    border: 1px solid var(--border-color-primary);
    border-radius: 16px;
    padding: 18px 18px 8px 18px;
    background: var(--block-background-fill);
    box-shadow: 0 1px 3px rgba(0,0,0,0.04);
}

#generate-btn { margin-top: 6px; }

/* ---- live status indicator ---- */
#status-bar {
    border-radius: 12px;
    padding: 12px 16px;
    margin-bottom: 12px;
    font-weight: 500;
    border: 1px solid var(--border-color-primary);
    background: var(--background-fill-secondary);
    transition: all 0.2s ease;
}
#status-bar.idle    { opacity: 0.7; }
#status-bar.working {
    border-color: var(--primary-500);
    background: color-mix(in srgb, var(--primary-500) 8%, transparent);
}
#status-bar.done    { border-color: #16a34a; background: rgba(22,163,74,0.08); }
#status-bar.error   { border-color: #dc2626; background: rgba(220,38,38,0.08); }

.dot {
    display: inline-block;
    width: 10px; height: 10px;
    border-radius: 50%;
    margin-right: 8px;
    vertical-align: middle;
}
.dot.spin {
    background: var(--primary-500);
    animation: pulse 1s ease-in-out infinite;
}
.dot.green { background: #16a34a; }
.dot.red   { background: #dc2626; }
.dot.grey  { background: var(--border-color-primary); }

@keyframes pulse {
    0%, 100% { transform: scale(0.7); opacity: 0.5; }
    50%      { transform: scale(1.15); opacity: 1; }
}

/* per-stage step list */
#steps { list-style: none; padding-left: 2px; margin: 6px 0 0 0; font-size: 0.9em; }
#steps li { padding: 3px 0; color: var(--body-text-color-subdued); }
#steps li.active { color: var(--body-text-color); font-weight: 600; }
#steps li.complete { color: #16a34a; }
"""

STAGE_KEYS = [key for key, _ in STAGES]
STAGE_LABELS = {
    "research": "Research",
    "framing": "Framing",
    "evaluation": "Evaluation",
    "writing": "Writing",
}


def _status_html(state: str, message: str, current_key: str | None) -> str:
    """Render the status bar + per-stage checklist as HTML."""
    dot = {
        "idle": '<span class="dot grey"></span>',
        "working": '<span class="dot spin"></span>',
        "done": '<span class="dot green"></span>',
        "error": '<span class="dot red"></span>',
    }[state]

    # Build the 4-step checklist.
    steps = []
    current_idx = STAGE_KEYS.index(current_key) if current_key in STAGE_KEYS else -1
    for i, key in enumerate(STAGE_KEYS):
        label = STAGE_LABELS[key]
        if state == "done":
            cls, mark = "complete", "✅"
        elif state == "error":
            cls, mark = ("complete", "✅") if i < current_idx else ("", "•")
        elif i < current_idx:
            cls, mark = "complete", "✅"
        elif i == current_idx:
            cls, mark = "active", "⏳"
        else:
            cls, mark = "", "•"
        steps.append(f'<li class="{cls}">{mark} {label}</li>')

    checklist = f'<ul id="steps">{"".join(steps)}</ul>' if state != "idle" else ""
    return (
        f'<div id="status-bar" class="{state}">'
        f"{dot}{message}{checklist}"
        f"</div>"
    )


IDLE_STATUS = _status_html("idle", "Idle — ready to generate.", None)
EMPTY_OUTPUT = "_Your generated policy brief will appear here._"


async def generate_brief(
    api_key: str, preset_issue: str, custom_issue: str, audience: str
):
    """Stream status + output updates while the pipeline runs.

    Yields ``(status_html, output_markdown, button_update)`` tuples so the UI
    shows a live indication of which agent the backend is currently running.
    """
    issue = (custom_issue or "").strip() or (preset_issue or "").strip()
    if not issue:
        yield (
            _status_html("error", "No issue provided.", None),
            "## ⚠️ Please choose a preset issue or type your own before generating.",
            gr.update(interactive=True, value="Generate Brief"),
        )
        return

    if not (api_key or "").strip():
        yield (
            _status_html("error", "OpenAI API key required.", None),
            "## 🔑 Please paste your OpenAI API key (starts with `sk-`) above.\n\n"
            "It is used only for this session and never stored. "
            "Create one at [platform.openai.com/api-keys](https://platform.openai.com/api-keys).",
            gr.update(interactive=True, value="Generate Brief"),
        )
        return

    disabled = gr.update(interactive=False, value="Generating…")

    # Initial "starting" frame so the user sees instant feedback on click.
    yield (
        _status_html("working", "Starting pipeline…", "research"),
        "⏳ _Working on your brief — this usually takes 30–90 seconds._",
        disabled,
    )

    async for stage_key, payload in run_streaming(issue, audience, api_key):
        if stage_key == "done":
            yield (
                _status_html("done", "Brief ready ✅", None),
                payload,
                gr.update(interactive=True, value="Generate Brief"),
            )
        elif stage_key == "error":
            yield (
                _status_html("error", "Generation failed.", None),
                payload,
                gr.update(interactive=True, value="Generate Brief"),
            )
        else:
            yield (
                _status_html("working", payload, stage_key),
                "⏳ _Working on your brief — this usually takes 30–90 seconds._",
                disabled,
            )


with gr.Blocks(title="Policy Brief Generator") as demo:
    gr.HTML(
        """
        <div id="app-header">
            <h1>📋 Policy Brief Generator</h1>
            <p>Generate a professional, audience-tailored policy brief on any
            social issue — researched, framed, evaluated, and written by a
            pipeline of four AI agents.</p>
        </div>
        """
    )

    with gr.Row(equal_height=False):
        with gr.Column(scale=1, elem_id="controls-card"):
            gr.Markdown("### ⚙️ Configure your brief")
            api_key = gr.Textbox(
                label="🔑 OpenAI API key",
                placeholder="sk-…",
                type="password",
                info=(
                    "Bring your own key — used only for this session, never "
                    "stored. Create one at platform.openai.com/api-keys"
                ),
            )
            preset = gr.Dropdown(
                choices=PRESET_ISSUES,
                label="Preset issue",
                info="Pick a starting point…",
                value=PRESET_ISSUES[0],
            )
            custom = gr.Textbox(
                label="…or enter your own issue",
                placeholder="e.g. Affordable childcare for working families",
                lines=2,
            )
            audience = gr.Radio(
                choices=AUDIENCES,
                value="Legislators",
                label="Target audience",
                info="Who is this brief for?",
            )
            generate = gr.Button(
                "Generate Brief", variant="primary", elem_id="generate-btn", size="lg"
            )
            gr.Markdown(
                "_Runs four agents and live web searches — expect 30–90 seconds._"
            )

        with gr.Column(scale=2, elem_id="output-card"):
            status = gr.HTML(value=IDLE_STATUS)
            output = gr.Markdown(value=EMPTY_OUTPUT, label="Policy Brief")

    generate.click(
        fn=generate_brief,
        inputs=[api_key, preset, custom, audience],
        outputs=[status, output, generate],
        show_progress="hidden",
    )


# Serialize generations: the Agents SDK uses a process-global API key, so two
# visitors generating at once (with different bring-your-own keys) must not
# overlap. A concurrency limit of 1 makes runs queue instead of racing. Done at
# module level so it applies however the Space starts the app.
demo.queue(default_concurrency_limit=1)


if __name__ == "__main__":
    # In Gradio 6 the theme and CSS are passed to launch() (not the Blocks
    # constructor). On Hugging Face Spaces the server name/port are injected via
    # GRADIO_SERVER_NAME / GRADIO_SERVER_PORT env vars, which launch() reads
    # automatically — so no host/port is hard-coded here.
    demo.launch(theme=THEME, css=CSS)
