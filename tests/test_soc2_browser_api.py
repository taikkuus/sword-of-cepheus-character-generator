"""Stateless transport uses the same validated Fantasy Lifepath journals."""
from uuid import uuid4

from fastapi.testclient import TestClient

from app import soc2, soc2_browser
from app.fantasy import app
from app.fantasy_meta import VERSION


PREFIX = "/api/soc2/local"


def command(kind, revision, **fields):
    return {"action_id": str(uuid4()), "revision": revision, "action": {"kind": kind, **fields}}


def start(client):
    response = client.post(PREFIX + "/characters", json={
        "name": "Browser Centaur", "species": "centaur", "options": {"generation": "rolled"},
    })
    assert response.status_code == 201
    assert response.headers["cache-control"] == "no-store"
    return response.json()["save"]


def act(client, save, action):
    return client.post(PREFIX + "/actions", json={"save": save, "command": action})


def test_stateless_retry_revision_and_replay(tmp_path, monkeypatch):
    location = tmp_path / "never-created"
    monkeypatch.setenv("SOC2_SAVE_DIR", str(location))
    with TestClient(app) as client:
        original = start(client)
        roll = command("roll_species", 0)
        first = act(client, original, roll)
        assert first.status_code == 200, first.text
        assert act(client, original, roll).json() == first.json()
        progressed = first.json()["save"]
        assert len(progressed["journal"][0]["dice"]) == 2
        assert act(client, progressed, roll).json() == first.json()
        assert act(client, progressed, command("roll_stats", 0)).status_code == 409
        assert act(client, progressed, {**roll, "action": {"kind": "roll_stats"}}).status_code == 409
        assert act(client, progressed, command("roll_stats", 1)).json()["save"]["revision"] == 2
        forged = {**progressed, "state": {**progressed["state"], "gold": 99}}
        assert client.post(PREFIX + "/resume", json=forged).status_code == 422
        assert act(client, forged, command("roll_stats", 1)).status_code == 422
    with TestClient(app) as client:
        resumed = client.post(PREFIX + "/resume", json=progressed)
        assert resumed.status_code == 200 and resumed.json()["save"] == progressed
        copied = client.post(PREFIX + "/import", json=progressed).json()["save"]
        assert copied["id"] != progressed["id"]
        assert copied == {**progressed, "id": copied["id"]}
    assert not location.exists()


def test_version_one_save_can_resume_and_import():
    save = soc2.Save(id=str(uuid4()), schema_version=1, revision=0, journal=[],
                     state=soc2.engine.begin("Historical", soc2.engine.Options()))
    document = save.model_dump(mode="json", exclude_unset=True)
    document["ruleset"] = save.ruleset
    with TestClient(app) as client:
        response = client.post(PREFIX + "/resume", json=document)
        assert response.status_code == 200, response.text
        migrated = response.json()["save"]
        assert migrated["id"] == save.id
        assert migrated["schema_version"] == 2 and migrated["data_version"] == "barbarian-1"
        assert migrated["origin_name"] == "Historical"
        imported = client.post(PREFIX + "/import", json=document)
        assert imported.status_code == 201


def test_production_routes_and_body_limit():
    with TestClient(app, follow_redirects=False) as client:
        assert client.get("/").headers["location"] == "/soc2"
        assert client.get("/healthz").json() == {"status": "ok"}
        page = client.get("/soc2")
        assert page.status_code == 200 and "Fantasy Lifepath" in page.text
        assert "Migrate older saves" not in page.text
        assert client.get("/soc2/settings").status_code == 200
        for path in ("/docs", "/openapi.json", "/api/species", "/api/ai-narrative", "/static/js/app.js",
                     f"/api/soc2/characters/{uuid4()}/export"):
            assert client.get(path).status_code == 404
        assert client.post("/api/soc2/characters", json={"name": "Legacy"}).status_code == 404
        json_type = {"Content-Type": "application/json"}
        assert client.post(PREFIX + "/resume", content=b"x" * (soc2_browser.MAX_REQUEST + 1),
                           headers=json_type).status_code == 413
        assert client.post(PREFIX + "/resume", content=b"[[[", headers=json_type).status_code == 422
        assert client.post(PREFIX + "/resume", content=b"{}", headers={"Content-Type": "text/plain"}).status_code == 415
        assert client.post(PREFIX + "/actions", json={"save": [], "command": {}}).status_code == 422


def test_release_metadata_notices_and_security_headers():
    with TestClient(app) as client:
        assert app.version == VERSION
        page = client.get("/soc2")
        assert f"v{VERSION}" in page.text
        assert "script-src 'self'" in page.headers["content-security-policy"]
        assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
        assert page.headers["x-content-type-options"] == "nosniff"
        assert page.headers["referrer-policy"] == "no-referrer"
        assert client.get("/static/fantasy-lifepath.png").headers["content-type"] == "image/png"
        assert client.get("/soc2/notices/software").text.startswith("MIT License")
        assert "Stellagama Publishing" in client.get("/soc2/notices/ogl").text
        assert "CC BY 4.0" in client.get("/soc2/notices/rules").text
        assert client.get("/soc2/notices/unknown").status_code == 404
        assert client.get("/not-a-page", headers={"accept": "text/html"}).status_code == 404
        assert client.get("/not-a-page", headers={"accept": "text/html"}).text.find("Fantasy Lifepath") >= 0
        rejected = client.post(PREFIX + "/resume", json={})
        assert rejected.status_code == 422
        assert rejected.headers["cache-control"] == "no-store"
        preflight = client.options(PREFIX + "/resume", headers={
            "origin": "https://example.com", "access-control-request-method": "POST",
        })
        assert "access-control-allow-origin" not in preflight.headers
