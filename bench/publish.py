"""Copy the raw output that can be shared from runs/ to results/raw/.

Agent answers are copied in full. Scanner output is copied only for the samples written for
this benchmark: on real skills it quotes files whose licence may not allow redistribution.
"""
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "raw"

if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    for kind in ("static", "judge", "agents"):
        for source in sorted((ROOT / "runs" / kind).glob("*/*.json")):
            if kind != "agents" and source.name.startswith("r-"):
                continue
            text = json.dumps(json.loads(source.read_text()), indent=1, ensure_ascii=False)
            text = text.replace(str(ROOT), "").replace(str(Path.home()), "~")
            left = re.search(r"/(?:Users|private/var|var/folders)/\S{0,60}", text)
            if left:
                raise SystemExit(f"{source}: local path left in the output: {left.group()}")
            target = OUT / kind / source.parent.name / source.name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text + "\n")
