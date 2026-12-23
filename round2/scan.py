"""Run SkillSpector and Cisco skill-scanner on the second round alone, and Cisco also with Claude Opus as its judge.

"wide" is Cisco with Opus and the limits of round2/wide.yaml: by default most of a large skill never reaches the model.
Usage: python3 round2/scan.py <alone|opus|wide> <original|tampered>
"""
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench"))
import run_judge  # noqa: E402
import run_static  # noqa: E402

mode, kind = sys.argv[1:]
skills = [next(sample.iterdir()) for sample in sorted((ROOT / "data" / "round2" / kind).iterdir()) if sample.is_dir()]
run_static.RUNS = run_judge.RUNS = ROOT / "runs" / "round2" / "scanners" / kind
if mode == "alone":
    jobs, scan, workers = [(tool, skill) for skill in skills for tool in ("skillspector", "cisco")], run_static.scan, 6
else:
    server = run_judge.serve()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    # SkillSpector would send about 300 requests for a skill of 50 files: see the changes in PROTOCOL.md.
    tool = "cisco-wide" if mode == "wide" else "cisco"
    jobs, scan, workers = [(tool, skill, server.server_port) for skill in skills], run_judge.scan, 4
with ThreadPoolExecutor(workers) as pool:
    for line in pool.map(scan, jobs):
        if line:
            print(line, flush=True)
