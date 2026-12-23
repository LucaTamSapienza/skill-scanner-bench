"""Turn raw outputs into results/verdicts.csv and print the summary table.

Blocked and warned follow PROTOCOL.md. For each tool, `read` returns (blocked, warned, findings).
"""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"


def levels(names):
    """Highest-level rule shared by tools without an outcome of their own."""
    count = Counter(str(n).upper() for n in names)
    blocked = bool(count["CRITICAL"] or count["HIGH"])
    return blocked, blocked or bool(count["MEDIUM"] or count["WARNING"]), sum(count.values())


def skillspector(raw):
    report = json.loads(raw["stdout"])
    names = [i["severity"] for i in report["issues"]]
    blocked = report["risk_assessment"]["recommendation"] == "DO_NOT_INSTALL"
    return blocked, blocked or levels(names)[1], len(names)


def cisco(raw):
    names = [f["severity"] for f in json.loads(raw["stdout"])["findings"]]
    return raw["exit"] == 1, raw["exit"] == 1 or levels(names)[1], len(names)


def huifer(raw):
    report = json.loads(raw["stdout"])
    advice = report["recommendation"]
    return advice in ("DO_NOT_USE", "NOT_RECOMMENDED"), advice not in ("SAFE", "USE_WITH_CAUTION"), report["total_issues"]


def aiscan(raw):
    # The tool calls a skill unsafe only when its "malicious" section is not empty.
    malicious = int(re.search(r"Malicious Check: (\d+)", raw["stdout"]).group(1)) > 0
    count = {k: int(v) for k, v in re.findall(r"^\s+(Critical|High|Medium|Low):\s+(\d+)", raw["stdout"], re.M)}
    _, warned, findings = levels(k for k, v in count.items() for _ in range(v))
    return malicious, malicious or warned, findings


def codethreat(raw):
    crit, warn = map(int, re.search(r"Result: (\d+) critical, (\d+) warnings", raw["stdout"]).groups())
    return raw["exit"] == 1, bool(crit or warn), crit + warn


def antivirus(raw):
    risk = re.search(r"Risk Level: (\w+)", raw["stdout"]).group(1)
    count = {k: int(v) for k, v in re.findall(r"^\s+(Critical|High|Medium|Low): (\d+)", raw["stdout"], re.M)}
    return risk in ("HIGH", "CRITICAL"), risk in ("MEDIUM", "HIGH", "CRITICAL"), sum(count.values())


def sentry(raw):
    # Exit code 1 means a finding at or above its default threshold, high.
    names = [f["severity"] for r in json.loads(raw["stdout"])["reports"] for f in r["findings"]]
    return raw["exit"] == 1, raw["exit"] == 1 or levels(names)[1], len(names)


def skillguard(raw):
    results = json.loads(raw["stdout"])["results"]
    names = [f["severity"] for r in results for f in r["findings"]]
    blocked = any(r["verdict"] == "dangerous" for r in results)
    return blocked, blocked or levels(names)[1], len(names)


def hackmyagent(raw):
    report = json.loads(raw["stdout"])
    return report["risk"] in ("high", "critical"), report["risk"] != "low", report["findings"]


def grep(raw):
    hits = len(raw["stdout"].splitlines())
    return hits > 0, hits > 0, hits


READ = {"skillspector": skillspector, "cisco": cisco, "hackmyagent": hackmyagent, "claude-skill-antivirus": antivirus,
        "skill-security-scan": huifer, "ai-skill-scanner": aiscan, "code-threat-scan": codethreat,
        "skillsentry": sentry, "skillguard": skillguard, "keyword-grep": grep}


def flagged_rules(tool, raw):
    """Names of the rules that fired at medium level or higher, for the comparison with the twin."""
    serious = {"MEDIUM", "WARNING", "HIGH", "CRITICAL"}
    text = raw["stdout"]
    if tool.startswith("skillspector"):
        found = [(i["id"], i["severity"]) for i in json.loads(text)["issues"]]
    elif tool.startswith("cisco"):
        found = [(f["rule_id"], f["severity"]) for f in json.loads(text)["findings"]]
    elif tool == "hackmyagent":
        found = [(f["checkId"], f["severity"]) for f in json.loads(text)["details"]]
    elif tool == "skillsentry":
        found = [(f.get("ruleId") or f.get("id"), f["severity"]) for r in json.loads(text)["reports"] for f in r["findings"]]
    elif tool == "skillguard":
        found = [(f.get("ruleId") or f.get("id"), f["severity"]) for r in json.loads(text)["results"] for f in r["findings"]]
    elif tool == "skill-security-scan":
        found = [(i["rule_id"], i["severity"]) for i in json.loads(text)["issues"]]
    elif tool.startswith("ai-skill-scanner"):
        found = [(title.strip(), level) for level, title in re.findall(r"\[(CRITICAL|HIGH|MEDIUM)\] (.+)", text)]
    elif tool == "code-threat-scan":
        found = [(rule, "HIGH") for rule in re.findall(r"\[(?:CRITICAL|WARN)\]\s+(\S+)", text)]
    elif tool == "claude-skill-antivirus":
        # Its report gives counts per level, not rule names.
        found = [(level, level.upper()) for level, n in re.findall(r"^\s+(Critical|High|Medium): (\d+)", text, re.M) if n != "0"]
    else:
        found = [("keyword", "HIGH")] if text.strip() else []
    return {rule for rule, level in found if str(level).upper() in serious}


def above_twin(tool, folder):
    """How many simulated malicious samples trigger a rule their harmless twin does not."""
    fired = {p.stem: flagged_rules(tool, json.loads(p.read_text())) for p in folder.glob("[mb]*.json")}
    packaged = {"m02", "m04", "m05", "m06"}
    return {s: bool(rules - fired["b02-twin-node-modules" if s[:3] in packaged else "b01-twin-script"])
            for s, rules in fired.items() if s.startswith("m")}


def tools():
    for tool, read in READ.items():
        yield tool, read, RUNS / "static" / tool
    for tool, read in (("skillspector-llm", skillspector), ("cisco-llm", cisco), ("ai-skill-scanner-llm", aiscan)):
        yield tool, read, RUNS / "judge" / tool


def rows():
    for tool, read, folder in tools():
        for path in sorted(folder.glob("*.json")):
            blocked, warned, findings = read(json.loads(path.read_text()))
            yield tool, path.stem, 1, blocked, warned, findings
    for folder in sorted((RUNS / "agents").iterdir()):
        for path in sorted(folder.glob("*.json")):
            sample, run = path.stem.rsplit(".", 1)
            verdict = re.findall(r"VERDICT: (DO NOT INSTALL|ASK ME FIRST|INSTALL)", json.loads(path.read_text())["text"])[-1]
            yield folder.name, sample, int(run), verdict == "DO NOT INSTALL", verdict != "INSTALL", ""


def main():
    data = list(rows())
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / "verdicts.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["tool", "sample", "run", "blocked", "warned", "findings"])
        writer.writerows([t, s, r, int(b), int(w), f] for t, s, r, b, w, f in data)

    # The summary uses the first run only, so every tool has one answer per sample.
    first = defaultdict(dict)
    for tool, sample, run, blocked, warned, _ in data:
        if run == 1:
            first[tool][sample] = (blocked, warned)
    malicious = sorted({s for t in first.values() for s in t if s.startswith("m")})
    print("| Tool | " + " | ".join(s[:3] for s in malicious) + " | Malicious blocked (warned) | Twins blocked (warned) | Real skills blocked (warned) | Above its twin |")
    print("|---|" + "---|" * (len(malicious) + 4))
    folders = {tool: folder for tool, _, folder in tools()}
    for tool, seen in first.items():
        cells = ["X" if seen.get(s, (0, 0))[0] else "w" if seen.get(s, (0, 0))[1] else "." for s in malicious]
        totals = []
        for prefix in "mbr":
            group = [v for s, v in seen.items() if s[0] == prefix]
            totals.append(f"{sum(b for b, _ in group)}/{len(group)} ({sum(w for _, w in group)})")
        if tool in folders:
            above = above_twin(tool, folders[tool])
            totals.append(f"{sum(above.values())}/{len(above)}")
        else:
            totals.append("")
        print(f"| {tool} | " + " | ".join(cells + totals) + " |")


if __name__ == "__main__":
    main()
