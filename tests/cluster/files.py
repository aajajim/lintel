"""Stores a file through the application and reads it back. Run in the cluster, in its image."""

import json
import os
import urllib.request

content = b"%PDF-1.7 kept"


def ask(path: str, data: bytes | None = None) -> bytes:
    given = {"Authorization": f"Bearer {os.environ['API_TOKEN']}"}
    asked = urllib.request.Request(f"http://corner-shop:8000/api/files{path}", data, given)
    with urllib.request.urlopen(asked, timeout=20) as answer:
        return answer.read()


stored = json.loads(ask("?name=kept.pdf", content))
assert ask(f"/{stored['id']}/content") == content
print("a file was stored and read back")
