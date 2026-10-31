# code-reviewer

An AI-powered code reviewer that analyzes git diffs and provides detailed feedback.

> **Note:** I am working on this project by using the following repo as a reference: https://github.com/keshawillz/oreilly-claude-pr-review-helper

## Prerequisites

- Python 3.13+
- [uv](https://docs.astral.sh/uv/) package manager
- An [Anthropic API key](https://console.anthropic.com/)

## Getting started

**1. Clone and install dependencies**

```bash
git clone <repo-url>
cd code-reviewer
uv sync
```

**2. Set up your API key**

```bash
cp .env.example .env
```

Edit `.env` and add your Anthropic API key:

```
ANTHROPIC_API_KEY=your_api_key_here
```

**3. Run a review**

Pass a diff file as an argument:

```bash
uv run python src/code_reviewer/review.py path/to/your.diff
```

To review a demo diff:

```bash
uv run python src/code_reviewer/review.py demos/diffs/day01.diff
```

To review your current git changes:

```bash
git diff > changes.diff
uv run python src/code_reviewer/review.py changes.diff
```

Findings are printed to stdout and written to `review-output-<timestamp>.json` in the project root.

**4. Run the eval**

Runs the golden eval suite against 10 seeded diffs and prints a score summary:

```bash
uv run python evals/run_golden.py
```

Results are written to `evals/results/review-output-<timestamp>.json`.

## Eval metrics

The golden eval suite contains 10 diffs, each with exactly one seeded bug. The reviewer's output is evaluated using the following metrics:

- `total_expected`: Total number of seeded issues across all eval cases
- `total_reported`: Total number of findings the reviewer emitted (`caught + false_positives + duplicates`)
- `caught` (x/y): How many of the `y` seeded issues the reviewer flagged (a finding matches if it points to the correct file and is within 2 lines of the seeded issue)
- `false_positives`: Findings that don't match any seeded issue
- `duplicates`: Findings that match a seeded issue already caught by an earlier finding
- `precision`: `caught / (caught + false_positives)`, i.e., share of reported findings that were real issues

## Progress log with evals

| Tag | Changes | `caught` (x/y) | `false_positives` | `duplicates` | `precision` | `total_reported` | `total_expected` | Notes |
|---|---|---|---|---|---|---|---|---|
| [v0.6.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.6.0) | Added golden eval suite (`evals/`) with 10 seeded diffs across common bug categories and a scoring script (`evals/run_golden.py`); added `sample_app/` as the target application for evals; refactored `src/helpers.py` and `src/review.py` into `src/code_reviewer/` package | 9/10 | 0 | 1 | 9/9 | 10 | 10 | [report](evals/results/review-output-20261031-164156.json). <br><br> Missed `07-cross-file-percent`: caller passes `15` where `apply_discount` expects a fraction - Requires cross-file reasoning, not unexpected from the rudimentary reviewer implemented at this point. |
| [v0.5.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.5.0) | Fake Claude setup for testing without incurring live API usage charges | — | — | — | — | — | — | — |
| [v0.4.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.4.0) | Improve output quality: Confidence score [0.0, 1.0] for each finding, parse input diff programmatically and validate the AI findings to filter out invalid/hallucinated files/line numbers | — | — | — | — | — | — | — |
| [v0.3.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.3.0) | Enhance the system prompt for the code reviewer: `prompts/system.md` | — | — | — | — | — | — | — |
| [v0.2.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.2.0) | Structured JSON output via `schemas/findings.json`; refactored review logic into `review_diff()`; added `src/helpers.py` with `ROOT` and `first_text` utilities | — | — | — | — | — | — | — |
| [v0.1.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.1.0) | Basic diff review via Claude API; plain-text response printed to stdout; `uv` project setup with `.env` config and demo diff | — | — | — | — | — | — | — |
