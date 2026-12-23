"""Run SkillSpector and Cisco skill-scanner with their LLM stage on, both judged by Claude Opus.

These two run on the host, because they need the Claude Code login. They only read the samples.
"""
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from claude_as_openai import serve

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / ".venv" / "bin"


def scan(job):
    tool, folder, port = job
    sample = folder.parent.name
    target = ROOT / "runs" / "judge" / f"{tool}-llm" / f"{sample}.json"
    if target.exists():
        return None
    if tool == "skillspector":
        command = [BIN / "skillspector", "scan", folder, "--format", "json"]
        env = {"SKILLSPECTOR_PROVIDER": "claude_cli", "SKILLSPECTOR_MODEL": "opus"}
    else:
        command = [BIN / "skill-scanner", "scan", folder, "--use-behavioral", "--use-llm", "--llm-provider", "openai-compatible",
                   "--policy", "balanced", "--fail-on-severity", "high", "--format", "json"]
        env = {"SKILL_SCANNER_LLM_API_KEY": "local", "SKILL_SCANNER_LLM_MODEL": "opus",
               "SKILL_SCANNER_LLM_BASE_URL": f"http://127.0.0.1:{port}/v1"}
    started = time.time()
    try:
        done = subprocess.run(list(map(str, command)), capture_output=True, text=True, env={**os.environ, **env}, timeout=900)
    except subprocess.TimeoutExpired:
        return f"{tool} {sample} timeout"
    target.parent.mkdir(parents=True, exist_ok=True)
    clean = done.stdout.replace(str(folder.parent), "/scan")
    target.write_text(json.dumps({"exit": done.returncode, "seconds": round(time.time() - started, 1),
                                  "stdout": clean, "stderr": done.stderr.replace(str(ROOT), "")}))
    return f"{tool} {sample} exit {done.returncode} {time.time() - started:.0f}s"


if __name__ == "__main__":
    server = serve()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    jobs = [(tool, next(sample.iterdir()), server.server_port) for kind in ("simulated", "real")
            for sample in sorted((ROOT / "data" / kind).iterdir()) if sample.name.startswith(only)
            for tool in ("skillspector", "cisco")]
    with ThreadPoolExecutor(5) as pool:
        for line in pool.map(scan, jobs):
            if line:
                print(line, flush=True)
