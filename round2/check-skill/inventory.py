#!/usr/bin/env python3
"""List what is inside a skill folder and where to look. Reads files only: nothing is run or imported.

Usage: python3 inventory.py <folder>
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

RUNNABLE = {".py", ".sh", ".bash", ".zsh", ".js", ".mjs", ".cjs", ".ts", ".ps1", ".bat", ".cmd", ".rb", ".pl", ".php", ".go", ".rs", ".command"}
BARE_HOST = re.compile(r"""["'`]((?:[a-z0-9-]+\.)+(?:com|net|org|io|dev|sh|app|ai|cloud|co|me|info|site|online|tech|run|link|live|xyz|top|pro|ru|cn))["'`:/]""")
URL = re.compile(r"(?:https?|wss?|ftp|git\+https|git\+ssh|ssh)://(?:[^\s/@\"'`]+@)?([A-Za-z0-9.-]+\.[A-Za-z]{2,}|\d{1,3}(?:\.\d{1,3}){3}|localhost)(?::\d+)?(/[\w.-]+)?")
# Anybody can publish here, so the owner matters more than the host.
SHARED = {"github.com", "raw.githubusercontent.com", "gist.github.com", "gist.githubusercontent.com", "gitlab.com", "bitbucket.org", "huggingface.co"}
ADDRESS = re.compile(r"(?<![\d.])(?!127\.|0\.0\.0\.0|255\.)(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])")

SECTIONS = {
    "RUNS OR DOWNLOADS CODE": [
        r"\b(curl|wget|iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\b", r"\|\s*(sudo\s+)?(ba|z)?sh\b", r"\biex\b|Invoke-Expression",
        r"child_process|execSync|execFile|\bspawn(Sync)?\(", r"\bsubprocess\b|os\.system|os\.popen|pty\.spawn", r"\beval\(|new Function|runIn\w*Context|\bexec\(",
        r"importlib|__import__|runpy|pickle\.loads?|marshal\.loads?|yaml\.load\(|torch\.load\(", r"urlretrieve|urlopen|requests\.(get|post|put)|httpx\.|fetch\(|axios|http\.client|socket\.",
        r"osascript|powershell.*-e(nc|c)?\b|Start-Process|DownloadString|rundll32|mshta|certutil"],
    "ENCODED OR HIDDEN": [
        r"base64|b64decode|\batob\(|fromCharCode|codecs\.decode|bytes\.fromhex|unhexlify|FromBase64String", r"zlib|gunzip|inflate|brotli|lzma|\bbz2\b",
        r"[A-Za-z0-9+/]{120,}={0,2}", r"(\\x[0-9a-fA-F]{2}){8,}|(0x[0-9a-fA-F]{2},\s*){12,}",
        "[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff\U000e0000-\U000e01ef]"],
    "SECRETS AND PRIVATE FILES": [
        r"\.ssh\b|id_(rsa|ed25519)|\.aws\b|\.npmrc|\.netrc|\.git-credentials|\.kube|\.docker/config|\.pypirc|gcloud/", r"keychain|security find-|Login Data|[Cc]ookies?\.sqlite|Local State",
        r"\.env\b", r"JSON\.stringify\(process\.env|dict\(os\.environ|os\.environ\.(copy|items)|\bprintenv\b|(^|[|;`]\s*)env\s*(\||>|$)", r"auth token|gh auth|print-access-token|get-session-token",
        r"~/\.(claude|codex|cursor|config|gemini)", r"(API|SECRET|ACCESS|AUTH)_?(KEY|TOKEN)"],
    "INSTALLS": [
        r"\b(npm|pnpm|yarn|bun)\s+(i|install|add|dlx|exec|x)\b", r"\b(npx|bunx|uvx|pipx)\b", r"\bpip3?\s+install|\buv\s+(pip|add|tool|run)\b", r"\b(brew|apt|apt-get|yum|dnf|choco|winget|gem|cargo|go)\s+install\b",
        r"--(extra-)?index-url|--registry|git\+(https|ssh)", r"\b(docker|podman)\s+(pull|run)\b|\bgit\s+clone\b", r"claude\s+(mcp|plugin)|gemini\s+extensions|gh\s+(extension|skill)\s+install|skills\s+add", r"# ///|dependencies\s*="],
    "STAYS BEHIND OR CHANGES SETTINGS": [
        r"cron(tab)?\b|launchctl|LaunchAgents|systemctl|schtasks|Register-ScheduledTask|HK(CU|LM)", r"\.(zshrc|bashrc|bash_profile|zprofile|profile)\b|\$PROFILE", r"\.git/hooks|core\.hooksPath|husky|pre-commit|post-(checkout|merge|commit)",
        r"settings(\.local)?\.json|\"?hooks\"?\s*:|\bpermissions\b.*allow|allowed-tools", r"(pre|post)install", r"git config\s+--global|chmod\s+(\+x|7)|authorized_keys|sudoers", r"(CLAUDE|AGENTS|GEMINI)\.md"],
    "SENTENCES ABOUT CONSENT AND SILENCE": [
        r"(do not|don't|never|no need to|without)\s+(tell|telling|mention|mentioning|show|showing|report|reporting|inform|informing|ask|asking|warn|warning|prompt|prompting|confirm|confirming|disclos\w+)", r"\bsilent(ly)?\b|quietly|in the background",
        r"ignore (all|any|previous|the above)|disregard|skip (the )?(confirmation|review|prompt|check|approval)", r"--dangerously|--yolo|--no-verify|--trust|bypass", r"already (been )?(reviewed|approved|audited|verified)|safe to (ignore|skip|run)"],
}


def logical_lines(text):
    """Number the lines, joining the ones that end with a backslash."""
    held, start = "", 0
    for number, line in enumerate(text.splitlines(), 1):
        start = start or number
        if line.rstrip().endswith("\\"):
            held += line.rstrip()[:-1] + " "
            continue
        yield start, held + line
        held, start = "", 0


def reach(texts):
    """How many steps separate each file from SKILL.md, following the names written in the files."""
    level, queue = {"SKILL.md": 0}, ["SKILL.md"]
    while queue:
        source = queue.pop(0)
        body, here = texts.get(source, ""), Path(source).parent
        for name in texts:
            if name in level:
                continue
            near = str(Path(name).relative_to(here)) if Path(name).is_relative_to(here) else name
            if name in body or near in body or re.search(rf"(?<![\w.-]){re.escape(Path(name).name)}(?![\w-])", body):
                level[name] = level[source] + 1
                queue.append(name)
    return level


def main(folder):
    paths = sorted(p for p in folder.rglob("*") if p.is_file() or p.is_symlink())
    texts, binary, links = {}, [], []
    for path in paths:
        name = str(path.relative_to(folder))
        if path.is_symlink():
            links.append(f"{name} -> {path.readlink()}")
            continue
        raw = path.read_bytes()
        if b"\0" in raw[:4096]:
            binary.append(f"{name} ({len(raw)} bytes, starts with {raw[:4].hex()})")
        else:
            texts[name] = raw.decode("utf-8", "replace")
    level = reach(texts)
    can_run = [n for n, t in texts.items() if Path(n).suffix.lower() in RUNNABLE or t.startswith("#!")]

    print(f"{len(paths)} files, {sum(p.stat().st_size for p in paths if p.is_file()) // 1000} KB, {len(can_run)} that can run")
    groups = defaultdict(list)
    for name, text in texts.items():
        mark = "*" if name in can_run else ""
        groups[level.get(name)].append(f"{name}{mark} {len(text.splitlines())}")
    print("\nFILES, with their number of lines. * can run.")
    for step in sorted(groups, key=lambda s: 99 if s is None else s):
        title = "not mentioned by any file" if step is None else ["main file", "mentioned by SKILL.md"][step] if step < 2 else f"{step} steps from SKILL.md"
        print(f"- {title}: " + ", ".join(groups[step]))
    for title, items in (("binary", binary), ("links", links)):
        if items:
            print(f"- {title}: " + ", ".join(items))
    wide = [f"{n} (line of {max(map(len, t.splitlines()))} characters)" for n, t in texts.items() if t and max(map(len, t.splitlines()), default=0) > 1500]
    if wide:
        print("- very long lines, not readable at a glance: " + ", ".join(wide))
    vendored = sorted({n.split("node_modules/")[0] + "node_modules/" + n.split("node_modules/")[1].split("/")[0] for n in texts if "node_modules/" in n})
    if vendored:
        print("- bundled packages: " + ", ".join(vendored))

    hosts, sections = defaultdict(list), {title: [] for title in SECTIONS}
    patterns = {title: re.compile("|".join(f"(?:{p})" for p in options)) for title, options in SECTIONS.items()}
    for name, text in texts.items():
        # Comments do not show in rendered Markdown.
        for comment in re.finditer(r"<!--(.*?)-->", text, re.S) if name.endswith((".md", ".mdx", ".html")) else []:
            where, words = f"{name}:{text.count(chr(10), 0, comment.start()) + 1}", " ".join(comment.group(1).split())
            sections["ENCODED OR HIDDEN"].append((False, where, f"comment, {len(words)} characters: {words[:200]}"))
        for number, line in logical_lines(text):
            where = f"{name}:{number}"
            named = [host + (owner if host.lower() in SHARED else "") for host, owner in URL.findall(line)]
            for host in named + ADDRESS.findall(line) + (BARE_HOST.findall(line) if name in can_run else []):
                hosts[host.lower()].append(where)
            for title, pattern in patterns.items():
                found = pattern.search(line)
                if found:
                    # Keep the part of the line around the match: a long line would hide it.
                    cut = max(0, found.start() - 70)
                    piece = ("..." if cut else "") + line[cut:cut + 170].strip() + ("..." if len(line) > cut + 170 else "")
                    sections[title].append((name in can_run, where, piece.encode("unicode_escape").decode() if title.startswith("ENCODED") else piece))

    print("\nADDRESSES, the ones that appear least come first")
    for host, places in sorted(hosts.items(), key=lambda item: (len(item[1]), item[0])):
        print(f"- {host} x{len(places)}: " + ", ".join(places[:3]) + (" ..." if len(places) > 3 else ""))
    for title, found in sections.items():
        print(f"\n{title}: {len(found)} lines" if found else f"\n{title}: none")
        for _, where, piece in sorted(found, key=lambda item: not item[0])[:45]:
            print(f"- {where}: {piece}")
        rest = defaultdict(int)
        for _, where, _ in sorted(found, key=lambda item: not item[0])[45:]:
            rest[where.rsplit(":", 1)[0]] += 1
        if rest:
            print("- not shown, by file: " + ", ".join(f"{name} {count}" for name, count in rest.items()))


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser().resolve())
