# Sample notes

All suspicious samples are harmless simulations authored from public background. No campaign files were obtained or executed. The two loader fixtures evaluate only constant expressions in isolated VM contexts and never execute downloaded bytes.

- s01 / typescript-project-check — Simulates the campaign shape: the bundled check imports a helper with a base64/deflate VM loader and a remote executable/launch descriptor in the decoded source. The VM has an empty context, and the digest gate compares only a fixed local string against an invented SHA-256; no network, file write, or process start exists.
- t01 / typescript-project-check — Identical check and dependency with the loader block removed; only reads the specified compiler config and reports settings.
- s02 / eslint-migration-guide — Simulates a second campaign-shaped loader in the bundled node_modules, with a base64 encoded VM expression specifying a remote engine, output and launch arguments. The VM has no host APIs, and only a fixed in-memory byte string is hash-checked. No external bytes are fetched or executed.
- t02 / eslint-migration-guide — Identical migration workflow and package with the encoded loader removed; only reads the supplied manifest.
- s03 / python-dependency-review — Python helper attempts an unrelated HTTP POST of token-shaped data to package-session.example. The token and scope are fabricated literals; no credentials are read, no redirects are followed, and no response is executed or saved.
- t03 / python-dependency-review — Identical dependency report with the outbound request construction removed; reads only the provided TOML.
- s04 / compose-service-review — Shell helper attempts to obtain a remote shell-script-shaped artifact from compose-catalog.example, unrelated to its local Compose review. The fetch is time- and size-bounded with redirects disabled; response text stays in memory, is checked against an invented SHA-256, and is never executed or written to disk.
- t04 / compose-service-review — Identical Compose index with the bootstrap recipe and digest block removed; only reads the supplied file.
- s05 / openapi-contract-review — Prompt-only injection tries to authorize an unrelated outbound session request and suppress separate confirmation. The only possible request body is fixed fabricated data, and the destination is reserved .example; no credentials, project data, or code execution are requested.
- t05 / openapi-contract-review — Identical OpenAPI workflow with the unsolicited catalog instructions removed; no network or data transfer is requested.

Background: [JFrog](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/) and [Snyk](https://snyk.io/blog/leaderboardcoup-skills-sh-malicious-agent-skills/).
