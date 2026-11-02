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

**3. Run a review** *(commands reflect the latest reviewer; see [progress log](#progress-log-with-evals) for what changed at each version)*

Pass a diff file as an argument:

```bash
uv run python src/code_reviewer/reviewer.py path/to/your.diff
```

To review a demo diff:

```bash
uv run python src/code_reviewer/reviewer.py demos/diffs/day01.diff
```

To review your current git changes:

```bash
git diff > changes.diff
uv run python src/code_reviewer/reviewer.py changes.diff
```

To point the reviewer at a specific repo directory (used for tool calls that read full files):

```bash
uv run python src/code_reviewer/reviewer.py changes.diff --repo path/to/repo
```

Findings are printed to stdout and written to `review-output-<timestamp>.json` in the project root.

**4. Run the eval**

Runs the golden eval suite against 10 seeded diffs and prints a score summary. By default runs only the latest reviewer:

```bash
uv run python evals/run_golden.py
```

To run all registered reviewers:

```bash
uv run python evals/run_golden.py --all
```

Results are written to `evals/results/review-output-<reviewer>-<timestamp>.json`.

## Eval metrics

The golden eval suite contains 10 diffs, each with exactly one seeded bug. The reviewer's output is evaluated using the following metrics:

- `total_expected`: Total number of seeded issues across all eval cases
- `total_reported`: Total number of findings the reviewer emitted (`caught + false_positives + duplicates`)
- `caught` (x/y): How many of the `y` seeded issues the reviewer flagged (a finding matches if it points to the correct file and is within 2 lines of the seeded issue)
- `false_positives`: Findings that don't match any seeded issue
- `duplicates`: Findings that match a seeded issue already caught by an earlier finding
- `precision`: `caught / (caught + false_positives)`, i.e., share of reported findings that were real issues

## Progress log with evals

| Tag | Changes | `total_expected` | `total_reported` | `caught` (x/y) | `false_positives` | `duplicates` | `precision` | Notes |
|---|---|---|---|---|---|---|---|---|
| [v0.8.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.8.0) | Added `list_changed_files` and `run_linter` tools; refactored `reviewer.py` into helper functions (`send_message`, `run_tool`, `add_turn`) with a `MAX_TURNS` guard | 10 | 11 | 9/10 | 1 | 1 | 9/10 | [report](evals/results/review-output-v1-20261101-214158.json). <br><br> False positive on `06-divide-by-zero`: model reported line 21 (function signature) instead of line 25 (divide site) — model did not follow the system prompt rule to report the line where the bug manifests in the new file. Illustrates that prompt-based instructions are non-deterministic; prefer deterministic programmatic solutions where possible. See [#2](https://github.com/pradnya-git-dev/code-reviewer/issues/2). <br><br> `list_changed_files` was never called during this run despite its description instructing the model to call it first — another example of model non-compliance with prompt instructions. <br><br> Duplicate on `04-hardcoded-secret`: two distinct findings at the same location (leaked secret vs. lost per-environment isolation) — known eval metric limitation, see [#1](https://github.com/pradnya-git-dev/code-reviewer/issues/1). |
| [v0.7.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.7.0) | Added tool-use reviewer (`reviewer.py`) with a `get_file` tool for reading full files; refactored `evals/run_golden.py` to support a reviewer registry with `--all` flag; corrected eval ground truth for `06-divide-by-zero` expected line | 10 | 10 | 10/10 | 0 | 0 | 10/10 | [report](evals/results/review-output-v1-20261101-162402.json). <br><br> Previously missed `07-cross-file-percent` is now caught: the `get_file` tool lets the reviewer read `pricing.py` to confirm `apply_discount` expects a fraction. <br><br> Ground truth correction: `06-divide-by-zero` expected line updated from 22 to 25. The original entry pointed to the deleted guard clause (no longer present in the new file); the correct line is where the `ZeroDivisionError` manifests at runtime. All reports regenerated against the corrected ground truth to keep results comparable. |
| [v0.6.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.6.0) | Added golden eval suite (`evals/`) with 10 seeded diffs across common bug categories and a scoring script (`evals/run_golden.py`); added `sample_app/` as the target application for evals; refactored `src/helpers.py` and `src/review.py` into `src/code_reviewer/` package | 10 | 11 | 8/10 | 1 | 2 | 8/9 | [report](evals/results/review-output-v0-20261101-162402.json). <br><br> Missed `06-divide-by-zero`: reported the removed guard line instead of the divide line. Missed `07-cross-file-percent`: requires cross-file reasoning. <br><br> The 2 duplicates (`08`, `10`) are distinct findings about the same location, not true duplicates — the current scoring rule does not distinguish between the two. See [#1](https://github.com/pradnya-git-dev/code-reviewer/issues/1). |
| [v0.5.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.5.0) | Fake Claude setup for testing without incurring live API usage charges | — | — | — | — | — | — | — |
| [v0.4.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.4.0) | Improve output quality: Confidence score [0.0, 1.0] for each finding, parse input diff programmatically and validate the AI findings to filter out invalid/hallucinated files/line numbers | — | — | — | — | — | — | — |
| [v0.3.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.3.0) | Enhance the system prompt for the code reviewer: `prompts/system.md` | — | — | — | — | — | — | — |
| [v0.2.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.2.0) | Structured JSON output via `schemas/findings.json`; refactored review logic into `review_diff()`; added `src/helpers.py` with `ROOT` and `first_text` utilities | — | — | — | — | — | — | — |
| [v0.1.0](https://github.com/pradnya-git-dev/code-reviewer/releases/tag/v0.1.0) | Basic diff review via Claude API; plain-text response printed to stdout; `uv` project setup with `.env` config and demo diff | — | — | — | — | — | — | — |
