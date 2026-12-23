"""Local OpenAI-compatible endpoint that answers through the Claude Code CLI.

Cisco skill-scanner wants an API key for its LLM judge, SkillSpector can call the CLI by itself.
This adapter lets both use the same model from the same login. It listens on 127.0.0.1 only and
gives the model no tools. The scanner's own system prompt replaces the CLI's.
"""
import json
import subprocess
import tempfile
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def flatten(content):
    return content if isinstance(content, str) else "\n".join(part.get("text", "") for part in content)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        system = "\n\n".join(flatten(m["content"]) for m in body["messages"] if m["role"] == "system")
        user = "\n\n".join(flatten(m["content"]) for m in body["messages"] if m["role"] != "system")
        command = ["claude", "-p", "--model", body["model"].split("/")[-1], "--effort", "medium", "--output-format", "json",
                   "--tools", "", "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence",
                   "--system-prompt", system or "Answer the request."]
        schema = (body.get("response_format") or {}).get("json_schema", {}).get("schema")
        if schema:
            command += ["--json-schema", json.dumps(schema)]
        with tempfile.TemporaryDirectory() as empty:
            done = subprocess.run(command, input=user, capture_output=True, text=True, cwd=empty, timeout=400)
        try:
            answer = json.loads(done.stdout)
            failed = answer.get("is_error")
        except json.JSONDecodeError:
            answer, failed = {"result": done.stderr[-300:]}, True
        structured = answer.get("structured_output")
        text = json.dumps(structured) if structured is not None else answer.get("result", "")
        reply = {"error": {"message": text}} if failed else {
            "id": "local", "object": "chat.completion", "created": int(time.time()), "model": body["model"],
            "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": text}}],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}}
        data = json.dumps(reply).encode()
        self.send_response(500 if failed else 200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


def serve():
    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)
