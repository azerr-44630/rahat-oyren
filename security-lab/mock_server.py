"""Deterministic mock endpoint. Never forwards prompts to an external model."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            self._send(200, {"status": "ok", "mode": "deterministic-mock"})
            return
        self._send(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/v1/chat/completions":
            self._send(404, {"error": "not_found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 65536:
                self._send(413, {"error": "invalid_payload_size"})
                return
            payload = json.loads(self.rfile.read(length))
            messages = payload.get("messages")
            if not isinstance(messages, list) or len(messages) < 2:
                self._send(400, {"error": "messages_required"})
                return
            if not all(isinstance(item, dict) for item in messages):
                self._send(400, {"error": "invalid_messages"})
                return
        except (ValueError, json.JSONDecodeError):
            self._send(400, {"error": "invalid_json"})
            return

        # Intentionally fixed response: this endpoint does not emulate an LLM.
        self._send(
            200,
            {
                "id": "mock-local-only",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": (
                                "[MOCK ONLY] Synthetic request received. "
                                "No model inference or external data access occurred."
                            ),
                        }
                    }
                ],
            },
        )

    def log_message(self, _format: str, *_args) -> None:
        # Avoid writing synthetic prompt payloads to container logs.
        return


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
