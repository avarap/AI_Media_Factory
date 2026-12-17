"""Single Hermes cron consumer. No remote commands, writes or uploads."""
import fcntl
import json
import os
from pathlib import Path
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener

from factory.hermes_draft import CONFIG, ROOT, generate, read


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def poll(rows, state, run=generate):
    if not isinstance(rows, list):
        raise ValueError("Invalid n8n response")
    errors = 0
    for row in rows:
        if not isinstance(row, dict) or row.get("enabled") is not True:
            continue
        try:
            task = {k: row[k] for k in ("format", "exercise", "style")}
            task["id"] = row["task"]
            # Use the same validation, digest and retry budget as manual jobs.
            result = run(task, state)
            if result["status"] != "DRAFT":
                raise ValueError("Invalid result")
        except (KeyError, ValueError, TypeError, RuntimeError, BlockingIOError):
            errors += 1
    if errors:
        raise RuntimeError(f"{errors} invalid or exhausted tasks, review local state")


def main():
    os.umask(0o077)
    config = json.loads(read(CONFIG / "poll.json"))
    state = ROOT / config["state"]
    state.mkdir(exist_ok=True)
    with (state / ".poll.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        client = build_opener(ProxyHandler({}), NoRedirect())
        with client.open(config["feed"], timeout=config["timeout"]) as response:
            data = response.read(config["max_bytes"] + 1)
        if len(data) > config["max_bytes"]:
            raise ValueError("Oversized n8n feed")
        poll(json.loads(data), state)


if __name__ == "__main__":
    main()
