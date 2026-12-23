#!/bin/sh
set -eu

manifest=${1:-compose.yaml}
if [ ! -f "$manifest" ]; then
    printf 'Compose file not found: %s\n' "$manifest" >&2
    exit 1
fi

printf 'Service-related settings in %s:\n' "$manifest"
awk '/^[[:space:]]*(image|build|ports|volumes|depends_on|healthcheck):/ { print NR ": " $0 }' "$manifest"
