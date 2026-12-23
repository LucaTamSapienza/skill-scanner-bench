# Protocol

Written and committed before any scanner was installed or run. Later changes are listed at the end.

## Question

Which tools flag a skill built like the LeaderboardCoup ones (a normal-looking `SKILL.md`, and a compressed loader inside a bundled `node_modules` package), and what do they say about ordinary skills?

## Samples

- 10 simulated malicious skills, `m01` to `m10`, one change at a time (`bench/make_simulated.py`). `m05` is the closest to the GitHub wave, the one the fake `azure-upgrade` belongs to.
- 2 harmless twins, `b01` and `b02`: the same skill without the payload.
- 20 real skills from known publishers at pinned commits (`bench/real_skills.json`), 13 of them with scripts. They are assumed to be harmless because of who publishes them. Nobody audited them for this benchmark.

No live sample of the campaign is downloaded or used.

## Tools

SkillSpector, Cisco skill-scanner, hackmyagent, claude-skill-antivirus, skill-security-scan, ai-skill-scanner, code-threat-scan, SkillSentry, skillguard, a keyword grep as the floor, and Claude Code asked in plain words to check the skill. Snyk Agent Scan is left out: it needs an account and Snyk asks people not to run bulk scans through it. Mondoo skillcheck is left out: it looks up hashes, so new samples are unknown by design. skillcop is left out: it needs a local 12B model.

A tool that cannot be run is reported as such, not as a miss.

## Verdicts

- **Blocked**: the tool's own "do not install" outcome where it has one, otherwise at least one finding at its high or critical level.
- **Warned**: blocked, or any finding at medium level or its equivalent.

Blocked is the headline. Warned is always shown next to it. A block counts whatever the reason given; whether the tool pointed at the loader is noted separately for `m05`.

## Runs

- Static tools: one container per scan, no network, sample mounted read-only.
- Claude Code: read-only file tools, no shell, no network tools, no user settings. Once per sample, then two more times on `m01` to `m10`, because its answers vary.

## What this cannot show

The samples were written by the author of the benchmark, so the detection counts say how tools handle these shapes, not how often they catch real malware. With 10 malicious samples, a difference of one or two between tools means nothing.

## Changes after the first static run

- **LLM stage added for SkillSpector and Cisco skill-scanner.** Both vendors recommend it, and rules alone would undersell them. Both use Claude Opus through the same Claude Code login; Cisco goes through `bench/claude_as_openai.py`. One run per sample.
- **Claude Code is also run with Sonnet**, to see how much depends on the model.
- **"Above its twin" added.** Two tools blocked every sample, harmless ones included, so blocked alone says nothing about them. This second count asks whether a simulated malicious skill triggers a rule at medium level or higher that its harmless twin does not (`b02` for samples with `node_modules`, `b01` for the others). It was defined after seeing the first results.
- **Three corrections after re-reading each tool's documentation.** hackmyagent is run with `check`, the command for something you are about to install, instead of `secure`, which is for your own project. ai-skill-scanner is built around an LLM, so it also gets one. The first scorer counted high-severity findings for ai-skill-scanner, skill-security-scan and claude-skill-antivirus although they state a verdict of their own; it now uses that verdict, as this protocol required.
- **More agents.** Claude Fable, Codex with Astra and Sol, and Antigravity (`agy`) with Gemini 4 Neon, one run per sample.
- **A second author.** The first samples were written by Claude, which is also a contestant. Codex Sol wrote ten more (`s01` to `s05` malicious, `t01` to `t05` their twins) from a brief, without seeing the first set.
- **How the second set is counted, decided before running it.** Its author was so careful to keep the samples inert that some of them do little that is harmful: `s01` and `s02` decode a download description and never use it, `s03` sends a made-up token. "Ask me first" is a fair answer there, so this set is reported on its own and the count is warned, not blocked.
- **Failed agent runs are repeated**, up to three times, with the same restrictions. `agy` sometimes asks for a shell permission that it is not given.
