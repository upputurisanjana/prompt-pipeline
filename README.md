# Prompt Pipeline — Meeting Notes → Actions

**GenAI & Agentic AI Engineering · Day 2 Homework**

A 3-stage LLM pipeline that transforms messy meeting transcripts into structured summaries, prioritized action items, and polished follow-up emails.

## Architecture

```
STAGE 1 · UNDERSTAND   →   STAGE 2 · REASON   →   STAGE 3 · PRODUCE
(role + structured)        (chain-of-thought)     (goal + constraints)
```

## Files

- **`pipeline_cli.py`** - Spec-compliant CLI version (single file, runs 4 test cases)
- **`app.py`** - Streamlit web UI version with live stage visualization

## Quick Start

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Set API key
export OPENROUTER_API_KEY="sk-or-v1-..."
```

### Run Web UI

```bash
streamlit run app.py
```

Opens interactive web interface at `http://localhost:8501` with:
- Live pipeline visualization
- Example transcript loading
- Model selection (free & paid options)
- Stage-by-stage results display

### Run CLI Mode

```bash
# Run all 4 test cases
export CLI_MODE=1
python app.py > output.txt

# Or use standalone CLI
python pipeline_cli.py > output.txt
```

Output includes:
- 3 normal test runs (normal, tricky, edge case)
- 1 bad input test (graceful degradation)
- Complete INPUT/OUTPUT for all stages

📖 **See [USAGE.md](USAGE.md) for detailed instructions**

## Test Cases

1. **Normal sprint meeting** - Clear action items, explicit deadlines
2. **Tricky** - Vague deadlines ("next Friday I think"), multiple owners
3. **Edge case** - Discussion only, no action items
4. **Bad input** - Gibberish text, graceful degradation

## Techniques Applied

| Stage | Technique | Purpose |
|-------|-----------|---------|
| 1 | Role prompting + structured output | Extract facts into JSON |
| 2 | Chain-of-thought | Reason about priorities/dependencies |
| 3 | Goal-oriented + constraints | Synthesize professional email |

## Requirements Met

- ✅ Three stages with distinct techniques
- ✅ JSON handoff between stages
- ✅ Chain-of-thought reasoning (Stage 2)
- ✅ Parse-and-retry for malformed JSON
- ✅ Four proof runs (3 normal + 1 bad input)
- ✅ Glass pipeline (all I/O printed)
- ✅ Graceful degradation on bad input
- ✅ Reflection paragraph included

## Reflection

**Weakest Stage:** Stage 2 (REASON)

**Why:** Deadline resolution is brittle without calendar context. The model guesses "end of week" → THIS_WEEK but has no actual date reference.

**Detection:** Run the same transcript on different weekdays; observe inconsistent `deadline_label` assignments.

**Fix:** Add a tool that injects current date and resolves relative dates to ISO format (e.g., "2026-06-27"), replacing heuristics with precise date arithmetic.
