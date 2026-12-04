"""Pipe this file to Python inside a read-only standalone image with networking disabled."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4


def request(path, payload=None):
    url = "http://127.0.0.1:8000" + path
    if payload is not None:
        url = Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    try:
        with urlopen(url, timeout=2) as response:
            return response.status, response.read()
    except HTTPError as error:
        return error.code, error.read()


assert os.getuid() == 10001
assert not any(importlib.util.find_spec(module)
               for module in ("anthropic", "reportlab", "opentelemetry", "pip", "ensurepip"))
assert all((Path("/code") / name).is_file() for name in ("LICENSE", "licenses/OGL-1.0a.txt", "licenses/RULES-CONTENT.md"))
assert {path.name for path in Path("/code/app/data").iterdir()} == {"soc2"}
for name in ("main.py", "engine/lifepath.py", "static/js/app.js", "templates/index.html"):
    assert not (Path("/code/app") / name).exists()
assert not any(path.suffix.lower() == ".pdf" or path.name in {"references", "attachments", "saves"}
               for path in Path("/code").rglob("*"))

def start():
    return subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.fantasy:app", "--host", "127.0.0.1", "--port", "8000",
         "--no-access-log", "--log-level", "error"],
    )


def ready():
    for _ in range(60):
        try:
            assert request("/healthz") == (200, b'{"status":"ok"}')
            return
        except OSError:
            time.sleep(0.1)
    raise AssertionError("Standalone server did not become ready")


server = start()
try:
    ready()
    version = Path("/code/app/FANTASY_VERSION").read_text().strip()
    status, home = request("/")
    assert status == 200 and b"Fantasy Lifepath" in home and f"v{version}".encode() in home
    assert request("/soc2/about")[0] == 200
    assert b"IndexedDB" in request("/soc2/help")[1]
    assert request("/soc2/notices/software")[1].startswith(b"MIT License")
    assert b"Stellagama Publishing" in request("/soc2/notices/ogl")[1]
    assert b"CC BY 4.0" in request("/soc2/notices/rules")[1]
    assert request("/soc2/settings")[0] == 200
    for path in ("/static/fantasy-lifepath.png", "/static/js/soc2-storage.js", "/static/js/soc2.js", "/static/css/soc2.css"):
        assert request(path)[0] == 200
    for path in ("/api/species", "/static/js/app.js", f"/api/soc2/characters/{uuid4()}/export"):
        assert request(path)[0] == 404
    status, data = request("/api/soc2/local/characters", {"name": "Offline Centaur", "species": "centaur"})
    assert status == 201
    original = json.loads(data)["save"]
    command = {"action_id": str(uuid4()), "revision": 0, "action": {"kind": "roll_species"}}
    status, data = request("/api/soc2/local/actions", {"save": original, "command": command})
    assert status == 200
    latest = json.loads(data)["save"]
    assert latest["revision"] == 1 and len(latest["journal"][0]["dice"]) == 2
    assert not Path("/code/data").exists()
    server.terminate()
    server.wait(timeout=10)
    server = start()
    ready()
    status, data = request("/api/soc2/local/resume", latest)
    assert status == 200 and json.loads(data)["save"] == latest
    assert not Path("/code/data").exists()
    print("Standalone route isolation, non-root live rules, read-only restart and no save files passed.")
finally:
    server.terminate()
    server.wait(timeout=10)
