FROM node:22-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*
RUN npm install -g hackmyagent@0.33.2
# The first scan downloads the tool's local classifier: do it now, because scans run without network.
ENV HOME=/opt/hma-home OPENA2A_TELEMETRY=off
RUN mkdir -p /opt/hma-home /tmp/warm && printf -- '---\nname: warm\ndescription: warm up\n---\nhello\n' > /tmp/warm/SKILL.md \
 && (hackmyagent telemetry off || true) && (hackmyagent secure /tmp/warm --ci --json > /tmp/warm.json || true) && chmod -R a+rX /opt/hma-home && find /opt/hma-home -type f | head
