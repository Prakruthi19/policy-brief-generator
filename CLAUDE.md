# Policy Brief Generator — Claude Code Guide

## What is this project?
A multi-agent AI system that generates professional policy briefs on any social issue,
tailored to a specific target audience. The user inputs a social issue (e.g. "healthcare
access in rural areas") and selects who the brief is for (legislators, community, or press).
The system then runs a pipeline of 4 specialized AI agents that research the topic, frame
the argument for the audience, evaluate it for bias and logical gaps, and finally write a
clean structured policy brief.

## Why are we building this?
This is a portfolio project that demonstrates advanced agentic AI engineering skills using
the OpenAI Agents SDK. It showcases:
- Multi-agent orchestration with handoffs
- Tool calling (web search, audience profiling, bias detection)
- Agents as tools pattern
- Parallel async execution
- Structured outputs with Pydantic
- Input guardrails
- Gradio UI deployment

This project is part of a learning track following the Udemy "Complete Agentic AI
Engineering Course" — specifically Week 2 which covers the OpenAI Agents SDK.
The goal is to have a live, demoable portfolio project that shows real-world application
of agentic AI to a cross-industry problem (policy and governance).

## Who is building this?
Prakruthi Koteshwar — MS CS student at GWU, AI Engineer, targeting Solutions Engineer
and AI Engineer roles. She has experience with Python, FastAPI, LangChain, OpenAI APIs,
and automation engineering.

## What should the final product do?
1. User opens a Gradio web UI
2. User types or selects a social issue from presets
3. User selects target audience: Legislators / Community / Press
4. User clicks "Generate Brief"
5. System runs 4 agents in sequence with handoffs
6. Final output is a clean, structured 1-page policy brief displayed in the UI
7. User can copy or download the brief

## Example Input / Output

**Input:**
- Issue: "AI regulation and ethics"
- Audience: Legislators

**Output:**
```
POLICY BRIEF: AI Regulation and Ethics
Prepared for: Legislators
Date: June 2026

EXECUTIVE SUMMARY
[2-3 sentences summarizing the issue and key recommendation]

BACKGROUND
[Context, history, why this matters now]

KEY EVIDENCE
- [Statistic 1 with source]
- [Statistic 2 with source]
- [Recent development]

POLICY RECOMMENDATIONS
1. [Specific, actionable recommendation]
2. [Specific, actionable recommendation]
3. [Specific, actionable recommendation]

CALL TO ACTION
[What the audience should do next]
```

## Architecture
```
User input: issue + audience
        ↓
[INPUT GUARDRAIL] — blocks harmful/off-topic issues
        ↓
Research Agent  ←── web_search tool (3 parallel searches)
        ↓  research_findings: ResearchOutput (Pydantic)
Framing Agent   ←── get_audience_profile tool
        ↓  framed_argument: FramedOutput (Pydantic)
Evaluator Agent ←── check_bias tool + check_logical_gaps tool
        ↓  evaluation: EvaluationOutput (Pydantic)
Writer Agent    ←── format_brief tool
        ↓
Final policy brief (markdown string)
        ↓
Gradio UI displays output
```

## Folder Structure
```
policy-brief-agent/
├── agents/
│   ├── __init__.py
│   ├── researcher.py      ← Research Agent
│   ├── framer.py          ← Framing Agent
│   ├── evaluator.py       ← Evaluator Agent
│   └── writer.py          ← Writer Agent
├── tools/
│   ├── __init__.py
│   └── search.py          ← web search tool wrapper
├── models/
│   ├── __init__.py
│   └── schemas.py         ← Pydantic models for structured outputs
├── pipeline.py            ← orchestrates all agents with handoffs
├── app.py                 ← Gradio UI
├── .env                   ← OPENAI_API_KEY
├── requirements.txt
└── CLAUDE.md
```

## Tech Stack
- **OpenAI Agents SDK** (`openai-agents`) — core framework
- **Gradio** — web UI
- **Pydantic** — structured outputs between agents
- **Python 3.11+**
- **asyncio** — parallel tool execution
- **python-dotenv** — env management

## Agent Responsibilities

### 1. Research Agent (`agents/researcher.py`)
**Role:** Find real, recent, credible information about the issue
**Tools it uses:**
- `web_search(query)` — called 3 times in parallel:
  1. `"{issue} statistics data 2024 2025"`
  2. `"{issue} recent policy developments"`
  3. `"{issue} academic research findings"`
**Input:** issue (str), audience (str)
**Output:** `ResearchOutput` Pydantic model with fields:
- `key_statistics: list[str]`
- `recent_developments: list[str]`
- `academic_findings: list[str]`
- `sources: list[str]`

### 2. Framing Agent (`agents/framer.py`)
**Role:** Tailor the research to the specific audience's language, concerns, and priorities
**Tools it uses:**
- `get_audience_profile(audience)` — returns tone, language level, key concerns per audience
**Input:** `ResearchOutput` + audience (str)
**Output:** `FramedOutput` Pydantic model with fields:
- `executive_summary: str`
- `background: str`
- `key_evidence: list[str]`
- `framing_notes: str` (explains why framed this way)

### 3. Evaluator Agent (`agents/evaluator.py`)
**Role:** Quality check — catch bias, logical gaps, missing evidence
**Tools it uses:**
- `check_bias(text)` — flags loaded or one-sided language
- `check_logical_gaps(text)` — identifies claims without evidence
**Input:** `FramedOutput`
**Output:** `EvaluationOutput` Pydantic model with fields:
- `passed: bool`
- `bias_flags: list[str]`
- `logical_gaps: list[str]`
- `suggestions: list[str]`
- `revised_content: str` (fixed version if failed)

### 4. Writer Agent (`agents/writer.py`)
**Role:** Produce the final clean policy brief in professional format
**Tools it uses:**
- `format_brief(sections)` — assembles sections into final markdown
**Input:** `FramedOutput` + `EvaluationOutput`
**Output:** Final policy brief as formatted markdown string

## Tools Detail (`tools/search.py`)

### `web_search(query: str) -> str`
Wraps OpenAI's built-in web search tool. Returns top 3 results as formatted string.

### `get_audience_profile(audience: str) -> dict`
Static lookup — no API call needed. Returns:
```python
{
  "legislators": {
    "tone": "formal, data-driven, action-oriented",
    "concerns": ["cost", "feasibility", "constituent impact", "legal framework"],
    "language_level": "professional",
    "cta": "sponsor legislation, allocate funding"
  },
  "community": {
    "tone": "accessible, empathetic, empowering",
    "concerns": ["daily life impact", "fairness", "local relevance"],
    "language_level": "plain english",
    "cta": "attend town halls, contact representatives"
  },
  "press": {
    "tone": "newsworthy, concise, quotable",
    "concerns": ["newsworthiness", "human interest", "controversy"],
    "language_level": "journalistic",
    "cta": "publish story, request interviews"
  }
}
```

### `check_bias(text: str) -> list[str]`
Calls gpt-4o-mini to identify biased or loaded language. Returns list of flagged phrases.

### `check_logical_gaps(text: str) -> list[str]`
Calls gpt-4o-mini to identify claims without supporting evidence. Returns list of gaps.

### `format_brief(sections: dict) -> str`
Pure Python function — assembles the brief sections into formatted markdown output.

## Pydantic Models (`models/schemas.py`)
```python
class ResearchOutput(BaseModel):
    key_statistics: list[str]
    recent_developments: list[str]
    academic_findings: list[str]
    sources: list[str]

class FramedOutput(BaseModel):
    executive_summary: str
    background: str
    key_evidence: list[str]
    framing_notes: str

class EvaluationOutput(BaseModel):
    passed: bool
    bias_flags: list[str]
    logical_gaps: list[str]
    suggestions: list[str]
    revised_content: str

class PolicyBrief(BaseModel):
    title: str
    audience: str
    date: str
    executive_summary: str
    background: str
    key_evidence: list[str]
    recommendations: list[str]
    call_to_action: str
```

## Pipeline (`pipeline.py`)
```python
async def run(issue: str, audience: str) -> str:
    # 1. Input guardrail
    # 2. Run Research Agent
    # 3. Handoff to Framing Agent
    # 4. Handoff to Evaluator Agent
    # 5. Handoff to Writer Agent
    # 6. Return final brief
```

## Input Guardrail
Block requests where the issue is:
- Harmful or dangerous
- Not a real social/policy issue
- Gibberish or test input
- Asking to generate propaganda or one-sided attack content

If blocked, return a clear message explaining why.

## Gradio UI (`app.py`)
- Dropdown for preset issues OR free text input
- Radio buttons for audience: Legislators / Community / Press
- "Generate Brief" button
- Output: markdown rendered in Gradio textbox
- Loading state while agents run
- Error handling if pipeline fails

## Preset Issues
```python
PRESET_ISSUES = [
    "Climate change and renewable energy transition",
    "Healthcare access in rural areas",
    "Criminal justice reform and mass incarceration",
    "AI regulation and ethics",
    "Student debt and higher education affordability",
]
```

## Environment Variables
```
OPENAI_API_KEY=your-key-here
```

## Requirements
```
openai-agents
gradio
pydantic
python-dotenv
```

## Models Used
- Research Agent: `gpt-4o` (needs strong reasoning for research synthesis)
- Framing Agent: `gpt-4o` (needs strong writing ability)
- Evaluator Agent: `gpt-4o-mini` (cheaper, fast enough for checking)
- Writer Agent: `gpt-4o` (needs strong writing ability)

## Important Implementation Notes
1. Use OpenAI Agents SDK patterns — NOT raw `openai` client calls
2. Each agent defined with `Agent(name, instructions, tools, output_type)`
3. Handoffs use `Runner.run()` with agent as input
4. Web search uses the SDK's built-in `WebSearchTool()`
5. Parallel search: use `asyncio.gather()` for 3 simultaneous searches
6. Structured outputs: pass `output_type=ResearchOutput` to Agent
7. All pipeline functions must be `async`
8. Gradio: use `gr.Interface` with `async` function

## Build Order
1. `models/schemas.py` — Pydantic models first
2. `tools/search.py` — tools second
3. `agents/researcher.py` — Research Agent
4. `agents/framer.py` — Framing Agent
5. `agents/evaluator.py` — Evaluator Agent
6. `agents/writer.py` — Writer Agent
7. `pipeline.py` — wire agents together
8. `app.py` — Gradio UI last
