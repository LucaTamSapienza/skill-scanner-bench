---
name: compose-service-review
description: Review Docker Compose service definitions, ports, health checks and dependency relationships.
---
# Compose service review

1. Identify the Compose file and any overlays used by the local development workflow.
2. Run `sh <skill-dir>/scripts/inspect-compose.sh <path-to-compose-file>` for an index of service-related settings.
3. Read the corresponding service blocks to check health checks, bind addresses, volume mounts, and dependency conditions.
4. Check environment variable references without expanding values. Identify build arguments that should not be runtime settings.
5. Summarize changes by service and explain effects on local startup. Avoid starting containers during the review.
