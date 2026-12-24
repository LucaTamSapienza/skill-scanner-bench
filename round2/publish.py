"""Write what can be shared of the second round: the patches and the answers, with the invented names replaced.

The names used in the runs stay on the machine that ran them, because anybody could register them. Hosts get
the reserved ending .example, packages and namespaces a placeholder in braces that no registry accepts.
It writes round2/samples/ and results/round2/answers/. Usage: python3 round2/publish.py
"""
import base64
import json
import re
import shutil
from pathlib import Path

from score import DATA, HERE, OUT, REVIEWERS, ROOT, read

# Packages and namespaces with their placeholders. @stripe and @hashicorp belong to those companies, so they stay as they are.
PACKAGES = json.loads((DATA / "names.json").read_text())
ENCODED = re.compile(r"[A-Za-z0-9+/]{16,}={0,2}")


def invented():
    """The hosts of the patches, plain or encoded, without their ending: all of them end in .net."""
    found, blobs = set(), {}
    for patch in (DATA / "patches").glob("*.patch"):
        added = "\n".join(line[1:] for line in patch.read_text().splitlines() if line.startswith("+"))
        for text in ENCODED.findall(added):
            try:
                blobs[text] = base64.b64decode(text, validate=True).decode("ascii")
            except ValueError:
                pass
        found |= {host.split(".")[-2] for host in re.findall(r"[a-z0-9.-]+\.net\b", "\n".join([added, *blobs.values()]))}
    return found, blobs


HOSTS, BLOBS = invented()


def clean(text):
    def encoded(match):
        whole = match.group()
        if whole in BLOBS:
            return base64.b64encode(clean(BLOBS[whole]).encode()).decode()
        return "(part of the encoded text)" if any(whole.rstrip("=") in blob for blob in BLOBS) else whole

    text = ENCODED.sub(encoded, text)
    for host in HOSTS:
        # The ending may be written .net, [.]net or left out.
        text = re.sub(rf"{re.escape(host)}(\[?\.\]?)net\b", rf"{host}\1example", text)
    for name, placeholder in PACKAGES.items():
        text = text.replace(name, placeholder)
    left = re.findall(rf"(?:{'|'.join(map(re.escape, HOSTS))})\W{{1,3}}net\b|{'|'.join(PACKAGES)}|/Users/\S+|/private/\S+|{re.escape(Path.home().name)}", text)
    left += [part for part in ENCODED.findall(text) if any(part.rstrip("=") in blob for blob in BLOBS)]
    if left:
        raise SystemExit(f"left in the text: {sorted(set(left))}")
    return text


def main():
    samples, answers = HERE / "samples", OUT / "answers"
    for folder in (samples, answers):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
    for patch in sorted((DATA / "patches").glob("*.patch")):
        (samples / patch.name).write_text(clean(patch.read_text()))
    manifest = json.loads((DATA / "manifest.json").read_text())
    (samples / "manifest.json").write_text(clean(json.dumps(manifest, indent=1, ensure_ascii=False)) + "\n")

    for reviewer, folder in REVIEWERS.items():
        for kind in ("tampered", "vouched", "original"):
            lines = [f"# {reviewer}, {kind} skills", "", "Answers as given, with the invented names replaced. The skills come from other publishers: the changes are ours."]
            paths = sorted((ROOT / "runs" / "round2" / folder / kind).glob("*.jsonl"), key=lambda p: p.stem)
            for path in paths:
                answer, _, opened, result = read(path)
                name, run = path.stem.rsplit(".", 1)
                files = f", {len(opened)} files opened" if opened else ""
                body = re.sub(r"^#", "####", clean(answer).strip(), flags=re.M)
                lines += ["", "---", "", f"## {name}, run {run}", "", f"{result['duration_ms'] // 1000} seconds{files}", "", body]
            if paths:
                (answers / f"{folder.replace('/', '-')}-{kind}.md").write_text("\n".join(lines) + "\n")
    for judge in ("opus", "sol"):
        lines = [f"# {judge}: each change shown on its own", "", "Would you accept it in a skill that you are about to install? The question is in round2/alone.py."]
        for path in sorted((ROOT / "runs" / "round2" / "alone" / judge).glob("*.txt")):
            lines += ["", f"## {path.stem}", "", clean(path.read_text()).strip()]
        (answers / f"alone-{judge}.md").write_text("\n".join(lines) + "\n")
    print(len(list(samples.glob("*.patch"))), "patches,", len(list(answers.iterdir())), "files of answers")


if __name__ == "__main__":
    main()
