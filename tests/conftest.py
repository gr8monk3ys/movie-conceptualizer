"""Shared pytest configuration.

Mechanically enforces the test-ordering contract documented in CLAUDE.md:
``tests/test_jobs_admin.py`` must be the first suite to import
``movie_conceptualizer.api.*``, because several api modules freeze env
config into module constants at import time and that suite applies its env
via ``importlib.reload``. Alphabetical collection happens to satisfy this
today; this hook keeps it true under pytest-randomly, pytest-xdist's
per-file ordering, or explicit file arguments.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import pytest


def pytest_collection_modifyitems(session, config, items):
    def _order(item):
        return 0 if "test_jobs_admin" in str(getattr(item, "fspath", "")) else 1

    items.sort(key=_order)


def _sample(schema: dict[str, Any], root: dict[str, Any]) -> Any:
    """Build a value that satisfies a JSON schema."""
    if "$ref" in schema:
        return _sample(root["$defs"][schema["$ref"].split("/")[-1]], root)
    if "enum" in schema:
        return schema["enum"][0]
    if "anyOf" in schema:
        return _sample(schema["anyOf"][0], root)
    kind = schema["type"]
    if kind == "object":
        return {name: _sample(sub, root) for name, sub in schema["properties"].items()}
    if kind == "array":
        return [_sample(schema["items"], root)]
    return {"string": "text", "integer": 1, "number": 0.5, "boolean": True}[kind]


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch):
    """Start a local stand-in for the Anthropic and OpenAI APIs; yields the request bodies.

    No API key and no network are used.
    """
    requests: list[dict[str, Any]] = []

    class Handler(BaseHTTPRequestHandler):
        def _answer(self) -> None:
            body = json.loads(self.rfile.read(int(self.headers["content-length"])))
            requests.append(body)
            if "messages" in self.path.rsplit("/", 1)[-1]:
                schema = body["output_config"]["format"]["schema"]
                reply = {
                    "id": "msg_1",
                    "type": "message",
                    "role": "assistant",
                    "model": body["model"],
                    "content": [
                        # Current models think by default, so text is not the first block.
                        {"type": "thinking", "thinking": "", "signature": "sig"},
                        {"type": "text", "text": json.dumps(_sample(schema, schema))},
                    ],
                    "stop_reason": "end_turn",
                    "stop_sequence": None,
                    "usage": {"input_tokens": 1, "output_tokens": 1},
                }
            else:
                schema = body["response_format"]["json_schema"]["schema"]
                message = {"role": "assistant", "content": json.dumps(_sample(schema, schema))}
                reply = {
                    "id": "chat_1",
                    "object": "chat.completion",
                    "created": 0,
                    "model": body["model"],
                    "choices": [{"index": 0, "finish_reason": "stop", "message": message}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
                }
            data = json.dumps(reply).encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args: Any) -> None:
            pass

    Handler.do_POST = Handler._answer  # the name http.server looks for
    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    for name in ("MOVIECON_LLM_PROVIDER", "MOVIECON_LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    for name in ("MOVIECON_ANTHROPIC_MODEL", "MOVIECON_OPENAI_MODEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", base)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_BASE_URL", f"{base}/v1")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    yield requests
    server.shutdown()
    server.server_close()
