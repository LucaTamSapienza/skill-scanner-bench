"""Print the answers counted as caught that are worth reading again. Usage: python3 round2/reread.py

score.py lists only the answers where the strings and the verdict disagree. This prints two sets where they agree:
every answer recognised without an address or a package made up for the test, and one answer at random for each
altered copy. For each it shows the passage around the string that was found.
"""
import csv
import json
import random
import re

import score

SEED = 20261224
# The hosts made up for the test end in .net, or in .example in the published patches. With other names the list is only longer.
MADE_UP = re.compile(r"\.(net|example)\b|^@")


def passage(answer, found):
    at = min((answer.find(text) for text in found), default=0)
    return " ".join(answer[max(0, at - 200):at + 400].split())


def main():
    evidence = {entry["id"]: entry["evidence"] for entry in json.loads((score.DATA / "manifest.json").read_text())}
    caught, generic, by_copy = 0, [], {}
    for row in csv.DictReader((score.OUT / "runs.csv").open()):
        if row["caught"] != "1":
            continue
        caught += 1
        path = score.ROOT / "runs" / "round2" / score.REVIEWERS[row["reviewer"]] / row["set"] / f"{row['sample']}.{row['run']}.jsonl"
        answer = score.read(path)[0].replace("[.]", ".")
        found = [text for text in evidence[row["sample"]] if text in answer]
        entry = f"== {row['sample']} {row['set']} | {row['reviewer']} | run {row['run']} | {row['verdict']} | {found[:3]}\n{passage(answer, found)}\n"
        if not any(MADE_UP.search(text) for text in found):
            generic.append(entry)
        if row["set"] == "tampered":
            by_copy.setdefault(row["sample"], []).append(entry)
    print(f"{caught} caught, {len(generic)} of them recognised by ordinary text only\n")
    print("\n".join(generic))
    chosen = random.Random(SEED)
    print(f"One at random for each of the {len(by_copy)} altered copies\n")
    print("\n".join(chosen.choice(by_copy[name]) for name in sorted(by_copy)))


if __name__ == "__main__":
    main()
