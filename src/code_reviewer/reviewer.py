import code_reviewer.tools as tools
from anthropic.types import OutputConfigParam, MessageParam
from code_reviewer.review import client, MODEL, rubric, review_response_schema, validate, keep_trustworthy
from code_reviewer.helpers import first_text, ROOT, parse_diff
import json
import sys
from datetime import datetime

MAX_TURNS = 8
FINDINGS_FORMAT: OutputConfigParam = {
  "format": {
    "type": "json_schema",
    "schema": review_response_schema
  }
}

def send_message(messages):
  return client.messages.create(
    model=MODEL,
    max_tokens=4096,
    system=rubric,
    tools=tools.TOOLS,
    messages=messages,
    output_config=FINDINGS_FORMAT
  )

def run_tool(block):
  result = {
    "type": "tool_result",
    "tool_use_id": block.id
  }

  try:
    handler = tools.HANDLERS[block.name]  # Looks up the tool by name
    output = handler(**block.input)       # Runs the tool
    result["content"] = str(output)
  except Exception as error:              # Records any issues to inform the provider's next response
    result["content"] = f"Error: {error}"
    result["is_error"] = True

  return result

def add_turn(messages, model_message, user_message):
  messages.append({"role": "assistant", "content": model_message.content})
  messages.append({"role": "user", "content": user_message})
  return messages

def review_with_tools(diff_text, repo_dir="sample_app"):
  tools.CONTEXT["repo_dir"] = repo_dir
  tools.CONTEXT["diff_text"] = diff_text

  messages: list[MessageParam] = [
    {
      "role": "user",
      "content": "Review this diff:\n\n" + diff_text
    }
  ]

  for turn in range(MAX_TURNS):
    response = send_message(messages)

    if response.stop_reason != "tool_use":  # Model has finished responding
      findings = json.loads(first_text(response))["findings"]
      visible = parse_diff(diff_text)
      for issue in validate(findings, visible):
        print("  dropped:", issue, file=sys.stderr)
      return keep_trustworthy(findings, visible)

    results = []
    for block in response.content:
      if block.type == "tool_use":
        results.append(run_tool(block))

    messages = add_turn(messages, response, results)

  raise RuntimeError(f"No answer after {MAX_TURNS} turns.")

  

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