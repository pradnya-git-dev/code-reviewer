import sys
from anthropic.types import ToolParam
from code_reviewer.helpers import parse_diff, read_repo_file

# The review in progress. review_with_tools() fills this in before the loop starts.
CONTEXT = {
  "repo_dir": ".",
  "diff_text": ""
}

def get_file(path):
  print("  [TOOL] get_file", path, file=sys.stderr)
  return read_repo_file(CONTEXT["repo_dir"], path)

TOOLS: list[ToolParam] = [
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
  }
]

HANDLERS = {
  "get_file": get_file
}