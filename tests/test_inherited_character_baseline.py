"""Capture the inherited API snapshot contract before introducing fantasy state."""

import json

from fastapi.testclient import TestClient

from app.main import app


def test_characteristics_snapshot_can_resume_and_swap_scores():
    with TestClient(app) as client:
        created = client.post("/api/character/new")
        assert created.status_code == 200

        rolled = client.post(
            "/api/character/roll-characteristics",
            json={"character": created.json()["character"], "gm_rolls": [5, 6, 7, 8, 9, 10]},
        )
        assert rolled.status_code == 200
        result = rolled.json()
        expected = {"STR": 5, "DEX": 6, "END": 7, "INT": 8, "EDU": 9, "SOC": 10}
        assert {stat: result["rolls"][stat]["raw_total"] for stat in expected} == expected

        saved = json.loads(json.dumps(result["character"]))
        assert {stat: saved["characteristics"][stat] for stat in expected} == expected
        resumed = client.post(
            "/api/character/swap-stats",
            json={"character": saved, "stat_a": "STR", "stat_b": "SOC"},
        )
        assert resumed.status_code == 200
        character = resumed.json()["character"]
        assert character["phase"] == "characteristics"
        assert character["age"] == 18
        expected.update(STR=10, SOC=5)
        assert {stat: character["characteristics"][stat] for stat in expected} == expected
