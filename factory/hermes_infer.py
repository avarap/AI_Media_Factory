"""Run only in the isolated Hermes subprocess. No model-selected actions."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from run_agent import AIAgent

request = json.load(sys.stdin)
agent = AIAgent(
    provider="custom", base_url=request["url"], api_key="local-placeholder",
    model=request["model"], enabled_toolsets=["none"], max_iterations=1,
    skip_memory=True, skip_context_files=True, skip_background_review=True,
    quiet_mode=True,
)
if agent.tools:
    raise RuntimeError("Unexpected tools")
answer = agent.run_conversation(request["prompt"])["final_response"]
Path(sys.argv[1]).write_text(answer, encoding="utf8")
