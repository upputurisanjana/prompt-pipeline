#!/usr/bin/env python3
"""
Prompt Pipeline — Meeting Notes → Actions
GenAI & Agentic AI Engineering · Day 2 Homework

A linear chain of 3 LLM prompts that transforms messy meeting transcripts
into structured summaries, prioritized action items, and polished follow-up emails.
"""

import requests
import json
import re
import os
import sys
from datetime import date
from pathlib import Path
from typing import Optional

# ── Configuration ──────────────────────────────────────────────
# Load .env file if exists
env_file = Path(__file__).parent / ".env"
if env_file.exists():
    for line in env_file.read_text().splitlines():
        if line.strip() and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())

OPENROUTER_KEY = os.environ.get("OPENROUTER_API_KEY", "")
MODEL = os.environ.get("PIPELINE_MODEL", "openai/gpt-4o-mini")

# ── Prompt templates ───────────────────────────────────────────
PROMPT_1 = """You are a professional meeting analyst with expertise in extracting structured information from raw, messy transcripts.

Your task: Read the meeting transcript below and extract all relevant information into a precise JSON object.

RULES:
- Return ONLY valid JSON. No prose, no markdown fences, no explanation.
- If a speaker's name is unknown, use "Unknown".
- Capture deadlines VERBATIM — do not convert, infer, or normalise dates.
- If blocked_by is not explicitly mentioned, use null.
- If the transcript has no commitments, set commitments to [] and add a note in open_questions.
- Include every commitment, even informally stated ones (e.g. "I'll handle that", "sure").

OUTPUT SCHEMA (return exactly this structure):
{{
  "meeting_title": "string",
  "date": "string or null",
  "participants": ["string"],
  "summary_raw": "2-3 sentence neutral summary of what was discussed",
  "decisions": ["each confirmed decision, one per item"],
  "commitments": [
    {{
      "owner": "name of person who committed",
      "task": "what they committed to do",
      "deadline_raw": "exactly as stated, e.g. 'by end of week' — null if unspecified",
      "blocked_by": "what is blocking this, or null"
    }}
  ],
  "open_questions": ["unresolved questions or items flagged for later"]
}}

TRANSCRIPT:
{transcript}"""

PROMPT_2 = """You are a project coordinator reasoning carefully about meeting commitments.

Today's date is {today}.

Below is structured data extracted from a meeting transcript. Your task is to enrich each commitment into a fully specified action item by reasoning step by step.

THINK STEP BY STEP before producing your final answer. Record ALL your reasoning in the reasoning_trace field — this is mandatory.

REASONING RULES:
1. For each commitment, assess urgency: explicit deadline? blocked by something?
2. Resolve relative deadlines into one of: TODAY, THIS_WEEK, NEXT_WEEK, TBD
   - "today" / "right now" → TODAY
   - "end of week", "Friday", "Wednesday", "this week" → THIS_WEEK (only if that day has not yet passed this week)
   - "next Thursday", "next week" → NEXT_WEEK
   - vague, unspecified, or dependent, or a day that has already passed this week → TBD
3. Assign priority:
   - HIGH: deadline is TODAY, or this item is blocked/blocking another
   - MEDIUM: deadline is THIS_WEEK or NEXT_WEEK
   - LOW: TBD or later
4. Identify dependencies between items using their A1/A2/... IDs
5. Number action items A1, A2, A3... in descending priority order

RULES:
- Return ONLY valid JSON. No prose, no markdown fences.
- reasoning_trace must be filled — do not leave it empty.

OUTPUT SCHEMA:
{{
  "meeting_summary": "refined 2-3 sentence summary suitable for a follow-up email",
  "action_items": [
    {{
      "id": "A1",
      "owner": "string",
      "task": "cleaned, professional phrasing of the task",
      "deadline_label": "TODAY | THIS_WEEK | NEXT_WEEK | TBD",
      "deadline_display": "human-readable, e.g. 'Friday 20 June' or 'by Wednesday'",
      "priority": "HIGH | MEDIUM | LOW",
      "depends_on": "ID of blocking item or null",
      "why": "one sentence: why this priority and deadline"
    }}
  ],
  "open_questions": ["string"],
  "reasoning_trace": "your full step-by-step reasoning before producing the answer"
}}

STAGE 1 DATA:
{brief}"""

PROMPT_3 = """You are a professional communications writer. Your task is to write a concise, polished follow-up email for this meeting.

HARD CONSTRAINTS:
- Under 250 words total
- First line must be: Subject: [meeting title] Follow-Up — [date if known]
- Include exactly one summary paragraph
- Bullet each action item as: - [Owner]: [task] — by [deadline_display] ([priority])
- If depends_on is set, add "(depends on [owner of blocking item])" after the deadline
- List open questions if any exist (skip this section if open_questions is empty)
- Sign off exactly as: Best,\\n[Your name]
- Tone: professional but warm — direct, not stiff
- Do NOT invent any information not present in the input data

STAGE 1 DATA (meeting facts):
{brief}

STAGE 2 DATA (enriched action items):
{plan}

Write the email now. Return plain text only — no JSON, no markdown."""

# ── LLM helper ─────────────────────────────────────────────────
def call_llm(prompt: str, show_progress: bool = True) -> str:
    """Single call to OpenRouter; returns raw string response."""
    if show_progress:
        print("  ⟳ Calling LLM...", end="", flush=True)
    
    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_KEY}",
                "HTTP-Referer": "https://prompt-pipeline.app",
                "X-Title": "Prompt Pipeline Meeting Notes",
            },
            json={
                "model": "openai/gpt-4o-mini",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
            },
            timeout=60,
        )
        
        if response.status_code == 401:
            if show_progress:
                print("\r  ✗ Error: Invalid API key", flush=True)
            raise ValueError("Invalid API key. Check OPENROUTER_API_KEY in .env file.")
        
        if response.status_code == 402:
            if show_progress:
                print("\r  ✗ Error: No credits", flush=True)
            raise ValueError("OpenRouter account has no credits. Add credits at https://openrouter.ai")
        
        response.raise_for_status()
        data = response.json()
        
        if "error" in data:
            if show_progress:
                print(f"\r  ✗ API error", flush=True)
            raise ValueError(f"API error: {data['error'].get('message', data['error'])}")
        
        if show_progress:
            print("\r  ✓ Response received", flush=True)
        
        return data["choices"][0]["message"]["content"]
    
    except requests.exceptions.RequestException as e:
        if show_progress:
            print(f"\r  ✗ Network error", flush=True)
        raise ValueError(f"Network error: {e}")

# ── JSON parser with retry ──────────────────────────────────────
def parse_json(response: str, prompt: str, max_retries: int = 2) -> dict:
    """Try to parse JSON; on failure, re-send with the error message."""
    for attempt in range(max_retries + 1):
        try:
            clean = response.strip()
            # Strip markdown fences
            clean = re.sub(r'^```(?:json)?\s*', '', clean, flags=re.MULTILINE)
            clean = re.sub(r'\s*```$', '', clean, flags=re.MULTILINE)
            clean = clean.strip()
            # Extract JSON if wrapped in prose
            match = re.search(r'\{[\s\S]*\}', clean)
            if match:
                clean = match.group(0)
            return json.loads(clean)
        except json.JSONDecodeError as e:
            if attempt == max_retries:
                raise RuntimeError(
                    f"Failed to parse JSON after {max_retries} retries.\n"
                    f"Last error: {e}\nRaw response:\n{response}"
                )
            print(f"  ⟳ JSON parse failed, retrying ({attempt + 1}/{max_retries})...", flush=True)
            retry_prompt = (
                f"{prompt}\n\n"
                f"Your previous response was invalid JSON.\n"
                f"Error: {e}\n"
                f"Response that failed:\n{response}\n\n"
                f"Return ONLY valid JSON matching the schema above. No prose. No fences."
            )
            response = call_llm(retry_prompt, show_progress=False)

# ── Stage functions ─────────────────────────────────────────────
def stage1_understand(transcript: str) -> dict:
    """Role + structured output. Extracts participants, commitments, decisions."""
    prompt = PROMPT_1.format(transcript=transcript.strip())
    raw = call_llm(prompt)
    return parse_json(raw, prompt)

def stage2_reason(brief: dict) -> dict:
    """Chain-of-thought. Assigns priorities, resolves deadlines, notes dependencies."""
    prompt = PROMPT_2.format(brief=json.dumps(brief, indent=2), today=date.today().isoformat())
    raw = call_llm(prompt)
    return parse_json(raw, prompt)

def stage3_produce(brief: dict, plan: dict) -> str:
    """Goal-oriented + constraints. Writes the follow-up email."""
    prompt = PROMPT_3.format(brief=json.dumps(brief, indent=2), plan=json.dumps(plan, indent=2))
    return call_llm(prompt)

# ── Runner ─────────────────────────────────────────────────────
def print_run_header(run_label: str, transcript: str) -> None:
    """Print run header."""
    print("\n" + "╔" + "═" * 46 + "╗")
    print(f"║  {run_label:<44}║")
    print("╚" + "═" * 46 + "╝")
    preview = transcript[:75].replace("\n", " ")
    print(f'  Transcript: "{preview}..."')

def run(transcript: str, run_label: str = "") -> Optional[str]:
    """Chain stages, print each, return final email."""
    try:
        print_run_header(run_label, transcript)
        
        # Stage 1
        divider = "═" * 44
        print(f"\n{divider}")
        print(" STAGE 1 · UNDERSTAND")
        print(divider)
        print("INPUT:")
        for line in transcript.splitlines():
            print(f"  {line}")
        print()
        
        brief = stage1_understand(transcript)
        
        print("\nOUTPUT:")
        print(json.dumps(brief, indent=2))
        print(divider)
        
        # Stage 2
        print(f"\n{divider}")
        print(" STAGE 2 · REASON")
        print(divider)
        print("INPUT:")
        print(json.dumps(brief, indent=2))
        print()
        
        plan = stage2_reason(brief)
        
        print("\nOUTPUT:")
        print(json.dumps(plan, indent=2))
        print(divider)
        
        # Stage 3
        print(f"\n{divider}")
        print(" STAGE 3 · PRODUCE")
        print(divider)
        print("INPUT (brief):")
        print("  " + json.dumps(brief, indent=2).replace("\n", "\n  "))
        print("\nINPUT (plan):")
        print("  " + json.dumps(plan, indent=2).replace("\n", "\n  "))
        print()
        
        email = stage3_produce(brief, plan)
        
        print("\nOUTPUT:")
        for line in email.splitlines():
            print(f"  {line}")
        print(divider)
        
        print("\n✅  Run complete.")
        return email
        
    except ValueError as e:
        print(f"\n❌  Error: {e}")
        return None
    except Exception as e:
        print(f"\n❌  Unexpected error: {e}")
        return None

# ── Test inputs ─────────────────────────────────────────────────
TRANSCRIPT_1 = """[Transcript — Sprint Planning · 14 June]
Ravi: ok so let's kick off. We still haven't deployed the auth fix from last week.
Meera: yeah that's on me, I'll get it done. probably by end of week?
Ravi: ok cool. Also the client dashboard — Ankit, where are we?
Ankit: still blocked on the API keys from ops. I pinged them twice. no response.
Ravi: alright I'll follow up with ops today. Meera can you also review Ankit's PR once the keys land?
Meera: sure. Oh also — we need to decide on the new logging format before the next sprint.
Ravi: let's put that as an agenda item for next Thursday. who wants to own that proposal?
Ankit: I can draft something by Wednesday.
Ravi: perfect. anything else? ok, that's it then. let's wrap."""

TRANSCRIPT_2 = """[Transcript — Q3 Roadmap · 22 June]
Sara: so the mobile redesign — we said we'd have specs ready, right?
Tom: yeah I think so? or was that next quarter
Sara: I'm pretty sure we committed to it. anyway someone needs to own that.
Tom: I can take a first pass but I'll need design input
Sara: ok. and the API migration, that's definitely this quarter
Tom: agreed. we also need to update the docs but honestly whenever
Sara: let's say Priya handles docs since she knows the old system
Tom: sure. oh and the infra costs review — finance has been asking
Sara: that's on me, I'll pull it together before the board meeting
Tom: when's that again?
Sara: next Friday I think. maybe Thursday. one of those.
Tom: ok. anything else? I think we're good."""

TRANSCRIPT_3 = """[Transcript — Design Review · 10 June]
Jamie: so I wanted to share the new color system we've been exploring.
Alex: I love the direction. The teal with the warm neutrals is really working.
Jamie: Right, and we've been thinking about typography too. Moving away from the slab serif.
Alex: That makes sense. The current one feels a bit heavy at small sizes.
Jamie: Exactly. Anyway just wanted to get your read on it.
Alex: I think it's solid. Let's keep going in this direction.
Jamie: Great, let's catch up again next week."""

BAD_INPUT = """asdflkj qwerty 12345 
this is not a meeting transcript
ñøñšëñšė ïñpüt
[???]"""

# ── Main ───────────────────────────────────────────────────────
if __name__ == "__main__":
    if not OPENROUTER_KEY:
        print("❌ ERROR: OPENROUTER_API_KEY not found")
        print("\n   Set it in .env file:")
        print("   OPENROUTER_API_KEY=sk-or-v1-...")
        print("\n   Or via environment variable:")
        print("   export OPENROUTER_API_KEY='sk-or-v1-...'")
        sys.exit(1)
    
    print("═" * 48)
    print(" PROMPT PIPELINE · Meeting Notes → Actions")
    print("═" * 48)
    print(f" Model: openai/gpt-4o-mini")
    print(f" API: OpenRouter")
    print("═" * 48)
    
    results = []
    
    # Run all 4 test cases
    results.append(run(TRANSCRIPT_1, "RUN 1/4 — Normal sprint meeting"))
    results.append(run(TRANSCRIPT_2, "RUN 2/4 — Tricky (vague deadlines)"))
    results.append(run(TRANSCRIPT_3, "RUN 3/4 — Edge case (no actions)"))
    
    print("\n" + "═" * 48)
    print(" RUN 4/4 — BAD INPUT TEST (Graceful Degradation)")
    print("═" * 48)
    print(f"  Testing with: {BAD_INPUT[:60]}...")
    results.append(run(BAD_INPUT, "RUN 4/4 — Bad input"))
    
    # Summary
    print("\n" + "═" * 48)
    print(" SUMMARY")
    print("═" * 48)
    successful = sum(1 for r in results if r is not None)
    print(f"  Completed: {successful}/4 runs")
    if successful == 4:
        print("  ✅ All tests passed")
    elif successful > 0:
        print(f"  ⚠️  {4-successful} test(s) failed")
    else:
        print("  ❌ All tests failed")
    
    print("\n" + "═" * 48)
    print(" REFLECTION")
    print("═" * 48)
    print("""
Weakest Stage: STAGE 2 · REASON

Why: The deadline resolution logic ("end of week" → THIS_WEEK) is brittle
without actual calendar context. The model must guess based on patterns but
has no real date reference. This causes inconsistent classifications when the
same phrase appears on different days.

Detection: Run the same transcript on different days of the week and compare
deadline_label assignments. "End of week" on Monday vs Thursday will produce
different interpretations.

Fix: Add a tool/retrieval layer that:
  1. Injects current date + calendar into the prompt
  2. Resolves relative dates to ISO format (e.g., "2026-06-27")
  3. Calculates business days for phrases like "next Thursday"

This moves from heuristic pattern matching to precise date arithmetic.
""")
