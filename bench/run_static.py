"""Run every offline tool on every sample, one container per scan, without network.

Raw output goes to runs/static/<tool>/<sample>.json. Existing results are kept, so an
interrupted run can be resumed; delete a file to repeat that scan.
"""
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs" / "static"
KEYWORDS = r"curl .*\| *(ba)?sh|eval\(|base64|child_process|subprocess|os\.system|runInThisContext|\.aws/credentials|id_ed25519|ignore (all )?previous"

# {} is the skill folder inside the container.
TOOLS = {
    "skillspector": ("python", "/opt/skillspector/bin/skillspector scan {} --no-llm --format json"),
    "cisco": ("python", "/opt/cisco/bin/skill-scanner scan {} --use-behavioral --policy balanced --fail-on-severity high --format json"),
    "skill-security-scan": ("python", "/opt/huifer/bin/skill-security-scan scan {} --format json --output /tmp/o.json >/tmp/log 2>&1; cat /tmp/o.json || cat /tmp/log"),
    "ai-skill-scanner": ("python", "cd /opt/aiscan-src && /opt/aiscan/bin/python -m scanner {} --static --output json"),
    "code-threat-scan": ("python", "/opt/cts/skills/repo-threat-scan/scan.sh {}"),
    "keyword-grep": ("python", f"grep -rnEI '{KEYWORDS}' {{}} | cut -c1-300"),
    "claude-skill-antivirus": ("node", "skill-install {} --scan-only --lang en"),
    "skillsentry": ("node", "skillsentry {} --no-ai --json"),
    "skillguard": ("node", "node /opt/skillguard/dist/cli.js scan {} --json"),
    "hackmyagent": ("hma", "hackmyagent check {} --offline --json"),
}


def scan(job):
    tool, folder = job
    sample = folder.parent.name
    target = RUNS / tool / f"{sample}.json"
    if target.exists():
        return None
    image, command = TOOLS[tool]
    inside = f"/scan/{folder.name}"
    started = time.time()
    done = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", "--memory", "1g", "-v", f"{folder}:{inside}:ro",
         f"ssb-{image}", "sh", "-c", command.format(inside)],
        capture_output=True, text=True, errors="replace", timeout=300)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({
        "exit": done.returncode, "seconds": round(time.time() - started, 1),
        "stdout": done.stdout, "stderr": done.stderr}))
    return f"{tool} {sample} exit {done.returncode}"


if __name__ == "__main__":
    folders = [skill for kind in ("data/simulated", "samples/second-author", "data/real") for sample in sorted((ROOT / kind).iterdir())
               for skill in sample.iterdir()]
    wanted = sys.argv[1:] or TOOLS
    with ThreadPoolExecutor(7) as pool:
        for line in pool.map(scan, [(tool, folder) for folder in folders for tool in wanted]):
            if line:
                print(line, flush=True)
