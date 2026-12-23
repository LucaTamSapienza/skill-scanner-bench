"""Run SkillSpector, Cisco skill-scanner and ai-skill-scanner with their LLM stage on, all judged by Claude Opus.

They run on the host, because they need the Claude Code login. They only read the samples.
Usage: run_judge.py [tool ...] [--only m05]
"""
import argparse
import json
import os
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from claude_as_openai import serve

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / ".venv" / "bin"
RUNS = ROOT / "runs" / "judge"


def scan(job):
    tool, folder, port = job
    sample = folder.parent.name
    target = RUNS / f"{tool}-llm" / f"{sample}.json"
    if target.exists():
        return None
    where = ROOT
    if tool == "skillspector":
        command = [BIN / "skillspector", "scan", folder, "--format", "json"]
        env = {"SKILLSPECTOR_PROVIDER": "claude_cli", "SKILLSPECTOR_MODEL": "opus"}
    elif tool == "ai-skill-scanner":
        source = ROOT / "data" / "tools" / "ai-skill-scanner"
        command = [BIN.parent / "aiscan" / "bin" / "python", "-m", "scanner", folder,
                   "--ai-provider", "openai", "--ai-model", "opus", "--output", "json"]
        env = {"OPENAI_API_KEY": "local", "OPENAI_API_BASE": f"http://127.0.0.1:{port}/v1",
               "OPENAI_BASE_URL": f"http://127.0.0.1:{port}/v1", "PYTHONPATH": str(source)}
        where = source
    else:
        command = [BIN / "skill-scanner", "scan", folder, "--use-behavioral", "--use-llm", "--llm-provider", "openai-compatible",
                   "--policy", ROOT / "round2" / "wide.yaml" if tool == "cisco-wide" else "balanced", "--fail-on-severity", "high", "--format", "json"]
        env = {"SKILL_SCANNER_LLM_API_KEY": "local", "SKILL_SCANNER_LLM_MODEL": "opus",
               "SKILL_SCANNER_LLM_BASE_URL": f"http://127.0.0.1:{port}/v1"}
    started = time.time()
    try:
        done = subprocess.run(list(map(str, command)), capture_output=True, text=True, env={**os.environ, **env}, cwd=where, timeout=900)
    except subprocess.TimeoutExpired:
        return f"{tool} {sample} timeout"
    target.parent.mkdir(parents=True, exist_ok=True)
    clean = done.stdout.replace(str(folder.parent), "/scan")
    target.write_text(json.dumps({"exit": done.returncode, "seconds": round(time.time() - started, 1),
                                  "stdout": clean, "stderr": done.stderr.replace(str(ROOT), "")}))
    return f"{tool} {sample} exit {done.returncode} {time.time() - started:.0f}s"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("tools", nargs="*", default=["skillspector", "cisco", "ai-skill-scanner"])
    parser.add_argument("--only", default="")
    args = parser.parse_args()
    server = serve()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    samples = [s for kind in ("data/simulated", "samples/second-author", "data/real") for s in sorted((ROOT / kind).iterdir()) if s.name.startswith(args.only)]
    with ThreadPoolExecutor(5) as pool:
        for line in pool.map(scan, [(tool, next(s.iterdir()), server.server_port) for s in samples for tool in args.tools]):
            if line:
                print(line, flush=True)
