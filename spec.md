# Prompt Pipeline — Detailed Project Specification
## Task: Meeting Notes → Actions

**Course:** GenAI & Agentic AI Engineering · Day 2 Homework  
**Project Name:** The Prompt Pipeline — Meeting Notes → Actions  
**Estimated Time:** 2–3 hours  
**Deliverable:** A single Python file + three captured run outputs + one reflection paragraph

---

## 1. Project Overview

Build a **prompt-only meeting notes processor** — a linear chain of 3 LLM prompts that take a messy, unstructured meeting transcript and turn it into a structured summary, owner-assigned action items, and a ready-to-send follow-up email. Each prompt executes one discrete step, returns structured JSON, and passes that JSON as input to the next prompt. No RAG, no external tools, no scaffolding — only well-engineered prompts and the structured data flowing between them.

**Input:** A raw, messy meeting transcript (speaker turns, tangents, informal language, incomplete sentences)  
**Output:** A clean meeting summary + a list of action items each assigned to a named owner + a polished follow-up email

This pipeline mirrors a real-world workflow: every team meeting produces a wall of transcript text that someone has to manually parse into tasks. This pipeline automates that end-to-end.

---

## 2. Learning Objectives

| Objective | Description |
|---|---|
| Task decomposition | Break a complex task into atomic, sequenceable sub-tasks |
| Prompt engineering techniques | Apply role prompting, structured output, chain-of-thought, and goal-oriented prompting — one technique per stage |
| Structured handoffs | Use JSON as the contract between stages, not prose |
| Failure handling | Catch malformed JSON and retry with error context |
| Pipeline observability | Print every stage's input and output so the pipeline is inspectable end-to-end |

---

## 3. Task Definition

**Selected task: Meeting Notes → Actions**

| | |
|---|---|
| **Input** | A raw meeting transcript — speaker-labelled turns, filler words, tangents, incomplete sentences, informal shorthand |
| **Pipeline output** | A structured meeting summary + owner-assigned action items with deadlines + a polished follow-up email |
| **Why it's hard for one prompt** | The transcript must first be parsed and cleaned (Stage 1), then each action item must be reasoned about — who owns it, when is it due, how critical is it (Stage 2) — before a professional email can be written (Stage 3). Collapsing this into one prompt produces vague, inconsistent results. |

### 3.1 Example Input

```
[Transcript — Sprint Planning · 14 June]
Ravi: ok so let's kick off. We still haven't deployed the auth fix from last week.
Meera: yeah that's on me, I'll get it done. probably by end of week?
Ravi: ok cool. Also the client dashboard — Ankit, where are we?
Ankit: still blocked on the API keys from ops. I pinged them twice. no response.
Ravi: alright I'll follow up with ops today. Meera can you also review Ankit's PR once the keys land?
Meera: sure. Oh also — we need to decide on the new logging format before the next sprint.
Ravi: let's put that as an agenda item for next Thursday. who wants to own that proposal?
Ankit: I can draft something by Wednesday.
Ravi: perfect. anything else? ok, that's it then. let's wrap.
```

### 3.2 Expected Final Output (Stage 3)

```
Subject: Sprint Planning Follow-Up — Action Items (14 June)

Hi team,

Thanks for a productive session. Here's a summary of what we agreed:

**Summary:** We reviewed outstanding work from last sprint and planned blockers.
The auth fix is being expedited, the client dashboard is blocked on ops (being
escalated), and a logging format proposal is due before next Thursday's meeting.

**Action Items:**
- Meera: Deploy auth fix — by end of week (Friday 20 June)
- Ravi: Follow up with Ops re: API keys — today
- Meera: Review Ankit's PR once API keys land — after Ravi's blocker is cleared
- Ankit: Draft logging format proposal — by Wednesday 19 June

Please flag any blockers as soon as they arise.

Best,
[Your name]
```

---

## 4. Pipeline Architecture

### 4.1 Stage Shape

```
Stage 1 · UNDERSTAND   →   Stage 2 · REASON   →   Stage 3 · PRODUCE
(role + structured output)   (chain-of-thought)    (goal-oriented + constraints)
```

An optional **Stage 4 · CRITIQUE** may be added as a stretch goal (see §9).

### 4.2 Stage Definitions

#### Stage 1 — UNDERSTAND
- **Technique:** Role prompting + structured output
- **Input:** Raw meeting transcript (string)
- **Output:** A JSON object extracting all facts needed downstream
- **Responsibility:** Identify participants, meeting context, and every decision or commitment mentioned — even if stated informally

**Output JSON schema:**
```json
{
  "meeting_title": "string",
  "date": "string or null",
  "participants": ["string"],
  "summary_raw": "string — 2–3 sentence neutral summary of what was discussed",
  "decisions": ["string — each confirmed decision, one per item"],
  "commitments": [
    {
      "owner": "string — name of person who committed",
      "task": "string — what they committed to do",
      "deadline_raw": "string — exactly as stated, e.g. 'by end of week', 'Wednesday', null if unspecified",
      "blocked_by": "string or null — what is blocking this, if mentioned"
    }
  ],
  "open_questions": ["string — unresolved questions or items flagged for later"]
}
```

**Handling messy input:** If a speaker is unnamed (e.g. "Someone:"), use `"Unknown"`. If a deadline is ambiguous, capture it verbatim in `deadline_raw` — do not guess a date. If the transcript is too short or contains no commitments, set `commitments` to `[]` and `open_questions` to `["Transcript appears incomplete or contains no actionable content"]`.

---

#### Stage 2 — REASON
- **Technique:** Chain-of-thought (explicit step-by-step reasoning before committing to an answer)
- **Input:** JSON output from Stage 1
- **Output:** A JSON object with enriched, structured action items including priority, resolved deadlines, and a reasoning trace

**Reasoning the model must perform (chain-of-thought):**
1. For each commitment, assess urgency: is there an explicit deadline? Is anything blocked?
2. Resolve relative deadlines (e.g. "end of week", "Wednesday") into concrete labels: `TODAY`, `THIS_WEEK`, `NEXT_WEEK`, or `TBD`
3. Assign priority: `HIGH` if blocked or deadline is today/tomorrow; `MEDIUM` if this week; `LOW` if later or TBD
4. Note dependencies between action items (e.g. Meera's PR review depends on Ravi unblocking ops)

**Output JSON schema:**
```json
{
  "meeting_summary": "string — refined 2–3 sentence summary suitable for email",
  "action_items": [
    {
      "id": "A1",
      "owner": "string",
      "task": "string — cleaned, professional phrasing",
      "deadline_label": "TODAY | THIS_WEEK | NEXT_WEEK | TBD",
      "deadline_display": "string — human-readable, e.g. 'Friday 20 June' or 'by Wednesday'",
      "priority": "HIGH | MEDIUM | LOW",
      "depends_on": "string or null — ID of blocking action item, e.g. 'A2'",
      "why": "string — one sentence reasoning for priority/deadline assignment"
    }
  ],
  "open_questions": ["string"],
  "reasoning_trace": "string — full step-by-step reasoning before the final answer was produced"
}
```

The `reasoning_trace` field is the chain-of-thought output — the model must reason aloud here before producing the structured answer.

---

#### Stage 3 — PRODUCE
- **Technique:** Goal-oriented prompting + explicit output constraints
- **Input:** JSON from Stage 1 **and** JSON from Stage 2 (both passed together)
- **Output:** A ready-to-send follow-up email (plain text)
- **Responsibility:** Synthesise the structured data into a professional, concise follow-up email

**Constraints to enforce in the prompt:**
- Professional but not stiff — warm, direct tone
- Under 250 words total
- Must include: meeting title/date, 1-paragraph summary, bulleted action item list with owner + deadline
- Must include open questions if any exist
- Must NOT invent information not present in Stages 1 or 2
- Sign-off: `Best, [Your name]`
- Subject line must be included as the first line: `Subject: ...`

---

## 5. Functional Requirements

### 5.1 Core Rules (All Mandatory)

| # | Rule | Detail |
|---|---|---|
| R1 | **Three stages, three techniques** | Each stage is a separate LLM call labelled with its Day-2 technique: role, structured output, goal-oriented, or chain-of-thought |
| R2 | **Structured handoff** | Every stage returns JSON; the next stage consumes that JSON — no stage reads raw prose from the stage before it |
| R3 | **Chain-of-thought in at least one stage** | Stage 2 must reason step-by-step before producing its JSON answer |
| R4 | **Survive a bad input** | Feed one deliberately broken input (missing field / gibberish / wrong language) and handle gracefully — skip, default, or ask, and document the choice |
| R5 | **Glass pipeline** | Each run prints every stage's full input and output so the pipeline is inspectable end-to-end |
| R6 | **Three proof runs** | Run the full pipeline on three inputs; at least one must be a tricky or edge-case input; capture all outputs |
| R7 | **Name the weak link** | One paragraph: which stage is weakest, how you'd detect it, and what a tool or retrieval layer would fix |

---

## 6. Technical Specification

### 6.1 Code Structure

The entire implementation lives in **one Python file**. Recommended structure:

```python
# ── Configuration ──────────────────────────────────────────────
OPENROUTER_KEY = "..."            # from Day 1

# ── Prompt templates ───────────────────────────────────────────
PROMPT_1 = """..."""   # role + structured output
PROMPT_2 = """..."""   # chain-of-thought
PROMPT_3 = """..."""   # goal-oriented + constraints

# ── LLM helper ─────────────────────────────────────────────────
def call_llm(prompt: str) -> str:
    """Single call to OpenRouter; returns raw string response."""
    ...

# ── JSON parser with retry ──────────────────────────────────────
def parse_json(response: str, prompt: str, max_retries: int = 2) -> dict:
    """Try to parse JSON; on failure, re-send with the error message."""
    ...

# ── Stage functions ─────────────────────────────────────────────
def stage1_understand(transcript: str) -> dict:
    """Role + structured output. Extracts participants, commitments, decisions."""
    ...

def stage2_reason(brief: dict) -> dict:
    """Chain-of-thought. Assigns priorities, resolves deadlines, notes dependencies."""
    ...

def stage3_produce(brief: dict, plan: dict) -> str:
    """Goal-oriented + constraints. Writes the follow-up email."""
    ...

# ── Runner ─────────────────────────────────────────────────────
def show(label: str, content) -> None:
    """Pretty-print a stage label and its content."""
    ...

def run(transcript: str, run_label: str = ""):
    """Chain stages, print each, return final email."""
    print_run_header(run_label, transcript)
    brief  = stage1_understand(transcript);  show("STAGE 1 · UNDERSTAND", brief)
    plan   = stage2_reason(brief);           show("STAGE 2 · REASON", plan)
    email  = stage3_produce(brief, plan);    show("STAGE 3 · PRODUCE", email, input_content=(brief, plan))
    print("✅  Run complete.\n")
    return email

# ── Test inputs ─────────────────────────────────────────────────
TRANSCRIPT_1 = """..."""   # normal sprint planning meeting
TRANSCRIPT_2 = """..."""   # tricky: multiple owners, vague deadlines
TRANSCRIPT_3 = """..."""   # edge case: no action items, just discussion
BAD_INPUT     = """..."""   # broken: gibberish / empty / wrong language

if __name__ == "__main__":
    run(TRANSCRIPT_1, "RUN 1 of 4 — Normal sprint meeting")
    run(TRANSCRIPT_2, "RUN 2 of 4 — Tricky (vague deadlines, multiple owners)")
    run(TRANSCRIPT_3, "RUN 3 of 4 — Edge case (discussion only, no action items)")
    run(BAD_INPUT,    "RUN 4 of 4 — Bad input (graceful degradation)")
```

### 6.2 LLM API

Use the **OpenRouter** API key from Day 1. Any model available on OpenRouter is permitted.

```python
import requests

def call_llm(prompt: str) -> str:
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {OPENROUTER_KEY}"},
        json={
            "model": "openai/gpt-4o-mini",   # or your preferred model
            "messages": [{"role": "user", "content": prompt}]
        }
    )
    return response.json()["choices"][0]["message"]["content"]
```

### 6.3 JSON Parsing & Retry

Malformed JSON from a stage must not crash the pipeline. Implement a parse-and-retry loop:

```python
import json

def parse_json(response: str, prompt: str, max_retries: int = 2) -> dict:
    for attempt in range(max_retries + 1):
        try:
            # Strip markdown fences if present
            clean = response.strip().removeprefix("```json").removesuffix("```").strip()
            return json.loads(clean)
        except json.JSONDecodeError as e:
            if attempt == max_retries:
                raise
            # Re-ask with the error context
            response = call_llm(
                f"{prompt}\n\nYour previous response was invalid JSON.\n"
                f"Error: {e}\nResponse: {response}\n\nReturn only valid JSON."
            )
```

### 6.4 Prompt Templates

Write one `PROMPT_N` constant per stage. The prompts are the core intellectual deliverable — write them carefully.

**PROMPT_1 (Stage 1) must include:**
- Role: `"You are a professional meeting analyst…"`
- Instruction to return only valid JSON, no prose, no markdown fences
- The full JSON schema (field names, types, and descriptions)
- Instruction: if a speaker's name is unknown, use `"Unknown"`
- Instruction: capture deadlines verbatim, do not convert or infer dates
- Instruction: if the transcript has no commitments, return `"commitments": []`

**PROMPT_2 (Stage 2) must include:**
- The injected Stage 1 JSON (`{brief}`)
- An explicit instruction: *"Think step by step before producing your final answer. Record your reasoning in the `reasoning_trace` field."*
- Rules for deadline resolution: `TODAY`, `THIS_WEEK`, `NEXT_WEEK`, or `TBD`
- Rules for priority: `HIGH` if blocked or due today/tomorrow; `MEDIUM` if this week; `LOW` if later/TBD
- Instruction to identify dependencies between action items using their `id` fields
- The full output JSON schema

**PROMPT_3 (Stage 3) must include:**
- Both Stage 1 JSON (`{brief}`) and Stage 2 JSON (`{plan}`) injected
- Goal: *"Write a professional follow-up email for this meeting."*
- Hard constraints:
  - Under 250 words
  - Begin with `Subject: [Meeting title] Follow-Up — [date if known]`
  - Include a 1-paragraph summary
  - Bullet each action item as: `- [Owner]: [task] — by [deadline_display]`
  - List open questions if any
  - Sign off: `Best,\n[Your name]`
  - Do not invent any information not present in the input JSON

---

## 7. Data Flow Diagram

```
Raw Meeting Transcript (string)
       │
       ▼
┌──────────────────────────────────────┐
│  STAGE 1 · UNDERSTAND                │
│  Technique: role + structured output │
│  Input:  raw transcript text         │
│  Output: {                           │
│    meeting_title, date,              │
│    participants, summary_raw,        │
│    decisions, commitments[],         │
│    open_questions[]                  │
│  }                                   │
└──────────────────────────────────────┘
       │
       │  brief (facts JSON)
       ▼
┌──────────────────────────────────────┐
│  STAGE 2 · REASON                    │
│  Technique: chain-of-thought         │
│  Input:  brief JSON                  │
│  Output: {                           │
│    meeting_summary,                  │
│    action_items[{                    │
│      id, owner, task,                │
│      deadline_label,                 │
│      deadline_display,               │
│      priority, depends_on, why       │
│    }],                               │
│    open_questions[],                 │
│    reasoning_trace                   │
│  }                                   │
└──────────────────────────────────────┘
       │
       │  brief + plan (both JSONs)
       ▼
┌──────────────────────────────────────┐
│  STAGE 3 · PRODUCE                   │
│  Technique: goal + constraints       │
│  Input:  brief + plan JSON           │
│  Output: follow-up email (string)    │
│    Subject: ...                      │
│    Summary paragraph                 │
│    Bulleted action items             │
│    Open questions (if any)           │
│    Sign-off                          │
└──────────────────────────────────────┘
       │
       ▼
 Follow-up Email (printed to terminal)
```

---

## 8. UI Specification

> This project is a **CLI tool** — there is no web or graphical UI. The "UI" is the terminal output. The following spec defines what the terminal output must look like and behave like.

### 8.1 Output Format

Each stage is printed as a clearly separated block using a consistent structure. The content of INPUT and OUTPUT differs per stage — see stage-specific rules below.

**General block shape:**
```
════════════════════════════════════════
 STAGE N · LABEL
════════════════════════════════════════
INPUT:
  <stage-specific input — see below>

OUTPUT:
  <stage-specific output — see below>
════════════════════════════════════════
```

**Stage 1 · UNDERSTAND**
- INPUT: the raw meeting transcript, indented 2 spaces, printed as-is (not JSON)
- OUTPUT: the extracted `brief` JSON, pretty-printed with `json.dumps(data, indent=2)`

**Stage 2 · REASON**
- INPUT: the Stage 1 `brief` JSON, pretty-printed
- OUTPUT: the `plan` JSON including `action_items`, `reasoning_trace`, etc., pretty-printed

**Stage 3 · PRODUCE**
- INPUT: both Stage 1 `brief` and Stage 2 `plan` JSON objects, printed as a labelled pair:
  ```
  INPUT (brief):
    { ... stage 1 JSON ... }

  INPUT (plan):
    { ... stage 2 JSON ... }
  ```
- OUTPUT: the follow-up email as plain text (not JSON) — printed verbatim, indented 2 spaces, preserving the `Subject:` line, paragraphs, bullet list, and sign-off exactly as returned by the model

After Stage 3, print a final summary line:

```
✅  Run complete.
```

For the bad-input run, precede the output with a clearly marked block:

```
⚠️  BAD INPUT — Graceful degradation test
    Input: <first 80 chars of the broken transcript>
════════════════════════════════════════
```

The bad-input run must still attempt all three stages. If Stage 1 produces `"commitments": []` and an open-question flag, Stages 2 and 3 must run on that partial output rather than aborting — so the pipeline degrades gracefully end-to-end.

### 8.2 Pretty-printing JSON

All JSON output must be formatted with `json.dumps(data, indent=2)` — never raw single-line JSON.

### 8.3 Show Function (Reference Implementation)

The `show` function handles three content types: dict (JSON stages), str (Stage 3 email output), and a two-dict tuple (Stage 3 dual-JSON input display).

```python
def show(label: str, content, input_content=None) -> None:
    divider = "═" * 44
    print(f"\n{divider}")
    print(f" {label}")
    print(divider)
    if input_content is not None:
        # Stage 3: two JSON inputs, then plain-text output
        brief, plan = input_content
        print("INPUT (brief):")
        print("  " + json.dumps(brief, indent=2).replace("\n", "\n  "))
        print("\nINPUT (plan):")
        print("  " + json.dumps(plan, indent=2).replace("\n", "\n  "))
        print("\nOUTPUT:")
        for line in content.splitlines():
            print(f"  {line}")
    elif isinstance(content, dict):
        # Stages 1 & 2: JSON output
        print(json.dumps(content, indent=2))
    else:
        # Plain-text output (Stage 3 email, if called without input_content)
        print(content)

# Usage in run():
show("STAGE 1 · UNDERSTAND", brief)          # dict
show("STAGE 2 · REASON", plan)               # dict
show("STAGE 3 · PRODUCE", email,             # str + dual-JSON input
     input_content=(brief, plan))
```

### 8.4 Error Display

If `parse_json` exhausts its retries, print a structured error block before raising:

```
════════════════════════════════════════
 ❌  STAGE N PARSE FAILURE
════════════════════════════════════════
Raw response:
  <raw LLM output>

Last error:
  <json.JSONDecodeError message>
════════════════════════════════════════
```

### 8.5 Run Header

Print a run header before each pipeline invocation. Use the exact run labels defined in §6.1 so outputs are traceable to their input:

```
╔══════════════════════════════════════╗
║  RUN 1 of 4 — Normal sprint meeting  ║
╚══════════════════════════════════════╝
Transcript: "[Transcript — Sprint Planning · 14 June]..."  (first 80 chars)
```

The four run labels are:
- `RUN 1 of 4 — Normal sprint meeting`
- `RUN 2 of 4 — Tricky (vague deadlines, multiple owners)`
- `RUN 3 of 4 — Edge case (discussion only, no action items)`
- `RUN 4 of 4 — Bad input (graceful degradation)`

This makes it unambiguous which transcript produced which output when all four runs are captured in a single file.

### 8.6 Colour (Optional Enhancement)

If using a terminal that supports ANSI codes, colour-code stage labels for readability:

| Stage | Colour |
|---|---|
| STAGE 1 · UNDERSTAND | Cyan |
| STAGE 2 · REASON | Yellow |
| STAGE 3 · PRODUCE | Green |
| Run header (╔ box) | Blue |
| Errors / bad input / ❌ | Red |
| ✅  Run complete | Green |

Use `colorama` or plain ANSI escape codes. Colour is optional — the pipeline must be fully readable without it.

### 8.7 Annotated Terminal Walkthrough

Below is what a complete Run 1 looks like in the terminal, using the Sprint Planning transcript from §3.1. This is the exact output shape the pipeline must produce — not approximate.

```
╔══════════════════════════════════════╗
║  RUN 1 of 4 — Normal sprint meeting  ║
╚══════════════════════════════════════╝
Transcript: "[Transcript — Sprint Planning · 14 June] Ravi: ok so let's kick ..."

════════════════════════════════════════
 STAGE 1 · UNDERSTAND
════════════════════════════════════════
INPUT:
  [Transcript — Sprint Planning · 14 June]
  Ravi: ok so let's kick off. We still haven't deployed the auth fix from last week.
  Meera: yeah that's on me, I'll get it done. probably by end of week?
  Ravi: ok cool. Also the client dashboard — Ankit, where are we?
  Ankit: still blocked on the API keys from ops. I pinged them twice. no response.
  Ravi: alright I'll follow up with ops today. Meera can you also review Ankit's PR once the keys land?
  Meera: sure. Oh also — we need to decide on the new logging format before the next sprint.
  Ravi: let's put that as an agenda item for next Thursday. who wants to own that proposal?
  Ankit: I can draft something by Wednesday.
  Ravi: perfect. anything else? ok, that's it then. let's wrap.

OUTPUT:
  {
    "meeting_title": "Sprint Planning",
    "date": "14 June",
    "participants": ["Ravi", "Meera", "Ankit"],
    "summary_raw": "The team reviewed last sprint blockers and planned next steps. The auth fix is delayed, the client dashboard is blocked on ops API keys, and a logging format proposal was assigned for next sprint.",
    "decisions": [
      "Logging format decision deferred to next Thursday's agenda"
    ],
    "commitments": [
      {
        "owner": "Meera",
        "task": "Deploy the auth fix",
        "deadline_raw": "by end of week",
        "blocked_by": null
      },
      {
        "owner": "Ravi",
        "task": "Follow up with ops about API keys",
        "deadline_raw": "today",
        "blocked_by": null
      },
      {
        "owner": "Meera",
        "task": "Review Ankit's PR",
        "deadline_raw": null,
        "blocked_by": "API keys from ops"
      },
      {
        "owner": "Ankit",
        "task": "Draft logging format proposal",
        "deadline_raw": "by Wednesday",
        "blocked_by": null
      }
    ],
    "open_questions": []
  }
════════════════════════════════════════

════════════════════════════════════════
 STAGE 2 · REASON
════════════════════════════════════════
INPUT:
  { ... stage 1 JSON as above ... }

OUTPUT:
  {
    "meeting_summary": "The sprint planning session addressed last week's carry-overs and current blockers. The auth fix and API key escalation are high priority; the logging format proposal has a mid-week deadline.",
    "action_items": [
      {
        "id": "A1",
        "owner": "Ravi",
        "task": "Follow up with Ops team regarding API keys",
        "deadline_label": "TODAY",
        "deadline_display": "today",
        "priority": "HIGH",
        "depends_on": null,
        "why": "Explicit 'today' deadline and blocks another action item (A3)"
      },
      {
        "id": "A2",
        "owner": "Meera",
        "task": "Deploy auth fix",
        "deadline_label": "THIS_WEEK",
        "deadline_display": "by end of week (Friday)",
        "priority": "HIGH",
        "depends_on": null,
        "why": "Overdue from last sprint; 'end of week' resolves to THIS_WEEK"
      },
      {
        "id": "A3",
        "owner": "Meera",
        "task": "Review Ankit's PR",
        "deadline_label": "TBD",
        "deadline_display": "after API keys land",
        "priority": "MEDIUM",
        "depends_on": "A1",
        "why": "Blocked on A1 (Ravi's ops follow-up); no fixed deadline otherwise"
      },
      {
        "id": "A4",
        "owner": "Ankit",
        "task": "Draft logging format proposal",
        "deadline_label": "THIS_WEEK",
        "deadline_display": "by Wednesday",
        "priority": "MEDIUM",
        "depends_on": null,
        "why": "Wednesday deadline is mid-week; not blocked"
      }
    ],
    "open_questions": [],
    "reasoning_trace": "A1 (Ravi/ops) must go first — it has an explicit 'today' and is a blocker for A3. A2 (Meera/auth) is end-of-week, HIGH because it's a carry-over. A3 depends on A1 so no fixed deadline — TBD. A4 is Wednesday, standalone, MEDIUM."
  }
════════════════════════════════════════

════════════════════════════════════════
 STAGE 3 · PRODUCE
════════════════════════════════════════
INPUT (brief):
  { ... stage 1 JSON ... }

INPUT (plan):
  { ... stage 2 JSON ... }

OUTPUT:
  Subject: Sprint Planning Follow-Up — Action Items (14 June)

  Hi team,

  Thanks for a productive session. Here's a summary of what we covered:

  We reviewed outstanding work from last sprint and unblocked current priorities. The
  auth fix is being expedited, the client dashboard is blocked on ops API keys (being
  escalated today), and a logging format proposal is due by Wednesday.

  Action Items:
  - Ravi: Follow up with Ops re: API keys — today (HIGH)
  - Meera: Deploy auth fix — by end of week / Friday (HIGH)
  - Meera: Review Ankit's PR — after API keys land, depends on Ravi's follow-up (MEDIUM)
  - Ankit: Draft logging format proposal — by Wednesday (MEDIUM)

  Please flag any blockers as soon as they come up.

  Best,
  [Your name]
════════════════════════════════════════

✅  Run complete.
```

**Key things to verify against this walkthrough:**
- Stage 1 INPUT is raw transcript text, not JSON
- Stage 2 INPUT is the Stage 1 JSON (not the transcript)
- Stage 3 INPUT shows both JSONs, labelled `(brief)` and `(plan)`
- Stage 3 OUTPUT is the email as plain text — no JSON wrapper, no extra quotes
- The `reasoning_trace` appears inside the Stage 2 JSON, not as a separate print block
- The `✅  Run complete.` line appears after Stage 3, not after each stage

---

## 9. Stretch Goals (Optional)

### 9.1 Stage 4 — Self-Check / Critique

Add a fourth stage that reviews the Stage 3 output against a quality rubric and returns:
```json
{
  "passes": true | false,
  "score": 0–10,
  "issues": ["..."],
  "verdict": "ACCEPT | REDO"
}
```
If `verdict == "REDO"`, re-run Stage 3 with the critique JSON appended as additional context. Implement a max-redo guard (e.g. 2 attempts) to prevent infinite loops.

### 9.2 Bulletproof Handoff

Extend `parse_json` to:
- Strip markdown fences (` ```json ... ``` `)
- Attempt to extract JSON from within surrounding prose using regex
- Apply a max-attempts guard (default: 3)
- Log each retry attempt with its error

### 9.3 Model Mixing

Run Stage 2 (REASON) on a different model than Stages 1 and 3. Compare the decisions produced across models. Document differences in the reflection paragraph.

### 9.4 Few-Shot Preview (Day 3 Preview)

In the stage you identify as weakest, add 1–2 worked examples directly in the prompt and note the quality improvement. This previews Day 3's few-shot prompting topic.

---

## 10. Submission Checklist

| # | Requirement | Done? |
|---|---|---|
| 1 | Single Python file containing all code | ☐ |
| 2 | At least 3 stages, each labelled with its technique | ☐ |
| 3 | JSON handoff between every adjacent stage | ☐ |
| 4 | At least one chain-of-thought stage (Stage 2) | ☐ |
| 5 | `parse_json` with retry on invalid JSON | ☐ |
| 6 | Three full captured runs (all stages printed) | ☐ |
| 7 | At least one tricky input among the three runs | ☐ |
| 8 | One deliberately broken input run handled gracefully | ☐ |
| 9 | Reflection paragraph: weakest stage + fix | ☐ |
| 10 | Every run is readable top-to-bottom | ☐ |

---

## 11. Evaluation Criteria

| Criterion | Weight | What "good" looks like |
|---|---|---|
| Prompt quality | High | Each prompt is tight, specific, and correctly applies its labelled technique |
| JSON schema design | High | Fields are well-named, typed, and sufficient for the next stage |
| Handoff correctness | High | No stage reads raw prose; every stage's input is structured JSON |
| Failure handling | Medium | Bad input produces a graceful, documented response — not a crash |
| Observability | Medium | A reader can follow exactly what happened at each stage from the printed output |
| Reflection | Medium | Honest identification of the weakest stage with a concrete, reasoned fix |
| Stretch goals | Bonus | Stage 4, bulletproof retry, model mixing, or few-shot — any one earns bonus credit |

---

## 12. Key Concepts Summary

| Term | Definition |
|---|---|
| **Pipeline** | A linear chain of LLM calls where each call's output is the next call's input |
| **Stage** | One LLM call with a named technique, a JSON input, and a JSON output |
| **Structured handoff** | Passing JSON (not prose) between stages so downstream prompts can reliably reference fields |
| **Chain-of-thought** | Instructing the model to reason step-by-step before producing its final answer |
| **Role prompting** | Assigning the model a persona or expertise role at the start of the prompt |
| **Goal-oriented prompting** | Specifying the desired end-state and constraints rather than the method |
| **Parse-and-retry** | Catching a JSON parse error and re-prompting the model with the error message |
| **Graceful degradation** | Handling bad input without crashing — by defaulting, skipping, or flagging |

---

*GenAI & Agentic AI Engineering · Student Programme · Day 2 Homework — The Prompt Pipeline*
