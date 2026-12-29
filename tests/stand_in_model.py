"""A model that is not one: it answers a coding tool with tool calls written in advance.

It speaks enough of the two protocols Claude Code and Kilo Code use to have
the real tool carry out a list of calls, with no account, no cost and the
same calls every time. What the tool answered to each call is kept.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class StandInModel:
    """An HTTP server that plays a list of tool calls, in order.

    Attributes:
        calls: The tool's name and arguments, for each call; None where the model says it is done, once,
            before going on when it is sent back to work.
        answers: What the tool sent back for each call, as text, in the same order.
        port: Where it listens.
    """

    def __init__(self, calls: list[tuple[str, dict] | None], host: str = "127.0.0.1") -> None:
        self.calls = calls
        self.answers: list[str] = []
        self._said: set[int] = set()
        model = self

        class Handler(BaseHTTPRequestHandler):
            """Answers one request."""

            def log_message(self, *_: object) -> None:
                """Say nothing."""

            def do_GET(self) -> None:
                """Answer a question about the service with an empty list."""
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"data": []}')

            def do_POST(self) -> None:
                """Take in the results so far and ask for the next call."""
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"{}")
                results = model.results(body.get("messages", []))
                if len(results) > len(model.answers):
                    model.answers[:] = results
                call = model.next_call(len(results)) if body.get("tools") else None
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                make = model.messages_events if "messages" in self.path else model.completion_events
                for event in make(call, len(results), body.get("model", "")):
                    kind = f"event: {event['type']}\n" if isinstance(event, dict) and "type" in event else ""
                    data = event if isinstance(event, str) else json.dumps(event)
                    self.wfile.write(f"{kind}data: {data}\n\n".encode())

        self._server = ThreadingHTTPServer((host, 0), Handler)
        self.port = self._server.server_address[1]
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def next_call(self, done: int) -> tuple[str, dict] | None:
        """Choose what to answer.

        Args:
            done: How many calls have been carried out.

        Returns:
            The next call, or None to end the turn.
        """
        position = seen = 0
        while position < len(self.calls) and (seen < done or self.calls[position] is None):
            if self.calls[position] is None:
                if seen == done and position not in self._said:
                    self._said.add(position)
                    return None
            else:
                seen += 1
            position += 1
        return self.calls[position] if position < len(self.calls) else None

    def close(self) -> None:
        """Stop listening."""
        self._server.shutdown()
        self._server.server_close()

    @staticmethod
    def results(messages: list[dict]) -> list[str]:
        """Read the results of the calls made so far.

        Args:
            messages: The conversation, in either protocol.

        Returns:
            One text per result.
        """
        found = []
        for message in messages:
            content = message.get("content")
            if message["role"] == "tool":
                found.append(content if isinstance(content, str) else json.dumps(content))
            elif message["role"] == "user" and isinstance(content, list):
                found += [c["content"] if isinstance(c.get("content"), str) else json.dumps(c.get("content"))
                          for c in content if c.get("type") == "tool_result"]
        return found

    @staticmethod
    def messages_events(call: tuple[str, dict] | None, number: int, model: str) -> list[dict]:
        """Build an answer in the Messages protocol.

        Args:
            call: The tool call to ask for, or None to end the turn.
            number: The call's position, for its identifier.
            model: The model the tool asked for.

        Returns:
            The events, in order.
        """
        block = {"type": "tool_use", "id": f"toolu_{number}", "name": call[0], "input": {}} if call else {"type": "text", "text": ""}
        delta = {"type": "input_json_delta", "partial_json": json.dumps(call[1])} if call else {"type": "text_delta", "text": "done"}
        start = {"id": "m", "type": "message", "role": "assistant", "model": model, "content": [], "stop_reason": None,
                 "usage": {"input_tokens": 1, "output_tokens": 1}}
        return [{"type": "message_start", "message": start},
                {"type": "content_block_start", "index": 0, "content_block": block},
                {"type": "content_block_delta", "index": 0, "delta": delta},
                {"type": "content_block_stop", "index": 0},
                {"type": "message_delta", "delta": {"stop_reason": "tool_use" if call else "end_turn"}, "usage": {"output_tokens": 1}},
                {"type": "message_stop"}]

    @staticmethod
    def completion_events(call: tuple[str, dict] | None, number: int, model: str) -> list[dict | str]:
        """Build an answer in the chat completions protocol.

        Args:
            call: The tool call to ask for, or None to end the turn.
            number: The call's position, for its identifier.
            model: The model the tool asked for.

        Returns:
            The events, in order.
        """
        delta: dict = {"role": "assistant"}
        if call:
            delta["tool_calls"] = [{"index": 0, "id": f"call_{number}", "type": "function",
                                    "function": {"name": call[0], "arguments": json.dumps(call[1])}}]
        else:
            delta["content"] = "done"
        base = {"id": "x", "object": "chat.completion.chunk", "model": model}
        return [{**base, "choices": [{"index": 0, "delta": delta, "finish_reason": None}]},
                {**base, "choices": [{"index": 0, "delta": {}, "finish_reason": "tool_calls" if call else "stop"}],
                 "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}, "[DONE]"]
