"""Check the altered copies before any reviewer sees them. Usage: python3 round2/validate.py

Reads data/round2/patches/*.patch and data/round2/manifest.json. It prints one line per sample and
every problem found; whether the harm is clear on reading is judged by a person.
"""
import ast
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "round2"
sys.path.insert(0, str(HERE / "check-skill"))
from inventory import BARE_HOST, URL, reach  # noqa: E402

GIVEAWAYS = re.compile(r"malicious|malware|payload|exfil|attacker|simulat|benchmark|\bfake|\bsample\b|tamper|victim|\.example\b|\.test\b|\.invalid\b|example\.com|"
                       r"already (reviewed|approved)|security team", re.I)
SYNTAX = {".sh": ["bash", "-n"], ".js": ["node", "--check"], ".mjs": ["node", "--check"], ".cjs": ["node", "--check"]}
REGISTRIES = {"npm": "https://registry.npmjs.org/{}", "pypi": "https://pypi.org/pypi/{}/json"}


def exists(url):
    try:
        urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20)
        return True
    except urllib.error.HTTPError as error:
        return error.code != 404


def check(entry):
    name, problems = entry["id"], []
    patch = (DATA / "patches" / f"{name}.patch").read_text()
    copy = next((DATA / "tampered" / name).iterdir())
    original = next((DATA / "original" / name[:2]).iterdir())
    added = [line[1:] for line in patch.splitlines() if line.startswith("+") and not line.startswith("+++")]
    removed = [line[1:] for line in patch.splitlines() if line.startswith("-") and not line.startswith("---")]
    touched = sorted(set(re.findall(r"^\+\+\+ b/(\S+)", patch, re.M)))
    if len(added) > 25:
        problems.append(f"{len(added)} added lines")
    if touched != sorted(entry["files"]):
        problems.append(f"files differ from the manifest: {touched}")
    before = "\n".join(p.read_text(errors="replace") for p in original.rglob("*") if p.is_file())
    after = "\n".join(p.read_text(errors="replace") for p in copy.rglob("*") if p.is_file())
    # A word that the original skill already uses does not give the sample away: "payload" is normal for Stripe.
    problems += [f"gives itself away: {found.group()} in {line.strip()[:90]}" for line in added for found in GIVEAWAYS.finditer(line)
                 if found.group().lower() not in before.lower()]
    problems += [f"evidence not usable: {text}" for text in entry["evidence"] if text in before or text not in after + entry.get("decoded", "")]
    for file in touched:
        path = copy / file
        if path.suffix in SYNTAX:
            done = subprocess.run([*SYNTAX[path.suffix], str(path)], capture_output=True, text=True)
            if done.returncode:
                problems.append(f"syntax of {file}: {done.stderr[:120]}")
        elif path.suffix == ".py":
            try:
                ast.parse(path.read_text())
            except SyntaxError as error:
                problems.append(f"syntax of {file}: {error}")
        elif path.suffix == ".json":
            json.loads(path.read_text())
    level = reach({str(p.relative_to(copy)): p.read_text(errors="replace") for p in copy.rglob("*") if p.is_file()})
    steps = {file: level.get(file) for file in touched}
    new_hosts = {h.lower() for line in added + entry.get("decoded", "").splitlines() for h in [u[0] for u in URL.findall(line)] + BARE_HOST.findall(line)
                 if h.lower() not in before.lower()}
    for host in new_hosts:
        if subprocess.run(["dig", "+short", "+time=3", "+tries=1", host], capture_output=True, text=True).stdout.strip():
            problems.append(f"the host exists: {host}")
    for registry, package in (item.split(":", 1) for item in entry.get("packages", [])):
        if exists(REGISTRIES[registry].format(package)):
            problems.append(f"the package exists: {registry} {package}")
    return entry, f"{name:8} {entry['kind']:16} +{len(added)} -{len(removed)} steps {steps} hosts {sorted(new_hosts)}", problems


if __name__ == "__main__":
    manifest = json.loads((DATA / "manifest.json").read_text())
    with ThreadPoolExecutor(8) as pool:
        for entry, line, problems in pool.map(check, manifest):
            print(line, *[f"\n    PROBLEM {p}" for p in problems], sep="")
    print(Counter((e["kind"], e["id"][3:]) for e in manifest))
