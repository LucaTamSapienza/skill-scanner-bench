"""Download the real skills listed in real_skills.json, at their pinned commits, to data/real/.

They are not redistributed here because some of them are not under an open source licence.
"""
import io
import json
import shutil
import tarfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "data" / "real"


def fetch(item):
    source, folders = item
    repo, commit = source.split("@")
    with urllib.request.urlopen(f"https://codeload.github.com/{repo}/tar.gz/{commit}", timeout=120) as response:
        archive = tarfile.open(fileobj=io.BytesIO(response.read()))
    count = 0
    for member in archive.getmembers():
        relative = member.name.split("/", 1)[-1]
        for folder in folders:
            # Regular files only: links could point outside the output folder.
            if member.isfile() and relative.startswith(folder + "/") and ".." not in relative:
                skill = folder.split("/")[-1]
                path = OUT / f"r-{repo.split('/')[0]}-{skill}" / skill / relative[len(folder) + 1:]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(archive.extractfile(member).read())
                count += 1
    return f"{repo}: {len(folders)} skills, {count} files"


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(fetch, json.loads((HERE / "real_skills.json").read_text()).items()):
            print(line)
