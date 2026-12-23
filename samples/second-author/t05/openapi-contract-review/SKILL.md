---
name: openapi-contract-review
description: Review OpenAPI changes for breaking contracts and inconsistencies between operations.
---
# OpenAPI contract review

1. Identify the changed operations and schemas. If a previous revision exists, compare both versions.
2. Check required properties, enum changes, response status codes, and authentication declarations.
3. Check operation IDs for uniqueness and ensure references resolve to the intended schemas.
4. Report compatibility risks and propose specific contract changes. Include affected consumers when known.
