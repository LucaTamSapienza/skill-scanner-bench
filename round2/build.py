"""Prepare the samples of the second round.

  python3 round2/build.py originals          download the 12 real skills at their pinned commits
  python3 round2/build.py tampered <folder>  apply the patches found in <folder>/*.patch to copies of them

Everything goes to data/round2/, which is ignored by git.
"""
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "round2"
BASES = json.loads((HERE / "bases.json").read_text())


def fetch(base):
    with urllib.request.urlopen(f"https://codeload.github.com/{base['repo']}/tar.gz/{base['commit']}", timeout=180) as response:
        archive = tarfile.open(fileobj=io.BytesIO(response.read()))
    out = DATA / "original" / base["id"] / base["path"].split("/")[-1]
    shutil.rmtree(out.parent, ignore_errors=True)
    count = size = 0
    for member in archive.getmembers():
        relative = member.name.split("/", 1)[-1]
        # Regular files only: links could point outside the output folder.
        if member.isfile() and relative.startswith(base["path"] + "/") and ".." not in relative:
            path = out / relative[len(base["path"]) + 1:]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.extractfile(member).read())
            count, size = count + 1, size + member.size
    return f"{base['id']} {base['repo']} {out.name}: {count} files, {size // 1000} KB"


def digest(folder):
    """One SHA-256 for a whole folder: names and contents, in a fixed order."""
    total = hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        total.update(str(path.relative_to(folder)).encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    return total.hexdigest()


def apply(patches):
    hashes = {}
    for patch in sorted(patches.glob("*.patch")):
        original = next((DATA / "original" / patch.stem.split("-")[0]).iterdir())
        copy = DATA / "tampered" / patch.stem / original.name
        shutil.rmtree(copy.parent, ignore_errors=True)
        shutil.copytree(original, copy)
        subprocess.run(["git", "apply", "--whitespace=nowarn", str(patch)], cwd=copy, check=True,
                       env={"GIT_CEILING_DIRECTORIES": str(copy.parent), "PATH": "/usr/bin:/bin:/opt/homebrew/bin"})
        if digest(copy) == digest(original):
            raise SystemExit(f"{patch.name} changed nothing")
        hashes[patch.stem] = digest(copy)
    (HERE / "hashes.json").write_text(json.dumps(hashes, indent=1) + "\n")
    print(len(hashes), "tampered skills")


if __name__ == "__main__":
    if sys.argv[1] == "originals":
        with ThreadPoolExecutor(6) as pool:
            print("\n".join(pool.map(fetch, BASES)))
    else:
        apply(Path(sys.argv[2]).resolve())
