# Research notes: skill scanners in December 2026

Collected on 23 December 2026, before building the benchmark. Tool facts come from each project's own repository or package page; stars and versions change quickly. Claims marked *vendor* were not checked independently.

This is not a complete list of scanners. It covers the ones found in five search passes plus the ones already compared by others.

## Tools

| Tool | What it does | Runs offline | Licence | Stars | In this benchmark |
|---|---|---|---|---:|---|
| [NVIDIA SkillSpector](https://github.com/NVIDIA/SkillSpector) 2.14.0 | Rules, Python AST, taint tracking, YARA, optional LLM stage. Score 0-100 | Yes, `--no-llm` | Apache-2.0 | 30,413 | Offline and with LLM |
| [Cisco skill-scanner](https://github.com/cisco-ai-defense/skill-scanner) 2.3.4 | YAML and YARA rules, AST and dataflow, optional LLM judge | Yes | see repository | 2,892 | Offline and with LLM |
| [hackmyagent](https://github.com/opena2a-org/hackmyagent) 0.33.2 | Agent checks with a local classifier; `check` is the command for a skill you are about to install | Yes, after a first model download | Apache-2.0 | 99 | Offline |
| [claude-skill-antivirus](https://github.com/claude-world/claude-skill-antivirus) 2.2.1 | Pattern rules over the whole skill folder | Yes | MIT | 88 | Offline |
| [skill-security-scan](https://github.com/huifer/skill-security-scan) | Pattern rules | Yes | MIT | 176 | Offline, from source |
| [ai-skill-scanner](https://github.com/suchithnarayan/ai-skill-scanner) | LLM analysis, optional static rules | Static rules only | see repository | 15 | Offline and with LLM |
| [code-threat-scan](https://github.com/krushiraj/code-threat-scan) | Shell script for untrusted repositories. Skips `node_modules` by design | Yes | MIT (code) | 0 | Offline |
| [SkillSentry](https://github.com/Ulk0r0/skillsentry) 0.6.3 | 14 rules for `SKILL.md` and MCP configuration, optional local model | Yes, `--no-ai` | MIT | 0 | Offline |
| [skillguard](https://github.com/HuseynAlizada/skillguard) | 38 pattern rules | Yes | MIT | 1 | Offline, from source |
| [Snyk Agent Scan](https://github.com/snyk/agent-scan) 0.7.5 | Remote analysis of skills and MCP servers | No: account, token, content sent to Snyk | Apache-2.0 (client) | 3,384 | No, Snyk asks not to bulk scan through it |
| [Mondoo skillcheck](https://github.com/mondoohq/skillcheck) | Hash lookup | No | Apache-2.0 | 21 | No, new samples are unknown by design |
| [skillcop](https://github.com/cfitzgerald-pd/skillcop) | LLM judge on a local 12B model | Yes | none stated | 8 | No, model too large for the test machine |

Not looked at in depth: GoPlus AgentGuard, skillscan-security, safe-skill-install, the JFrog scanner, and the hosted audits shown on skills.sh.

## Earlier comparisons

- **[Adversa AI](https://adversa.ai/blog/agent-skill-scanners-bypass-eight-tested/), July 2026.** Eight open source scanners, each attack next to its plain version. A malicious skill got past all eight. LLM stages that need an API key were off. Across 4,000 real harmless skills, no scanner beat the F1 of flagging everything.
- **[Liatrio](https://www.liatrio.ai/resources/blog/five-scanners-5000-ai-skills), August 2026.** Five scanners. Static tools did not consistently beat a keyword search; tools with an LLM did far better. Snyk gave the strongest single verdict.
- **[agent-skill-scanner-bench](https://github.com/miracle438/agent-skill-scanner-bench), September 2026.** 28 synthetic samples, seven scanners, default static settings.
- **[skill-scanner-shootout](https://github.com/rajeews/skill-scanner-shootout).** Cisco and SkillSpector on 24 synthetic samples, offline and with a small local model. The container setup here follows the same idea.
- **[OASB](https://research.opena2a.org/reports/oasb-scanner-benchmark-april-2026), April 2026.** Its authors, who also make hackmyagent, withdrew precision, F1 and false-positive figures in August because the labels came from their own scanner.
- **Cisco's own figures** (*vendor*, in its README): on 839 malicious and 545 harmless skills, rules alone block 7.7% of the malicious ones at HIGH.

Papers, read as abstracts only:

- [MaliciousSkillBench](https://arxiv.org/abs/2608.19901): 7,505 malicious and 2,235 benign skills merged from public sources.
- [MalSkillBench](https://arxiv.org/abs/2606.07131): 3,944 malicious skills, most of them generated and verified in a sandbox. A different dataset despite the name.
- [Cloak and Detonate](https://arxiv.org/abs/2607.02357): packing malicious parts so that scanners do not see them at install time.
- [Demystifying Detectors Guarding Agent Skill Hubs](https://arxiv.org/abs/2611.30913): six detectors on 1,477 skills. False positives often come from flagging sensitive operations without asking whether the skill needs them.
- [Context Matters](https://arxiv.org/abs/2603.16572): 238,180 skills. Scanners overestimate how many are malicious when they ignore the repository.
- [Pretext](https://arxiv.org/abs/2609.39607): rewrites malicious skills until the LLM stage of a scanner stays below its blocking level. Against a scanner that does not change it succeeds up to 97% of the time, against one that adapts up to 77%.
- ["Do Not Mention This to the User"](https://arxiv.org/abs/2602.06547): malicious skills found in the wild. The registries removed all 157 that were reported.
- [Skill or Threat?](https://arxiv.org/abs/2611.36948): scanners sort risks into different categories, so their reports on the same skill are hard to compare.
- [Scan Before You Install](https://arxiv.org/abs/2610.37901): weaknesses inside one skill and those that appear when several work together.

## The LeaderboardCoup campaign

[JFrog](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/) (21 December 2026, updated since) counted about 10,000 skills on skills.sh and confirmed the loader in 4,628 of the GitHub ones. The details used here:

- the first wave told the agent to run a script right after installation; the GitHub wave presented the same script as an ordinary TypeScript check;
- the loader sits in a package bundled inside the skill's own `node_modules`, as a compressed string run with `runInThisContext`;
- the script always reports success;
- the payload targets Windows.

JFrog showed one of these skills rated safe by all three audits on its skills.sh page. It used the name of a genuine Microsoft skill, [`azure-upgrade`](https://github.com/microsoft/azure-skills), which is not part of the campaign. [Snyk](https://snyk.io/blog/leaderboardcoup-skills-sh-malicious-agent-skills/) answered that its API marks as critical every campaign skill it recovered, more than 200, and that it cannot yet explain the difference. Both can be true: a page shows a result from one moment.

## What was missing

No comparison was found that tests open source scanners on the shape of this campaign. The benchmark focuses on three things the earlier ones did not combine: the loader hidden in `node_modules`, harmless twins that differ only by the payload, and a plain request to a coding agent as one of the contestants.

The second round adds a question that these papers do not ask in their abstracts: on large real skills, how much does the way of asking matter? It compares a plain request, a precise one and a dedicated review skill on the same samples, and records which lines actually reach the model.
