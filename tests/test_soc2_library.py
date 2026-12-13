"""Save lookup and deletion stay inside the local fantasy save directory."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest

from tests.test_soc2 import make_v1_save
from tests.test_soc2_final_verification import JournalGame, journal_api


def delete(client, key, revision=0, confirm=True):
    return client.request("DELETE", f"/api/soc2/characters/{key}",
                          json={"revision": revision, "confirm": confirm})


def lookup(client, *keys):
    response = client.post("/api/soc2/characters/lookup", json={"ids": list(keys)})
    assert response.status_code == 200
    return response.json()


def test_lookup_only_returns_requested_saves_and_metadata(journal_api):
    client, _ = journal_api
    old = JournalGame(*journal_api)
    done = JournalGame(*journal_api)
    done.setup("Noble", "Melee")
    done.train("Riding", "Govern")
    done.act("event", faces=(6, 6))
    done.act("acknowledge")
    done.act("retire")
    for _ in range(2):
        done.act("gold", faces=(1,))
        done.act("acknowledge")
    done.act("trait", value="Armor Piercing")
    done.act("finalize")
    missing = str(uuid4())
    assert lookup(client, done.view["id"], done.view["id"], missing) == [
        {
            "id": done.view["id"], "revision": done.view["revision"], "name": done.state["name"],
            "career": "Noble", "age": 18, "status": "completed",
        },
        {"id": missing, "status": "missing"},
    ]
    assert lookup(client, old.view["id"])[0]["status"] == "in_progress"
    for invalid in ["../visitors", "not-a-uuid"]:
        assert client.post("/api/soc2/characters/lookup", json={"ids": [invalid]}).status_code == 422
    assert client.post("/api/soc2/characters/lookup", json={"ids": [missing] * 101}).status_code == 422


@pytest.mark.parametrize("body", [{}, {"revision": 0}, {"revision": 0, "confirm": False},
                                  {"revision": 0, "confirm": "true"}, {"revision": 0, "confirm": 1},
                                  {"revision": -1, "confirm": True}, {"revision": "0", "confirm": True}])
def test_delete_requires_explicit_confirmation_and_valid_revision(journal_api, body):
    client, _ = journal_api
    game = JournalGame(*journal_api)
    assert client.request("DELETE", game.url, json=body).status_code == 422
    assert client.get(game.url).status_code == 200


def test_delete_rejects_stale_revision_and_removes_only_target(journal_api):
    client, _ = journal_api
    game = JournalGame(*journal_api)
    other = JournalGame(*journal_api)
    key = game.view["id"]
    game.act("rename", value="Renamed")
    assert delete(client, key).status_code == 409
    assert lookup(client, key)[0]["name"] == "Renamed"
    exported = client.get(game.url + "/export").json()
    assert delete(client, key, revision=1).status_code == 204
    for url in (game.url, game.url + "/export"):
        assert client.get(url).status_code == 404
    assert client.post(game.url + "/actions", json=game.message("rename", value="Ghost")).status_code == 404
    assert delete(client, key, revision=1).status_code == 404
    assert lookup(client, key) == [{"id": key, "status": "missing"}]
    assert client.get(other.url).json() == other.view
    restored = client.post("/api/soc2/import", json=exported)
    assert restored.status_code == 201
    assert restored.json()["id"] != key
    assert restored.json()["state"] == game.state


def test_delete_legacy_save_after_read_only_lookup(journal_api, tmp_path):
    client, _ = journal_api
    old = make_v1_save(tmp_path, [4, 4])
    saved = tmp_path / f'{old["id"]}.json'
    contents = saved.read_bytes()
    assert lookup(client, old["id"]) == [{
        "id": old["id"], "revision": 7, "name": "Old character",
        "career": "Barbarian", "age": 18, "status": "in_progress",
    }]
    assert saved.read_bytes() == contents
    assert delete(client, old["id"], revision=7).status_code == 204
    assert not saved.exists()


def test_delete_rejects_foreign_and_mismatched_files(journal_api, tmp_path):
    client, _ = journal_api
    game = JournalGame(*journal_api)
    target = tmp_path / f'{game.view["id"]}.json'
    key = str(uuid4())
    wrong_name = tmp_path / f"{key}.json"
    wrong_name.write_bytes(target.read_bytes())
    link_key = str(uuid4())
    link = tmp_path / f"{link_key}.json"
    link.symlink_to(target)
    foreign_key = str(uuid4())
    foreign = tmp_path / f"{foreign_key}.json"
    foreign.write_text('{"ruleset": "traveller", "data": {}}')
    for invalid in [key, link_key, foreign_key]:
        assert lookup(client, invalid) == [{"id": invalid, "status": "unavailable"}]
        assert delete(client, invalid).status_code == 409
    assert all(path.exists() for path in [target, wrong_name, link, foreign])
    assert client.get(game.url).status_code == 200
    assert delete(client, "not-a-uuid").status_code == 422
    assert client.get("/soc2").status_code == 200


def test_action_and_delete_share_a_lock(journal_api):
    client, _ = journal_api
    game = JournalGame(*journal_api)
    barrier = Barrier(2)

    def rename():
        barrier.wait(timeout=5)
        return client.post(game.url + "/actions", json=game.message("rename", value="Updated"))

    def remove():
        barrier.wait(timeout=5)
        return delete(client, game.view["id"])

    with ThreadPoolExecutor(max_workers=2) as pool:
        action_request = pool.submit(rename)
        delete_request = pool.submit(remove)
        status = action_request.result().status_code, delete_request.result().status_code
    assert status in [(200, 409), (404, 204)]
    remaining = client.get(game.url)
    if status == (200, 409):
        assert remaining.json()["state"]["name"] == "Updated"
    else:
        assert remaining.status_code == 404
