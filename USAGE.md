# Prompt Pipeline — Usage Guide

## Quick Start

### Installation

```bash
# Install dependencies
pip install -r requirements.txt
```

### Set Up API Key

Get your OpenRouter API key from [openrouter.ai](https://openrouter.ai) and set it:

**Linux/Mac:**
```bash
export OPENROUTER_API_KEY="sk-or-v1-..."
```

**Windows PowerShell:**
```powershell
$env:OPENROUTER_API_KEY="sk-or-v1-..."
```

**Windows CMD:**
```cmd
set OPENROUTER_API_KEY=sk-or-v1-...
```

## Usage Modes

### 1. Web UI (Streamlit)

Launch the interactive web interface:

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`

#### Features:
- **Live Pipeline Visualization** - Watch each stage execute in real-time
- **Stage Cards** - See structured output for each stage:
  - **Stage 1 UNDERSTAND**: Extracted meeting facts, commitments, participants
  - **Stage 2 REASON**: Prioritized action items with reasoning trace
  - **Stage 3 PRODUCE**: Ready-to-send follow-up email
- **Example Transcripts** - Load pre-built examples:
  - Sprint Planning (normal case)
  - Q3 Roadmap (tricky - vague deadlines, multiple owners)
  - Design Review (edge case - discussion only, no action items)
- **Model Selection** - Choose from multiple LLM models:
  - DeepSeek R1 (free)
  - Llama 3.3 70B (free)
  - Gemma 3 12B (free)
  - Qwen3 Coder (free)
  - GPT-4o Mini (paid)

#### Using the Web UI:

1. **Enter your OpenRouter API key** in the sidebar
2. **Select a model** (free models available)
3. **Load an example or paste your own transcript**
4. **Click "▶ Run Pipeline"**
5. Watch the pipeline execute stage by stage
6. Copy the generated email from Stage 3

### 2. CLI Mode

Run the complete test suite from command line:

```bash
# Linux/Mac
export CLI_MODE=1
python app.py > output.txt

# Windows PowerShell
$env:CLI_MODE="1"
python app.py > output.txt

# Windows CMD
set CLI_MODE=1
python app.py > output.txt
```

This runs all 4 test cases:
1. Normal sprint meeting
2. Tricky (vague deadlines, multiple owners)
3. Edge case (discussion only, no action items)
4. Bad input (graceful degradation)

Output includes complete INPUT/OUTPUT for all 3 stages of each run.

### 3. Dedicated CLI Script

Use the spec-compliant CLI version:

```bash
python pipeline_cli.py > output.txt
```

This produces the same output as CLI mode but is a standalone implementation.

## Pipeline Stages

### Stage 1: UNDERSTAND (Role + Structured Output)
- **Input**: Raw meeting transcript
- **Technique**: Role prompting + structured JSON output
- **Output**: Extracted facts as JSON:
  - Meeting title, date, participants
  - Raw summary
  - Decisions made
  - Commitments (owner, task, deadline, blockers)
  - Open questions

### Stage 2: REASON (Chain-of-Thought)
- **Input**: Stage 1 JSON
- **Technique**: Chain-of-thought reasoning
- **Output**: Enriched action items with:
  - Priority (HIGH/MEDIUM/LOW)
  - Resolved deadlines (TODAY/THIS_WEEK/NEXT_WEEK/TBD)
  - Dependencies between items
  - Reasoning trace explaining decisions
  - Refined meeting summary

### Stage 3: PRODUCE (Goal-Oriented)
- **Input**: Stage 1 + Stage 2 JSON
- **Technique**: Goal-oriented prompting with constraints
- **Output**: Professional follow-up email:
  - Subject line
  - Meeting summary paragraph
  - Bulleted action items with owners and deadlines
  - Open questions (if any)
  - Sign-off

## Example Workflow

1. **Paste transcript** from your meeting tool (Zoom, Teams, Google Meet)
2. **Run pipeline** - it extracts all commitments automatically
3. **Review action items** - see priorities, deadlines, dependencies
4. **Copy email** - paste into your email client
5. **Send to team** - everyone gets clear next steps

## Transcript Format

The pipeline handles messy, real-world transcripts:

```
[Transcript — Sprint Planning · 14 June]
Ravi: ok so let's kick off. We still haven't deployed the auth fix from last week.
Meera: yeah that's on me, I'll get it done. probably by end of week?
Ravi: ok cool. Also the client dashboard — Ankit, where are we?
Ankit: still blocked on the API keys from ops. I pinged them twice. no response.
```

**Handles:**
- Informal language ("ok cool", "yeah")
- Vague deadlines ("end of week", "next Thursday I think")
- Unnamed speakers → labeled "Unknown"
- Incomplete sentences, tangents, filler words
- Multiple owners per action item
- Dependencies and blockers
- No action items at all (graceful degradation)

## Error Handling

### JSON Parse Failures
- Automatic retry with error feedback (up to 2 retries)
- Strips markdown code fences
- Extracts JSON from prose

### Bad Input
- Gibberish → returns empty commitments with explanation
- Missing fields → uses defaults (null, [], "Unknown")
- Wrong language → still attempts extraction

### API Errors
- Clear error messages in Stage cards
- Shows which stage failed and why

## Tips

### For Best Results:
- Include speaker names in transcript
- Mention explicit deadlines when possible
- Note who is responsible for each action
- Flag blockers and dependencies

### Customization:
- Edit `PROMPT_1`, `PROMPT_2`, `PROMPT_3` in app.py to tune behavior
- Change `temperature` in `call_llm()` for more/less creativity
- Adjust `max_retries` in `parse_json_with_retry()` for reliability

## Troubleshooting

### "ModuleNotFoundError: No module named 'streamlit'"
```bash
pip install -r requirements.txt
```

### "API error: Invalid API key"
- Check your OpenRouter API key is correct
- Verify key is set in environment variable
- Try pasting key directly in the web UI sidebar

### "Failed to parse JSON after 2 retries"
- Try a different model (some are better at JSON)
- Check the raw response in error message
- May need to adjust prompt for that specific model

### Pipeline hangs or times out
- Some models are slower than others
- Free models may have rate limits
- Try a paid model like GPT-4o Mini

## Project Structure

```
prompt-pipeline/
├── app.py                 # Streamlit web UI + CLI mode
├── pipeline_cli.py        # Standalone CLI implementation
├── spec.md               # Complete project specification
├── README.md             # Project overview
├── USAGE.md              # This file
├── requirements.txt      # Python dependencies
└── .env                  # API key (gitignored)
```

## Reflection

**Weakest Stage:** Stage 2 (REASON)

**Why:** Deadline resolution is brittle without calendar context. The model guesses "end of week" → THIS_WEEK but has no actual date reference. Running the same transcript on different weekdays produces inconsistent `deadline_label` assignments.

**Detection:** Run the same transcript on Monday vs Friday - observe different deadline classifications.

**Fix:** Add a date tool that:
- Injects current ISO date (e.g., "2026-06-26")
- Resolves relative dates to absolute dates
- Replaces heuristic deadline labels with actual dates
- Example: "end of week" + today=Monday → "2026-06-27" vs today=Thursday → "2026-06-28"

## License

This is a student project for GenAI & Agentic AI Engineering course.
