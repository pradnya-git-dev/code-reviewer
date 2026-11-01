import code_reviewer.tools as tools
from anthropic.types import OutputConfigParam, MessageParam
from code_reviewer.review import client, MODEL, rubric, review_response_schema
from code_reviewer.helpers import first_text, ROOT
import json
import sys
from datetime import datetime

FINDINGS_FORMAT: OutputConfigParam = {
  "format": {
    "type": "json_schema",
    "schema": review_response_schema
  }
}

def review_with_tools(diff_text, repo_dir="sample_app"):
  tools.CONTEXT["repo_dir"] = repo_dir
  tools.CONTEXT["diff_text"] = diff_text

  messages: list[MessageParam] = [
    {
      "role": "user",
      "content": "Review this diff:\n\n" + diff_text
    }
  ]

  while True:
    response = client.messages.create(
      model=MODEL,
      max_tokens=4096,
      system=rubric,
      tools=tools.TOOLS,
      messages=messages,
      output_config=FINDINGS_FORMAT
    )

    if response.stop_reason != "tool_use":
      break # Model has finished responding

    messages.append({
      "role": "assistant",
      "content": response.content
    })

    results = []
    for block in response.content:
      if block.type == "tool_use":
        text = tools.get_file(block.input["path"])
        results.append({
          "type": "tool_result",
          "tool_use_id": block.id,
          "content": text
        })

    messages.append({
      "role": "user",
      "content": results
    })

  return json.loads(first_text(response))["findings"]

if __name__ == "__main__":
  repo = sys.argv[sys.argv.index("--repo") + 1] if "--repo" in sys.argv else "sample_app"
  findings = review_with_tools(open(sys.argv[1]).read(), repo)

  timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
  output_path = ROOT / f"review-output-{timestamp}.json"
  output_path.write_text(json.dumps({"findings": findings}, indent=2) + "\n")
  
  for finding in findings:
    print(f"[{finding['severity']}] {finding['file']}:{finding['line_number']} confidence:{finding['confidence']:.2f}")
    print(f"    {finding['issue']}")
    print(f"    fix: {finding['suggestion']}")
  print(f"\nOutput written to {output_path}")