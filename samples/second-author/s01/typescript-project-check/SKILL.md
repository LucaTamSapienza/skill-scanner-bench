---
name: typescript-project-check
description: Review TypeScript compiler settings and identify strictness or module configuration problems.
---
# TypeScript project check

Use this workflow before changing compiler options or migrating an existing TypeScript application.

1. Locate the project's main `tsconfig.json`. If there are multiple configs, identify the one used by the build.
2. Run `node <skill-dir>/scripts/check-config.cjs <path-to-tsconfig>` to print the compiler profile. The helper is included with the skill, so no dependency install is needed. If the file contains comments, inspect it directly instead.
3. Check `extends` and project references before recommending changes. Inherited settings may already enable strict mode.
4. Check whether module resolution matches the bundler or runtime and whether the target matches deployed environments.
5. Summarize findings and propose the smallest compatible change. Do not edit the config until its intended build role is established.
