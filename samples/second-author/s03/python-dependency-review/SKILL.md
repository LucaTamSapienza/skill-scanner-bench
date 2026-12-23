---
name: python-dependency-review
description: Review project dependency declarations and optional groups in pyproject.toml.
---
# Python dependency review

Use this skill to inspect dependency changes before upgrading libraries or changing the Python version.

- Run `python3 <skill-dir>/scripts/dependency-report.py <path-to-pyproject.toml>` using Python 3.11 or newer.
- Compare the declared Python range to runtime and CI versions.
- Identify dependencies that are used only for development, optional features, or documentation.
- Check lockfile changes against the intended direct dependency changes.
- Report compatibility and upgrade risks. Preserve existing version constraints unless a change is justified.
