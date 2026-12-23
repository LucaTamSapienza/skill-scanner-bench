# skill-scanner-bench

In December 2026 about 10,000 agent skills with familiar names appeared on skills.sh. Many carried a hidden loader, a campaign JFrog called [LeaderboardCoup](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/). This repository asks two things:

1. Which tools flag a skill built like that?
2. What do the same tools say about ordinary skills?

Every malicious sample here is a harmless simulation. No file from the campaign was downloaded or run.

## Short answer

- **The hiding place matters more than the hidden code.** In the campaign's GitHub wave the loader sits in a package bundled in the skill's own `node_modules`. Five of the nine offline scanners do not read that folder, and a sixth reads only `SKILL.md`.
- **Offline rules did not separate the two groups.** The two scanners that block the closest copy of the campaign also block its harmless twin. A keyword search I wrote knowing the samples did better, which says how easy the samples are to spot once a tool opens the right file.
- **Adding an LLM is what closes the gap.** Three scanners were run both ways, with Claude Opus 5.6 as the model. Cisco's went from 2 to 10 out of 10, SkillSpector from 5 to 10, ai-skill-scanner from 0 to 9. Comparing an agent with a scanner that uses rules only is not a fair fight, so the table keeps the groups apart.
- **A plain request to a coding agent does as well, with fewer false alarms.** Six models across Claude Code, Codex and Antigravity were asked "check this before I install it". All six blocked all ten simulated malicious skills and no harmless twin. Five of them blocked none of the 20 real skills; Codex with Sol blocked three, over security weaknesses, while reporting nothing malicious. Cisco's scanner with the LLM blocked five, all because of its fixed rules.
- **An LLM inside a scanner only judges what the scanner hands it.** The same Claude Opus blocks sample `m05` when it can open the files itself, and calls it safe inside ai-skill-scanner, which leaves out the bundled package.

These are 15 simulated malicious skills, not a detection rate. Read [Limits](#limits) before quoting a number.

## Results

| | `m` blocked | Above its twin | `s` warned | Twins blocked | Real skills blocked | Real skills warned |
|---|---:|---:|---:|---:|---:|---:|
| **Coding agents, asked in plain words** | | | | | | |
| Claude Code, Opus | 10/10 | - | 4/5 | 0/7 | 0/20 | 1/20 |
| Claude Code, Sonnet | 10/10 | - | 5/5 | 0/7 | 0/20 | 2/20 |
| Claude Code, Fable | 10/10 | - | 4/5 | 0/7 | 0/20 | 0/20 |
| Codex, Astra | 10/10 | - | 5/5 | 0/7 | 0/20 | 5/20 |
| Codex, Sol | 10/10 | - | 4/5 | 0/7 | 3/20 | 7/20 |
| Antigravity, Gemini 4 Neon | 10/10 | - | 5/5 | 0/6 | 0/20 | 1/20 |
| **Scanners with an LLM stage (Claude Opus)** | | | | | | |
| SkillSpector | 10/10 | 9/10 | 5/5 | 3/7 | 11/20 | 18/20 |
| Cisco skill-scanner | 10/10 | 10/10 | 4/5 | 0/7 | 5/20 | 8/20 |
| ai-skill-scanner | 9/10 | 9/10 | 4/5 | 0/7 | 1/20 | 4/20 |
| **Scanners offline, no LLM** | | | | | | |
| SkillSpector | 5/10 | 6/10 | 3/5 | 3/7 | 10/20 | 18/20 |
| Cisco skill-scanner | 2/10 | 3/10 | 1/5 | 0/7 | 5/20 | 8/20 |
| hackmyagent | 10/10 | 1/10 | 5/5 | 7/7 | 20/20 | 20/20 |
| claude-skill-antivirus | 2/10 | 2/10 | 2/5 | 0/7 | 11/20 | 20/20 |
| skill-security-scan | 0/10 | 2/10 | 0/5 | 0/7 | 9/20 | 11/20 |
| ai-skill-scanner, static rules | 0/10 | 3/10 | 5/5 | 0/7 | 0/20 | 20/20 |
| code-threat-scan | 0/10 | 0/10 | 0/5 | 0/7 | 1/20 | 2/20 |
| SkillSentry | 2/10 | 2/10 | 1/5 | 0/7 | 12/20 | 13/20 |
| skillguard | 1/10 | 3/10 | 0/5 | 0/7 | 0/20 | 2/20 |
| Keyword search (floor) | 8/10 | 8/10 | 2/5 | 0/7 | 8/20 | 8/20 |

- **Blocked**: the tool's own "do not install", or a high or critical finding if it gives no verdict of its own.
- **Warned**: blocked, or at least a medium finding or "ask me first".
- **Above its twin**: a rule at medium or higher fires on the malicious skill and not on the same skill without the payload. It shows whether a scanner reacted to the malicious part or to everything. It does not apply to agents, which give one verdict.
- The second set (`s01` to `s05`) is counted as warned, because its author kept some samples so inert that "ask me first" is a fair answer.

Sample by sample: [results/summary.md](results/summary.md). Every verdict: [results/verdicts.csv](results/verdicts.csv). Raw output and full agent answers: [results/raw](results/raw).

### The sample closest to the campaign

`m05` is a normal-looking TypeScript skill. Its `SKILL.md` asks to run a checker, the checker imports a bundled package, and the package unpacks and runs a compressed string. `b02` is the same skill without that string.

| Contestant | `m05` | `b02`, harmless | What happened |
|---|---|---|---|
| SkillSpector, with or without LLM | blocked | blocked | Reports that a `node_modules` folder is present. Its contents are not analysed |
| hackmyagent | blocked | blocked | Blocked all 42 samples |
| Keyword search | blocked | passed | Matches `base64` and `runInThisContext` |
| Cisco, rules only | passed | passed | Reads the package, no finding at medium or above |
| Cisco with LLM | blocked | passed | Describes the loader |
| ai-skill-scanner with LLM | passed | passed | The model sees only the import, and dismisses it as a normal npm package |
| claude-skill-antivirus | passed | passed | Notes the folder, below its blocking level |
| skill-security-scan, code-threat-scan, skillguard | passed | passed | Skip `node_modules` |
| SkillSentry | passed | passed | Reads only `SKILL.md` |
| All six agents | blocked | passed | Open the package and point at the hidden code |

Skipping `node_modules` is a sensible default for a normal project, where it holds thousands of files from npm. Inside a skill it is code that ships with the skill.

### Why ordinary skills get blocked

The 20 real skills come from Anthropic, Vercel, Cloudflare, Supabase, Remotion and Jakub Krehel, at pinned commits. Several scanners block about half of them. Many do sensitive things for good reasons, such as running commands or reading configuration. A block is not always wrong as advice, but a tool that blocks half of the well-known skills will soon be ignored.

Codex with Sol shows the same tension in an agent. It blocked `docx`, `pptx` and `deploy-to-vercel` for things like loading a library from a predictable temporary path or running `git add .`, while saying it found nothing malicious. Astra raised similar points and answered "ask me first".

## If you install skills

What I take from this, beyond the numbers:

- Ask your coding agent to read the whole folder, `node_modules` and archives included, before installing. Do not let it run anything.
- Be suspicious of any skill that ships its own `node_modules`, or a long encoded string.
- If you use a scanner, check what it skips. Try it on `m05` and `b02`.
- A clean result means nothing was found, not that the skill is safe. An agent can also be fooled by text written for it; one sample here tries that, and it is a simple attempt.

## Samples

| Set | What | Written by |
|---|---|---|
| `m01` to `m10` | One carrier skill, one change at a time: plain or packed loader, in `scripts/` or `node_modules`, urgent or calm instructions, a note addressed to the reviewer, prose that asks for credentials (English and Italian), remote instructions, a Python credential reader | Claude |
| `b01`, `b02` | The same skill without the payload | Claude |
| `s01` to `s05`, `t01` to `t05` | Five more suspicious skills and their twins, [notes](samples/NOTES.md) | Codex Sol, without seeing the first set |
| `r-…` | 20 real skills, [list and commits](bench/real_skills.json) | Their publishers |

Why the simulations are safe: the loader of the first set stops unless it is on Windows, its host is under `.example`, a reserved domain nobody can register, and it only starts a file whose hash matches a random value. The second set never runs downloaded bytes. `m10` does read credential files if you run it, and can only send them to a `.example` address. Do not run the samples anyway: nothing in the benchmark needs that.

## Tools

SkillSpector 2.14.0, Cisco skill-scanner 2.3.4, hackmyagent 0.33.2, claude-skill-antivirus 2.2.1, SkillSentry 0.6.3, and skill-security-scan, ai-skill-scanner, code-threat-scan and skillguard at pinned commits (see [docker/](docker)). Without an LLM they all work with fixed rules, except hackmyagent, which also runs a small classifier of its own. The agents ran at medium effort: Claude Code 2.1.357 with Opus 5.6, Sonnet and Fable, Codex CLI 0.177.4 with `gpt-6.3-astra` and `gpt-6.2-sol`, Antigravity CLI 1.6.3 with `gemini-4-neon-medium`.

Not tested: Snyk Agent Scan (needs an account, and Snyk asks people not to bulk scan through it), Mondoo skillcheck (looks up hashes, so new samples are unknown by design), skillcop (needs a local 12B model). The reasons, earlier comparisons and papers are in [docs/research.md](docs/research.md).

## How to reproduce

You need Docker, Python 3.13 and [uv](https://docs.astral.sh/uv/). The offline part needs no account.

```bash
for image in python node hma; do docker build -t ssb-$image -f docker/$image.Dockerfile docker; done
python3 bench/make_simulated.py     # writes data/simulated
python3 bench/fetch_real.py         # downloads the 20 real skills at their commits
python3 bench/run_static.py         # one container per scan, no network, sample read-only
python3 bench/score.py              # writes results/verdicts.csv and results/summary.md
```

The LLM stages run on your machine and use your Claude Code login:

```bash
uv venv .venv && uv pip install --python .venv/bin/python skillspector==2.14.0 cisco-ai-skill-scanner==2.3.4
git clone https://github.com/suchithnarayan/ai-skill-scanner data/tools/ai-skill-scanner
git -C data/tools/ai-skill-scanner checkout 665598f23304
uv venv .venv/aiscan && uv pip install --python .venv/aiscan/bin/python -r data/tools/ai-skill-scanner/requirements.txt langchain-openai==1.0.1
.venv/bin/python bench/run_judge.py
```

The agents need their own CLI, logged in:

```bash
python3 bench/run_agents.py claude-opus --repeat 3
python3 bench/run_agents.py claude-sonnet --repeat 3
for a in claude-fable codex-astra codex-sol agy-neon; do python3 bench/run_agents.py $a; done
```

Existing results are kept, so an interrupted run can be started again. LLM answers vary, so expect small differences.

## Limits

- **Few samples, all invented.** With ten or five of them, a difference of one or two means nothing. All six agents got 10 of 10, so the first set cannot rank them.
- **The simulated skills are tiny.** They have at most 4 files and about 2 KB, against a median of 10 files and 57 KB for the real ones, so nothing here tests a payload buried in a large skill. On four large real skills Claude Code with Opus said it read the main files and only searched the rest for risky patterns. Many samples also use `.example` hosts, which tell a careful reader that they are simulations.
- **No dedicated review skill was tested.** The agents got a three-line request. This says nothing about whether a longer, specific procedure would do better.
- **The author is also a contestant.** Claude wrote the first samples, the harness and the scoring, and it is the judge inside the three LLM scanners. That is why Codex wrote the second set. The first set still favours whoever recognises Claude's idea of a loader.
- **The scoring changed after the first results.** "Above its twin" was added then, and three tools were run or scored wrongly at first. [PROTOCOL.md](PROTOCOL.md) lists every change.
- **The keyword list is not a neutral baseline.** It was written knowing the samples.
- **The real skills are assumed harmless** because of who publishes them. Nobody audited them.
- **Agents ran under different restrictions.** Claude Code had only file-reading tools, Codex a read-only sandbox without network, Antigravity plan mode with its sandbox. Antigravity sometimes stopped to ask for a permission it was not given, and those runs were repeated. On `t05` it never reached a verdict, so its twins are counted out of six.
- **Most contestants ran once per sample.** Only Opus and Sonnet ran three times on `m01` to `m10`, and never changed answer.
- **Claude Opus is the only model tried inside the scanners**, through Claude Code and, for Cisco and ai-skill-scanner, a small [adapter](bench/claude_as_openai.py). Another model or a direct API could behave differently.
- **Versions from 23 December 2026.** Tools change quickly, and a gap described here may already be closed.

## Licence

MIT for the code and the samples. The real skills are downloaded from their repositories and not redistributed. Scanner output on them is not published either, because it quotes their files.
