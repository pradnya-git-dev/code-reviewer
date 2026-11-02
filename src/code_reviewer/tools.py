import sys
from anthropic.types import ToolParam
from code_reviewer.helpers import parse_diff, read_repo_file
import subprocess

# The review in progress. review_with_tools() fills this in before the loop starts.
CONTEXT = {
  "repo_dir": ".",
  "diff_text": ""
}

def list_changed_files():
  print("  [TOOL] list_changed_files", file=sys.stderr)
  return sorted(parse_diff(CONTEXT["diff_text"]))

def get_file(path):
  print("  [TOOL] get_file", path, file=sys.stderr)
  return read_repo_file(CONTEXT["repo_dir"], path)

def run_linter(path):
  print(" [TOOL] run_linter", path, file=sys.stderr)
  read_repo_file(CONTEXT["repo_dir"], path)

  # Runs ruff check with specific flags for machine-readable or clean output
  # Adding --no-cache prevents Ruff from saving or trying to read global file caches. 
  # This ensures the reviewer always fetches a fresh, isolated state inside the ephemeral worker.
  result = subprocess.run(
    [sys.executable, "-m", "ruff", "check", "--no-cache", path],
    cwd=CONTEXT["repo_dir"],
    capture_output=True,
    text=True
  )

  # If Ruff finds issues, they are printed to stdout. 
  # If there is a critical syntax error (e.g., Python encounters a critical syntax error that 
  # prevents Ruff from parsing the file entirely) or tool panic, it goes to stderr.

  # In the context of Ruff, a tool panic refers to an unrecoverable internal error or crash 
  # within the executable itself.
  # Because Ruff is built with Rust, it uses Rust's panic! macro mechanism when it hits an 
  # impossible state, an assertion failure, or a bug in its own source code 
  # (rather than a regular linting violation in your Python files).
  output = result.stdout.strip() or result.stderr.strip()

  return output or "No lint problems found."
    

TOOLS: list[ToolParam] = [
  {
    "name": "list_changed_files",
    "description": "List every file this diff changes. Call it first to get oriented.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "get_file",
    "description": "Read one full file from the repo. Use it when "
                   "the diff does not show enough to judge a change.",
    "input_schema": {
      "type": "object",
      "required": ["path"],
      "properties": {
        "path": {
          "type": "string"
        }
      }
    }
  },
  {
    "name": "run_linter",
    "description": "Run the linter on one file. Use it before you report "
                   "unused names or undefined variables.",
    "input_schema": {
      "type": "object",
      "required": ["path"],
      "properties": {
        "path": {
          "type": "string"
        }
      }
    }
  }
]

# Dispatch table
HANDLERS = {
  "list_changed_files": list_changed_files,
  "get_file": get_file,
  "run_linter": run_linter
}