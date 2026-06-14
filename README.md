---
title: Policy Brief Generator
emoji: 📋
colorFrom: indigo
colorTo: blue
sdk: gradio
sdk_version: 6.17.3
app_file: app.py
pinned: false
short_description: Multi-agent AI that writes audience-tailored policy briefs.
---

# 📋 Policy Brief Generator

A multi-agent AI system that generates professional, audience-tailored policy
briefs on any social issue. Built with the **OpenAI Agents SDK** and a **Gradio**
web UI.

[![Live Demo](https://img.shields.io/badge/🤗%20Live%20Demo-Hugging%20Face%20Spaces-yellow)](https://huggingface.co/spaces/Prakruthi/policy-brief-generator)
&nbsp;[![Source](https://img.shields.io/badge/Source-GitHub-181717?logo=github)](https://github.com/Prakruthi19/policy-brief-generator)

**▶️ Try it live:** https://huggingface.co/spaces/Prakruthi/policy-brief-generator

Give it a social issue (e.g. *"healthcare access in rural areas"*) and a target
audience (*Legislators*, *Community*, or *Press*), and a pipeline of four
specialized agents researches the topic, frames it for the audience, audits it
for bias and logical gaps, and writes a clean one-page brief.

> **Bring your own key:** the live demo runs on *your* OpenAI API key, entered in
> the UI. It is used only for that session and never stored.

---

## Demo

> 🎥 _Walkthrough recording coming soon._
>
> <!-- To add it: drop your file at `docs/demo.gif`, then uncomment the line
>      below and delete this note. -->
> <!-- ![Policy Brief Generator demo](docs/demo.gif) -->

---

## What it demonstrates

This is a portfolio project showcasing real-world agentic AI engineering:

| Capability | Where |
| --- | --- |
| Multi-agent orchestration | `pipeline.py` |
| Tool calling | `tools/` (web search, audience profile, bias/logic checks) |
| Agents-as-tools / sequential handoffs | `brief_agents/` |
| Parallel async execution (`asyncio.gather`) | `brief_agents/researcher.py` |
| Structured outputs with Pydantic | `models/schemas.py` |
| Input guardrails | `brief_agents/guardrail.py` |
| Gradio UI deployment | `app.py` |

---

## Architecture

```
User input: issue + audience
        │
        ▼
[INPUT GUARDRAIL]  ── blocks harmful / off-topic / gibberish input
        │
        ▼
Research Agent   ── 3 parallel WebSearchTool searches → ResearchOutput
        │
        ▼
Framing Agent    ── get_audience_profile tool → FramedOutput
        │
        ▼
Evaluator Agent  ── check_bias + check_logical_gaps tools → EvaluationOutput
        │
        ▼
Writer Agent     ── → PolicyBrief
        │
        ▼
format_brief()   ── deterministic markdown
        │
        ▼
Gradio UI displays the brief
```

Each agent returns a **validated Pydantic model** that becomes the next agent's
input. Orchestration is explicit and deterministic (the data flow is fixed),
which is more reliable than LLM-driven handoffs for a pipeline.

---

## Project structure

```
policy-brief-generator/
├── brief_agents/        # the four agents + input guardrail
│   ├── researcher.py
│   ├── framer.py
│   ├── evaluator.py
│   ├── writer.py
│   └── guardrail.py
├── tools/               # tools the agents call
│   ├── search.py        # WebSearchTool wrapper + parallel search helper
│   ├── audience.py      # get_audience_profile (static lookup)
│   ├── checks.py        # check_bias + check_logical_gaps (gpt-4o-mini)
│   └── formatting.py    # format_brief (pure-Python markdown)
├── models/              # Pydantic schemas + UI constants
│   └── schemas.py
├── pipeline.py          # orchestrates all four agents
├── app.py               # Gradio UI
├── requirements.txt
└── .env.example
```

> **Note on the folder name:** the agents package is named `brief_agents`, **not**
> `agents`. The OpenAI Agents SDK's own import name is `agents`, so a local
> `agents/` package would shadow the SDK and break every import. `brief_agents`
> avoids that collision.

---

## Setup

Requires **Python 3.10+**.

```bash
# 1. (recommended) create a virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux

# 2. install dependencies
pip install -r requirements.txt

# 3. add your OpenAI API key
copy .env.example .env        # Windows  (cp on macOS/Linux)
# then edit .env and set OPENAI_API_KEY
```

The web search and `gpt-4o` models require an OpenAI account with access to the
Responses API and hosted web search.

---

## Run

**Web UI:**

```bash
python app.py
```

Open the printed local URL (usually `http://127.0.0.1:7860`).

**CLI smoke test (no UI):**

```bash
python pipeline.py "AI regulation and ethics" Legislators
```

---

## Models used

| Agent | Model | Why |
| --- | --- | --- |
| Research | `gpt-4o` | strong research synthesis |
| Framing | `gpt-4o` | strong writing |
| Evaluator | `gpt-4o-mini` | cheap, fast checking |
| Writer | `gpt-4o` | strong writing |
| Guardrail | `gpt-4o-mini` | quick classification |

---

Built by **Prakruthi Koteshwar** as part of the agentic AI engineering track.
```
