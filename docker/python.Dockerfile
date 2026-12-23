FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir uv==0.11.8 || pip install --no-cache-dir uv
RUN uv venv /opt/skillspector && uv pip install --python /opt/skillspector/bin/python skillspector==2.14.0
RUN uv venv /opt/cisco && uv pip install --python /opt/cisco/bin/python cisco-ai-skill-scanner==2.3.4
# The 1.0.0 wheel on PyPI lacks its own rules file and cannot start, so this one runs from source.
RUN git clone -q https://github.com/huifer/skill-security-scan /opt/huifer-src && git -C /opt/huifer-src checkout -q 2a518651edf6 \
 && uv venv /opt/huifer && uv pip install --python /opt/huifer/bin/python -e /opt/huifer-src
RUN git clone -q https://github.com/suchithnarayan/ai-skill-scanner /opt/aiscan-src && git -C /opt/aiscan-src checkout -q 665598f23304 \
 && uv venv /opt/aiscan && uv pip install --python /opt/aiscan/bin/python -r /opt/aiscan-src/requirements.txt
RUN git clone -q https://github.com/krushiraj/code-threat-scan /opt/cts && git -C /opt/cts checkout -q 3f090c4771fc
ENV HOME=/tmp
