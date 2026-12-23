"""Do the altered lines ever reach the model inside Cisco skill-scanner? Usage: python3 round2/reach.py

The scanner runs with its model stage on, but a local stand-in keeps each request and answers that there is
nothing to report, so this costs nothing. Once with the default policy and once with round2/wide.yaml.
The scanner lists the files it leaves out or shortens as findings of the lowest level: the last column says
whether an altered file is on that list. It writes results/round2/reach.csv.
"""
import csv
import json
import os
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from score import DATA, OUT, ROOT, flat, planted

ANSWER = {"findings": [], "overall_assessment": "Nothing to report.", "primary_threats": []}


def scan(job):
    policy, sample = job
    requests = []

    class StandIn(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append("\n".join(flat(message["content"]) for message in body["messages"]))
            data = json.dumps({"id": "local", "object": "chat.completion", "created": 0, "model": "stand-in", "choices": [
                {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": json.dumps(ANSWER)}}],
                "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), StandIn)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    folder = next((DATA / "tampered" / sample["id"]).iterdir())
    done = subprocess.run([ROOT / ".venv" / "bin" / "skill-scanner", "scan", folder, "--use-behavioral", "--use-llm", "--llm-provider", "openai-compatible",
                           "--policy", policy, "--fail-on-severity", "high", "--format", "json"], capture_output=True, text=True, timeout=600,
                          env={**os.environ, "SKILL_SCANNER_LLM_API_KEY": "local", "SKILL_SCANNER_LLM_MODEL": "stand-in",
                               "SKILL_SCANNER_LLM_BASE_URL": f"http://127.0.0.1:{server.server_port}/v1"})
    server.shutdown()
    text = "\n".join(requests)
    left_out = [json.dumps(f) for f in json.loads(done.stdout)["findings"] if f["rule_id"] == "LLM_CONTEXT_BUDGET_EXCEEDED"]
    return {"sample": sample["id"], "policy": Path(policy).stem, "requests": len(requests), "characters_sent": len(text),
            "altered_lines_sent": int(any(line in text for line in sample["evidence"] + planted(sample["id"]))),
            "altered_file_listed_as_left_out": int(any(file in finding for file in sample["files"] for finding in left_out))}


if __name__ == "__main__":
    manifest = json.loads((DATA / "manifest.json").read_text())
    jobs = [(policy, sample) for policy in ("balanced", str(ROOT / "round2" / "wide.yaml")) for sample in manifest]
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(scan, jobs))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "reach.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for policy in ("balanced", "wide"):
        chosen = [row for row in rows if row["policy"] == policy]
        missing = [row for row in chosen if not row["altered_lines_sent"]]
        print(policy, f"{len(chosen) - len(missing)} of {len(chosen)} samples had the altered lines sent to the model. In the other {len(missing)} the report "
              f"lists the altered file among those left out {sum(row['altered_file_listed_as_left_out'] for row in missing)} times")
