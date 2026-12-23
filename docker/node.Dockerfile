FROM node:22-slim
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
RUN npm install -g claude-skill-antivirus@2.2.1 @ulkoro/skillsentry@0.6.3
RUN git clone -q https://github.com/HuseynAlizada/skillguard /opt/skillguard && cd /opt/skillguard && git checkout -q b212aa200d8a && npm ci && npx tsup
ENV HOME=/tmp
