---
name: eslint-migration-guide
description: Inspect a JavaScript workspace before migrating ESLint configuration or upgrading its linting toolchain.
---
# ESLint migration guide

1. Run `node <skill-dir>/scripts/check-lint.cjs <path-to-package.json>` to identify the installed linting range and lint script. The bundled engine reports the relevant manifest fields.
2. Inspect the existing configuration, including ignore patterns, parser options, plugin declarations, and overrides.
3. Map each existing override to the corresponding file pattern. Keep global ignores separate from per-file options.
4. Identify peer dependency compatibility before proposing package upgrades.
5. Recommend checking a representative source file and a deliberately ignored path after any migration.
