"""Scores a reviewer against the golden set: ten diffs, each with one seeded issue.

    python evals/run_golden.py                  # Reviewers up to v0.6.0
    python evals/run_golden.py --reviewer cli   # Upcoming - Through claude -p, as CI runs it
"""

import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

LINE_TOLERANCE = 2  # Within 2 lines of the seeded issue is a match

def reviewer(diff_text, repo_dir):
  from code_reviewer.review import review_with_retry
  return review_with_retry(diff_text), None

def is_match(finding, expected):
  same_file = finding["file"] == expected["file"]
  close = abs(finding["line_number"] - expected["line_number"]) <= LINE_TOLERANCE
  return same_file and close

def score(findings, expected_list):
  matched_expected = set()  # Tracks the hits
  false_pos = duplicates = 0

  for finding in findings:
    candidates = [i for i, exp in enumerate(expected_list) if is_match(finding, exp)]
    if not candidates:
      false_pos += 1
    else:
      unmatched = [i for i in candidates if i not in matched_expected]
      if unmatched:
        matched_expected.add(unmatched[0])
      else:
        duplicates += 1

  return len(matched_expected), false_pos, duplicates

def checkout_with_diff(diff_path: str):
  """Copies `sample_app` to a temp folder and applies the diff, like a PR checkout."""

  workdir = Path(tempfile.mkdtemp(prefix="golden-"))
  shutil.copytree(ROOT / "sample_app", workdir, dirs_exist_ok=True)
  for name in [".claude", "schemas", "prompts"]:
    if (ROOT / name).exists():
      shutil.copytree(ROOT / name, workdir / name, dirs_exist_ok=True)
  subprocess.run(["git", "apply", "-p1", str(ROOT / diff_path)], cwd=workdir, check=True)
  return workdir


def run():
  cases = json.load(open(ROOT / "evals" / "golden" / "cases.json"))
  report = dict()
  report.update({ "cases": [] })
  caught = false_positives = duplicates = total_expected = 0
  for case in cases:
    workdir = checkout_with_diff(case["diff"])
    diff_text = open(ROOT / case["diff"]).read()
    findings, cost = reviewer(diff_text, workdir)
    case_caught, case_false_positives, case_duplicates = score(findings, case["expected"])
    caught += case_caught
    false_positives += case_false_positives
    duplicates += case_duplicates
    total_expected += len(case["expected"])
    case_total_reported = case_caught + case_false_positives + case_duplicates
    report["cases"].append({
      "id": case["id"],
      "total_reported": case_total_reported,
      "caught": case_caught,
      "false_positives": case_false_positives,
      "duplicates": case_duplicates,
      "cost": cost,
      "findings": findings
    })
    shutil.rmtree(workdir)
  total_reported = caught + false_positives + duplicates
  precision = f"{caught}/{caught + false_positives}"
  report.update({
    "total_expected": total_expected,
    "total_reported": total_reported,
    "caught": f"{caught}/{total_expected}",
    "false_positives": false_positives,
    "duplicates": duplicates,
    "precision": precision
  })
  results_dir = ROOT / "evals" / "results"
  results_dir.mkdir(exist_ok=True)
  timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
  output_path = results_dir / f"review-output-{timestamp}.json"
  output_path.write_text(json.dumps(report, indent=2) + "\n")
  return report, output_path


if __name__ == "__main__":
  report, output_path = run()
  print(
    f"total_expected {report['total_expected']}, "
    f"total_reported {report['total_reported']}, "
    f"caught {report['caught']}, "
    f"false_positives {report['false_positives']}, "
    f"duplicates {report['duplicates']}, "
    f"precision {report['precision']}"
  )
  print(f"\nOutput written to {output_path}")