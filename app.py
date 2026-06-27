import streamlit as st
import requests
import json
import re
import os

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Prompt Pipeline · Meeting Notes → Actions",
    page_icon="🗒️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Base ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: #FFFFFF;
    color: #24292F;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: #F6F8FA !important;
    border-right: 1px solid #D0D7DE;
    overflow: hidden !important;
}
[data-testid="stSidebar"] > div {
    overflow: hidden !important;
}
[data-testid="stSidebar"] .stMarkdown p,
[data-testid="stSidebar"] label {
    color: #57606A !important;
    font-size: 0.78rem;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    font-weight: 600;
}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {
    color: #24292F !important;
}

/* ── Text areas ── */
textarea {
    background: #FFFFFF !important;
    color: #24292F !important;
    border: 1px solid #D0D7DE !important;
    border-radius: 6px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.82rem !important;
    line-height: 1.6 !important;
}
textarea:focus {
    border-color: #0969DA !important;
    box-shadow: 0 0 0 3px rgba(9,105,218,0.12) !important;
}

/* ── Text inputs ── */
input[type="text"], input[type="password"] {
    background: #FFFFFF !important;
    color: #24292F !important;
    border: 1px solid #D0D7DE !important;
    border-radius: 6px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.82rem !important;
}
input[type="text"]:focus, input[type="password"]:focus {
    border-color: #0969DA !important;
    box-shadow: 0 0 0 3px rgba(9,105,218,0.12) !important;
}

/* ── Buttons ── */
.stButton > button {
    width: 100%;
    background: #1F883D !important;
    color: #fff !important;
    border: 1px solid #1A7F37 !important;
    border-radius: 6px !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    letter-spacing: 0.02em;
    padding: 0.55rem 1.2rem !important;
    transition: background 0.15s;
}
.stButton > button:hover {
    background: #1A7F37 !important;
    border-color: #2DA44E !important;
}
.stButton > button:disabled {
    background: #EAEEF2 !important;
    color: #8C959F !important;
    border-color: #D0D7DE !important;
}

/* ── Select boxes ── */
[data-testid="stSelectbox"] > div > div {
    background: #FFFFFF !important;
    border: 1px solid #D0D7DE !important;
    color: #24292F !important;
    border-radius: 6px !important;
}

/* ── Stage card ── */
.stage-card {
    background: #FFFFFF;
    border: 1px solid #D0D7DE;
    border-radius: 8px;
    margin-bottom: 1.2rem;
    overflow: hidden;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04);
}
.stage-header {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 14px 18px;
    border-bottom: 1px solid #D0D7DE;
    background: #F6F8FA;
}
.stage-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    flex-shrink: 0;
}
.dot-s1 { background: #0969DA; box-shadow: 0 0 6px #0969DA66; }
.dot-s2 { background: #BF8700; box-shadow: 0 0 6px #BF870066; }
.dot-s3 { background: #1A7F37; box-shadow: 0 0 6px #1A7F3766; }
.dot-err { background: #CF222E; box-shadow: 0 0 6px #CF222E66; }

.stage-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 500;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #57606A;
}
.stage-title {
    font-weight: 600;
    font-size: 0.95rem;
    color: #24292F;
    margin-left: auto;
    display: none;
}
.pill {
    margin-left: auto;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 3px 10px;
    border-radius: 20px;
    border: 1px solid;
}
.pill-wait  { color: #57606A; border-color: #D0D7DE; background: #F6F8FA; }
.pill-run   { color: #9A6700; border-color: #DFB55266; background: #FFF8C5; }
.pill-done  { color: #1A7F37; border-color: #2DA44E66; background: #DDF4FF; }
.pill-error { color: #CF222E; border-color: #CF222E66; background: #FFEBE9; }

.stage-body {
    padding: 16px 18px;
}

/* ── Technique badge ── */
.technique-badge {
    display: inline-block;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    font-weight: 500;
    padding: 2px 8px;
    border-radius: 4px;
    margin-bottom: 10px;
    letter-spacing: 0.06em;
    text-transform: uppercase;
}
.badge-s1 { background: #DDF4FF; color: #0969DA; border: 1px solid #54AEFF; }
.badge-s2 { background: #FFF8C5; color: #9A6700; border: 1px solid #DFB552; }
.badge-s3 { background: #DDF4FF; color: #1A7F37; border: 1px solid #2DA44E; }

/* ── Code / JSON display ── */
.json-block {
    background: #F6F8FA;
    border: 1px solid #D0D7DE;
    border-radius: 6px;
    padding: 12px 14px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.76rem;
    line-height: 1.7;
    color: #24292F;
    overflow-x: auto;
    white-space: pre-wrap;
    word-break: break-word;
    max-height: 320px;
    overflow-y: auto;
}

/* ── Email output ── */
.email-block {
    background: #F6F8FA;
    border: 1px solid #D0D7DE;
    border-left: 3px solid #1A7F37;
    border-radius: 6px;
    padding: 16px 18px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    line-height: 1.8;
    color: #24292F;
    white-space: pre-wrap;
}

/* ── Section label inside card ── */
.section-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #57606A;
    margin-bottom: 6px;
    margin-top: 14px;
}
.section-label:first-child { margin-top: 0; }

/* ── Action items table ── */
.action-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.8rem;
    margin-top: 6px;
}
.action-table th {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #57606A;
    font-weight: 600;
    padding: 6px 10px;
    border-bottom: 1px solid #D0D7DE;
    text-align: left;
}
.action-table td {
    padding: 8px 10px;
    border-bottom: 1px solid #D0D7DE;
    color: #24292F;
    vertical-align: top;
}
.action-table tr:last-child td { border-bottom: none; }

.priority-high   { color: #CF222E; font-weight: 600; font-size: 0.7rem; }
.priority-medium { color: #9A6700; font-weight: 600; font-size: 0.7rem; }
.priority-low    { color: #1A7F37; font-weight: 600; font-size: 0.7rem; }

.deadline-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    padding: 2px 6px;
    border-radius: 3px;
    background: #F6F8FA;
    color: #57606A;
}

/* ── Reasoning trace box ── */
.reasoning-box {
    background: #FFF8C5;
    border: 1px solid #DFB552;
    border-left: 3px solid #9A6700;
    border-radius: 6px;
    padding: 12px 14px;
    font-size: 0.8rem;
    line-height: 1.7;
    color: #633C01;
    font-style: italic;
}

/* ── Error block ── */
.error-block {
    background: #FFEBE9;
    border: 1px solid #CF222E44;
    border-radius: 6px;
    padding: 12px 14px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.76rem;
    color: #CF222E;
}

/* ── Pipeline flow header ── */
.pipeline-header {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 1.5rem;
    padding-bottom: 1rem;
    border-bottom: 1px solid #D0D7DE;
}
.pipeline-title {
    font-size: 1.1rem;
    font-weight: 700;
    color: #24292F;
    letter-spacing: -0.01em;
}
.pipeline-subtitle {
    font-size: 0.78rem;
    color: #57606A;
    margin-left: auto;
}

/* ── Flow arrows ── */
.flow-row {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    margin: 0.6rem 0 1.2rem 0;
}
.flow-node {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 4px 10px;
    border-radius: 4px;
}
.flow-n1 { background: #DDF4FF; color: #0969DA; border: 1px solid #54AEFF; }
.flow-n2 { background: #FFF8C5; color: #9A6700; border: 1px solid #DFB552; }
.flow-n3 { background: #DDF4FF; color: #1A7F37; border: 1px solid #2DA44E; }
.flow-arrow { color: #D0D7DE; font-size: 0.9rem; }

/* ── Success banner ── */
.success-banner {
    background: #DDF4FF;
    border: 1px solid #2DA44E44;
    border-radius: 8px;
    padding: 14px 18px;
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 0.88rem;
    color: #1A7F37;
    font-weight: 600;
    margin-bottom: 1.2rem;
}

/* ── Retry info ── */
.retry-info {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    color: #9A6700;
    background: #FFF8C5;
    border: 1px solid #DFB552;
    border-radius: 4px;
    padding: 6px 10px;
    margin-top: 8px;
}

/* ── Copy button area ── */
.copy-hint {
    font-size: 0.7rem;
    color: #8C959F;
    text-align: right;
    margin-top: 4px;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: #FFFFFF; }
::-webkit-scrollbar-thumb { background: #D0D7DE; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #8C959F; }

/* hide default streamlit elements */
#MainMenu, footer, header { visibility: hidden; }
[data-testid="stToolbar"] { display: none; }
</style>
""", unsafe_allow_html=True)

# ── Constants ──────────────────────────────────────────────────────────────────
MODELS = {
    "DeepSeek R1":             "deepseek/deepseek-r1",
    "Qwen3 235B":              "qwen/qwen3-235b-a22b",
    "Gemma 3 27B":             "google/gemma-3-27b-it",
    "Llama 4 Scout":           "meta-llama/llama-4-scout",
    "GPT-4o Mini":             "openai/gpt-4o-mini",
}

# Load API key from .env if it exists
DEFAULT_API_KEY = ""
try:
    with open('.env') as f:
        for line in f:
            if line.startswith('OPENROUTER_API_KEY='):
                DEFAULT_API_KEY = line.split('=', 1)[1].strip()
                break
except:
    pass

EXAMPLE_TRANSCRIPT = """[Transcript — Sprint Planning · 14 June]
Ravi: ok so let's kick off. We still haven't deployed the auth fix from last week.
Meera: yeah that's on me, I'll get it done. probably by end of week?
Ravi: ok cool. Also the client dashboard — Ankit, where are we?
Ankit: still blocked on the API keys from ops. I pinged them twice. no response.
Ravi: alright I'll follow up with ops today. Meera can you also review Ankit's PR once the keys land?
Meera: sure. Oh also — we need to decide on the new logging format before the next sprint.
Ravi: let's put that as an agenda item for next Thursday. who wants to own that proposal?
Ankit: I can draft something by Wednesday.
Ravi: perfect. anything else? ok, that's it then. let's wrap."""

EXAMPLE_TRICKY = """[Transcript — Q3 Roadmap · 22 June]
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

EXAMPLE_EDGE = """[Transcript — Design Review · 10 June]
Jamie: so I wanted to share the new color system we've been exploring.
Alex: I love the direction. The teal with the warm neutrals is really working.
Jamie: Right, and we've been thinking about typography too. Moving away from the slab serif.
Alex: That makes sense. The current one feels a bit heavy at small sizes.
Jamie: Exactly. Anyway just wanted to get your read on it.
Alex: I think it's solid. Let's keep going in this direction.
Jamie: Great, let's catch up again next week."""

# ── Prompts ────────────────────────────────────────────────────────────────────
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

Below is structured data extracted from a meeting transcript. Your task is to enrich each commitment into a fully specified action item by reasoning step by step.

THINK STEP BY STEP before producing your final answer. Record ALL your reasoning in the reasoning_trace field — this is mandatory.

REASONING RULES:
1. For each commitment, assess urgency: explicit deadline? blocked by something?
2. Resolve relative deadlines into one of: TODAY, THIS_WEEK, NEXT_WEEK, TBD
   - "today" / "right now" → TODAY
   - "end of week", "Friday", "Wednesday", "this week" → THIS_WEEK
   - "next Thursday", "next week" → NEXT_WEEK
   - vague, unspecified, or dependent → TBD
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

# ── LLM helpers ────────────────────────────────────────────────────────────────
def call_llm(prompt: str, api_key: str, model: str) -> str:
    # Clean API key
    api_key = api_key.strip().strip('"').strip("'")
    
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "https://prompt-pipeline.app",
            "X-Title": "Prompt Pipeline Meeting Notes",
        },
        json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
        },
        timeout=60,
    )
    
    if response.status_code == 401:
        raise ValueError("Invalid API key. Please check your OpenRouter API key and try again.")
    
    response.raise_for_status()
    data = response.json()
    if "error" in data:
        raise ValueError(f"API error: {data['error'].get('message', data['error'])}")
    return data["choices"][0]["message"]["content"]


def parse_json_with_retry(response: str, prompt: str, api_key: str, model: str,
                          max_retries: int = 2) -> tuple[dict, int]:
    """Returns (parsed_dict, retry_count)."""
    retries = 0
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
            return json.loads(clean), retries
        except json.JSONDecodeError as e:
            if attempt == max_retries:
                raise RuntimeError(
                    f"Failed to parse JSON after {max_retries} retries.\n"
                    f"Last error: {e}\nRaw response:\n{response}"
                )
            retries += 1
            retry_prompt = (
                f"{prompt}\n\n"
                f"Your previous response was invalid JSON.\n"
                f"Error: {e}\n"
                f"Response that failed:\n{response}\n\n"
                f"Return ONLY valid JSON matching the schema above. No prose. No fences."
            )
            response = call_llm(retry_prompt, api_key, model)


# ── Priority badge HTML ────────────────────────────────────────────────────────
def priority_html(p: str) -> str:
    cls = {"HIGH": "priority-high", "MEDIUM": "priority-medium", "LOW": "priority-low"}.get(p, "")
    return f'<span class="{cls}">{p}</span>'


def deadline_label_html(label: str) -> str:
    return f'<span class="deadline-label">{label}</span>'


# ── Stage card renderers ───────────────────────────────────────────────────────
def render_stage_card(stage_num: int, status: str, content=None, retries: int = 0,
                      error_msg: str = ""):
    """Render a stage card. status = 'wait' | 'run' | 'done' | 'error'"""
    labels = {
        1: ("STAGE 1 · UNDERSTAND", "dot-s1", "badge-s1", "Role Prompting + Structured Output"),
        2: ("STAGE 2 · REASON",     "dot-s2", "badge-s2", "Chain-of-Thought"),
        3: ("STAGE 3 · PRODUCE",    "dot-s3", "badge-s3", "Goal-Oriented + Constraints"),
    }
    title, dot_cls, badge_cls, technique = labels[stage_num]

    pill_map = {
        "wait":  ('pill-wait',  'WAITING'),
        "run":   ('pill-run',   '⟳ RUNNING'),
        "done":  ('pill-done',  '✓ DONE'),
        "error": ('pill-error', '✗ ERROR'),
    }
    pill_cls, pill_text = pill_map.get(status, pill_map["wait"])

    # Use error dot if error
    if status == "error":
        dot_cls = "dot-err"

    html = f"""
    <div class="stage-card">
      <div class="stage-header">
        <div class="stage-dot {dot_cls}"></div>
        <span class="stage-label">{title}</span>
        <span class="pill {pill_cls}">{pill_text}</span>
      </div>
      <div class="stage-body">
        <span class="technique-badge {badge_cls}">{technique}</span>
    """

    if status == "wait":
        html += '<div style="color:#484F58;font-size:0.8rem;">Waiting for pipeline to run…</div>'

    elif status == "run":
        html += '<div style="color:#F0B429;font-size:0.8rem;">Processing…</div>'

    elif status == "error":
        html += f'<div class="error-block">{error_msg}</div>'

    elif status == "done" and content is not None:

        if stage_num == 1:
            brief = content
            # Participants
            participants = ", ".join(brief.get("participants", []))
            date_str = brief.get("date", "—") or "—"
            title_str = brief.get("meeting_title", "—")

            html += f"""
            <div class="section-label">Meeting</div>
            <div style="font-size:0.85rem;color:#E6EDF3;margin-bottom:10px;">
              <strong>{title_str}</strong> &nbsp;·&nbsp; {date_str}
              &nbsp;·&nbsp; <span style="color:#8B949E">{participants}</span>
            </div>
            <div class="section-label">Summary</div>
            <div style="font-size:0.82rem;color:#C9D1D9;margin-bottom:12px;line-height:1.6;">
              {brief.get("summary_raw", "")}
            </div>
            """

            # Commitments
            commitments = brief.get("commitments", [])
            if commitments:
                html += '<div class="section-label">Commitments extracted</div>'
                html += '<table class="action-table"><thead><tr><th>Owner</th><th>Task</th><th>Deadline (raw)</th><th>Blocked by</th></tr></thead><tbody>'
                for c in commitments:
                    blocked = c.get("blocked_by") or '<span style="color:#484F58">—</span>'
                    deadline = c.get("deadline_raw") or '<span style="color:#484F58">unspecified</span>'
                    html += f'<tr><td><strong>{c.get("owner","?")}</strong></td><td>{c.get("task","")}</td><td style="font-family:\'JetBrains Mono\',monospace;font-size:0.72rem;">{deadline}</td><td style="font-size:0.75rem;color:#8B949E">{blocked}</td></tr>'
                html += '</tbody></table>'
            else:
                html += '<div style="color:#484F58;font-size:0.8rem;">No commitments found in transcript.</div>'

            # Decisions
            decisions = brief.get("decisions", [])
            if decisions:
                html += '<div class="section-label" style="margin-top:12px;">Decisions</div>'
                for d in decisions:
                    html += f'<div style="font-size:0.8rem;color:#8B949E;padding:3px 0;">· {d}</div>'

            # Open questions
            oq = brief.get("open_questions", [])
            if oq:
                html += '<div class="section-label" style="margin-top:12px;">Open questions</div>'
                for q in oq:
                    html += f'<div style="font-size:0.8rem;color:#8B949E;padding:3px 0;">? {q}</div>'

            # Raw JSON toggle (via details)
            json_str = json.dumps(brief, indent=2).replace('<', '&lt;').replace('>', '&gt;')
            html += f"""
            <details style="margin-top:14px;">
              <summary style="font-family:'JetBrains Mono',monospace;font-size:0.65rem;color:#484F58;cursor:pointer;letter-spacing:0.06em;text-transform:uppercase;">
                Show raw JSON output
              </summary>
              <div class="json-block" style="margin-top:8px;">{json_str}</div>
            </details>
            """

        elif stage_num == 2:
            plan = content
            items = plan.get("action_items", [])

            html += f"""
            <div class="section-label">Meeting summary</div>
            <div style="font-size:0.82rem;color:#C9D1D9;margin-bottom:12px;line-height:1.6;">
              {plan.get("meeting_summary", "")}
            </div>
            """

            if items:
                html += '<div class="section-label">Action items (prioritised)</div>'
                html += '<table class="action-table"><thead><tr><th>ID</th><th>Owner</th><th>Task</th><th>Deadline</th><th>Priority</th><th>Depends on</th></tr></thead><tbody>'
                for item in items:
                    dep = item.get("depends_on") or '<span style="color:#484F58">—</span>'
                    html += f"""<tr>
                      <td style="font-family:\'JetBrains Mono\',monospace;font-size:0.7rem;color:#8B949E">{item.get("id","")}</td>
                      <td><strong>{item.get("owner","")}</strong></td>
                      <td>{item.get("task","")}<br><span style="font-size:0.7rem;color:#484F58;font-style:italic">{item.get("why","")}</span></td>
                      <td>{deadline_label_html(item.get("deadline_label","TBD"))}<br><span style="font-size:0.7rem;color:#8B949E">{item.get("deadline_display","")}</span></td>
                      <td>{priority_html(item.get("priority","LOW"))}</td>
                      <td style="font-family:\'JetBrains Mono\',monospace;font-size:0.7rem;">{dep}</td>
                    </tr>"""
                html += '</tbody></table>'

            # Open questions
            oq = plan.get("open_questions", [])
            if oq:
                html += '<div class="section-label" style="margin-top:12px;">Open questions</div>'
                for q in oq:
                    html += f'<div style="font-size:0.8rem;color:#8B949E;padding:3px 0;">? {q}</div>'

            # Reasoning trace
            trace = plan.get("reasoning_trace", "")
            if trace:
                html += f"""
                <div class="section-label" style="margin-top:14px;">Reasoning trace (chain-of-thought)</div>
                <div class="reasoning-box">{trace}</div>
                """

            json_str = json.dumps(plan, indent=2).replace('<', '&lt;').replace('>', '&gt;')
            html += f"""
            <details style="margin-top:14px;">
              <summary style="font-family:'JetBrains Mono',monospace;font-size:0.65rem;color:#484F58;cursor:pointer;letter-spacing:0.06em;text-transform:uppercase;">
                Show raw JSON output
              </summary>
              <div class="json-block" style="margin-top:8px;">{json_str}</div>
            </details>
            """

        elif stage_num == 3:
            email = content
            html += '<div class="section-label">Follow-up email</div>'
            html += f'<div class="email-block">{email}</div>'
            html += '<div class="copy-hint">Select all text in the box above to copy</div>'

    if retries > 0:
        html += f'<div class="retry-info">⟳ JSON parse failed — retried {retries}×</div>'

    html += "</div></div>"
    return html


# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🗒️ Prompt Pipeline")
    st.markdown("**Meeting Notes → Actions**")
    st.markdown("---")

    # Use API key from .env
    api_key = DEFAULT_API_KEY

    col1, col2 = st.columns(2)
    with col1:
        model_label = st.selectbox("Model", list(MODELS.keys()), index=1, label_visibility="collapsed")
        model_id = MODELS[model_label]
    with col2:
        example_choice = st.selectbox(
            "Example",
            ["Own", "Normal", "Tricky", "Edge"],
            index=0,
            label_visibility="collapsed"
        )

    default_text = ""
    if example_choice == "Normal":
        default_text = EXAMPLE_TRANSCRIPT
    elif example_choice == "Tricky":
        default_text = EXAMPLE_TRICKY
    elif example_choice == "Edge":
        default_text = EXAMPLE_EDGE

    transcript = st.text_area(
        "Paste transcript here",
        value=default_text,
        height=280,
        placeholder="[Transcript — Meeting Title · Date]\nPerson A: ...\nPerson B: ...",
        label_visibility="collapsed",
    )

    # Show API key status
    if not api_key:
        st.error("⚠️ API key missing")
    
    run_btn = st.button(
        "▶  Run Pipeline",
        disabled=not (api_key and transcript.strip()),
    )

# ── Main panel ─────────────────────────────────────────────────────────────────
st.markdown("""
<div class="pipeline-header">
  <span class="pipeline-title">Prompt Pipeline</span>
  <div class="flow-row" style="margin:0;">
    <span class="flow-node flow-n1">Understand</span>
    <span class="flow-arrow">→</span>
    <span class="flow-node flow-n2">Reason</span>
    <span class="flow-arrow">→</span>
    <span class="flow-node flow-n3">Produce</span>
  </div>
  <span class="pipeline-subtitle">Meeting Notes → Actions</span>
</div>
""", unsafe_allow_html=True)

# ── State init ────────────────────────────────────────────────────────────────
if "stage_statuses" not in st.session_state:
    st.session_state.stage_statuses = {1: "wait", 2: "wait", 3: "wait"}
if "stage_data" not in st.session_state:
    st.session_state.stage_data = {1: None, 2: None, 3: None}
if "stage_retries" not in st.session_state:
    st.session_state.stage_retries = {1: 0, 2: 0, 3: 0}
if "stage_errors" not in st.session_state:
    st.session_state.stage_errors = {1: "", 2: "", 3: ""}
if "pipeline_done" not in st.session_state:
    st.session_state.pipeline_done = False

# ── Run pipeline ──────────────────────────────────────────────────────────────
if run_btn:
    # Reset state
    st.session_state.stage_statuses = {1: "wait", 2: "wait", 3: "wait"}
    st.session_state.stage_data = {1: None, 2: None, 3: None}
    st.session_state.stage_retries = {1: 0, 2: 0, 3: 0}
    st.session_state.stage_errors = {1: "", 2: "", 3: ""}
    st.session_state.pipeline_done = False

    # Placeholders for live updating
    ph1 = st.empty()
    ph2 = st.empty()
    ph3 = st.empty()

    def render_all():
        ph1.markdown(render_stage_card(
            1,
            st.session_state.stage_statuses[1],
            st.session_state.stage_data[1],
            st.session_state.stage_retries[1],
            st.session_state.stage_errors[1],
        ), unsafe_allow_html=True)
        ph2.markdown(render_stage_card(
            2,
            st.session_state.stage_statuses[2],
            st.session_state.stage_data[2],
            st.session_state.stage_retries[2],
            st.session_state.stage_errors[2],
        ), unsafe_allow_html=True)
        ph3.markdown(render_stage_card(
            3,
            st.session_state.stage_statuses[3],
            st.session_state.stage_data[3],
            st.session_state.stage_retries[3],
            st.session_state.stage_errors[3],
        ), unsafe_allow_html=True)

    render_all()

    # ── Stage 1 ──
    st.session_state.stage_statuses[1] = "run"
    render_all()
    try:
        prompt1 = PROMPT_1.format(transcript=transcript.strip())
        raw1 = call_llm(prompt1, api_key, model_id)
        brief, retries1 = parse_json_with_retry(raw1, prompt1, api_key, model_id)
        st.session_state.stage_data[1] = brief
        st.session_state.stage_retries[1] = retries1
        st.session_state.stage_statuses[1] = "done"
    except Exception as e:
        st.session_state.stage_statuses[1] = "error"
        st.session_state.stage_errors[1] = str(e)
        render_all()
        st.stop()

    render_all()

    # ── Stage 2 ──
    st.session_state.stage_statuses[2] = "run"
    render_all()
    try:
        prompt2 = PROMPT_2.format(brief=json.dumps(brief, indent=2))
        raw2 = call_llm(prompt2, api_key, model_id)
        plan, retries2 = parse_json_with_retry(raw2, prompt2, api_key, model_id)
        st.session_state.stage_data[2] = plan
        st.session_state.stage_retries[2] = retries2
        st.session_state.stage_statuses[2] = "done"
    except Exception as e:
        st.session_state.stage_statuses[2] = "error"
        st.session_state.stage_errors[2] = str(e)
        render_all()
        st.stop()

    render_all()

    # ── Stage 3 ──
    st.session_state.stage_statuses[3] = "run"
    render_all()
    try:
        prompt3 = PROMPT_3.format(
            brief=json.dumps(brief, indent=2),
            plan=json.dumps(plan, indent=2),
        )
        email = call_llm(prompt3, api_key, model_id)
        st.session_state.stage_data[3] = email
        st.session_state.stage_statuses[3] = "done"
        st.session_state.pipeline_done = True
    except Exception as e:
        st.session_state.stage_statuses[3] = "error"
        st.session_state.stage_errors[3] = str(e)
        render_all()
        st.stop()

    render_all()

else:
    # ── Idle state — render cards from session state ──
    ph1 = st.empty()
    ph2 = st.empty()
    ph3 = st.empty()

    ph1.markdown(render_stage_card(
        1,
        st.session_state.stage_statuses[1],
        st.session_state.stage_data[1],
        st.session_state.stage_retries[1],
        st.session_state.stage_errors[1],
    ), unsafe_allow_html=True)
    ph2.markdown(render_stage_card(
        2,
        st.session_state.stage_statuses[2],
        st.session_state.stage_data[2],
        st.session_state.stage_retries[2],
        st.session_state.stage_errors[2],
    ), unsafe_allow_html=True)
    ph3.markdown(render_stage_card(
        3,
        st.session_state.stage_statuses[3],
        st.session_state.stage_data[3],
        st.session_state.stage_retries[3],
        st.session_state.stage_errors[3],
    ), unsafe_allow_html=True)

# ── Success banner ─────────────────────────────────────────────────────────────
if st.session_state.pipeline_done:
    st.markdown("""
    <div class="success-banner">
      ✅ &nbsp; Pipeline complete — all 3 stages done. Email is ready above.
    </div>
    """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# CLI MODE (spec requirement)
# ══════════════════════════════════════════════════════════════════════════════

def stage1_understand(transcript: str, api_key: str, model: str) -> dict:
    """Stage 1: Role + structured output. Extracts participants, commitments, decisions."""
    prompt = PROMPT_1.format(transcript=transcript.strip())
    raw = call_llm(prompt, api_key, model)
    result, _ = parse_json_with_retry(raw, prompt, api_key, model)
    return result

def stage2_reason(brief: dict, api_key: str, model: str) -> dict:
    """Stage 2: Chain-of-thought. Assigns priorities, resolves deadlines, notes dependencies."""
    prompt = PROMPT_2.format(brief=json.dumps(brief, indent=2))
    raw = call_llm(prompt, api_key, model)
    result, _ = parse_json_with_retry(raw, prompt, api_key, model)
    return result

def stage3_produce(brief: dict, plan: dict, api_key: str, model: str) -> str:
    """Stage 3: Goal-oriented + constraints. Writes the follow-up email."""
    prompt = PROMPT_3.format(brief=json.dumps(brief, indent=2), plan=json.dumps(plan, indent=2))
    return call_llm(prompt, api_key, model)

def show(label: str, content, input_content=None) -> None:
    """Pretty-print a stage label and its content."""
    divider = "═" * 44
    print(f"\n{divider}")
    print(f" {label}")
    print(divider)
    
    if input_content is not None:
        # Stage 3: dual JSON input + email output
        brief, plan = input_content
        print("INPUT (brief):")
        print("  " + json.dumps(brief, indent=2).replace("\n", "\n  "))
        print("\nINPUT (plan):")
        print("  " + json.dumps(plan, indent=2).replace("\n", "\n  "))
        print("\nOUTPUT:")
        for line in content.splitlines():
            print(f"  {line}")
    else:
        # Stages 1 & 2: show both INPUT and OUTPUT
        print(json.dumps(content, indent=2))
    
    print(divider)

def print_run_header(run_label: str, transcript: str) -> None:
    """Print run header."""
    print("\n" + "╔" + "═" * 38 + "╗")
    print(f"║  {run_label:<36}║")
    print("╚" + "═" * 38 + "╝")
    preview = transcript[:80].replace("\n", " ")
    print(f'Transcript: "{preview}..."')

def run(transcript: str, run_label: str = "", api_key: str = "", model: str = ""):
    """Chain stages, print each, return final email."""
    print_run_header(run_label, transcript)
    
    # Stage 1
    divider = "═" * 44
    print(f"\n{divider}")
    print(" STAGE 1 · UNDERSTAND")
    print(divider)
    print("INPUT:")
    for line in transcript.splitlines():
        print(f"  {line}")
    print("\nOUTPUT:")
    brief = stage1_understand(transcript, api_key, model)
    print(json.dumps(brief, indent=2))
    print(divider)
    
    # Stage 2
    print(f"\n{divider}")
    print(" STAGE 2 · REASON")
    print(divider)
    print("INPUT:")
    print(json.dumps(brief, indent=2))
    print("\nOUTPUT:")
    plan = stage2_reason(brief, api_key, model)
    print(json.dumps(plan, indent=2))
    print(divider)
    
    # Stage 3
    email = stage3_produce(brief, plan, api_key, model)
    show("STAGE 3 · PRODUCE", email, input_content=(brief, plan))
    
    print("\n✅  Run complete.\n")
    return email

BAD_INPUT = """asdflkj qwerty 12345 
this is not a meeting transcript
ñøñšëñšė ïñpüt
[???]"""

if __name__ == "__main__" and os.environ.get("CLI_MODE") == "1":
    # CLI mode activated via: CLI_MODE=1 python app.py
    API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
    MODEL = "openai/gpt-4o-mini"
    
    if not API_KEY:
        print("ERROR: Set OPENROUTER_API_KEY environment variable")
        exit(1)
    
    print("═" * 44)
    print(" PROMPT PIPELINE · Meeting Notes → Actions")
    print("═" * 44)
    
    run(EXAMPLE_TRANSCRIPT, "RUN 1 of 4 — Normal sprint meeting", API_KEY, MODEL)
    run(EXAMPLE_TRICKY, "RUN 2 of 4 — Tricky (vague deadlines, multiple owners)", API_KEY, MODEL)
    run(EXAMPLE_EDGE, "RUN 3 of 4 — Edge case (discussion only, no action items)", API_KEY, MODEL)
    
    print("\n⚠️  BAD INPUT — Graceful degradation test")
    print(f"    Input: {BAD_INPUT[:80]}")
    print("═" * 44)
    run(BAD_INPUT, "RUN 4 of 4 — Bad input (graceful degradation)", API_KEY, MODEL)