"""Acceptance refinements derive presentation from verified mechanics."""
import pytest

from tests.test_soc2_final_verification import JournalGame, journal_api


def test_shaman_preview_odds_and_actual_avoidance(journal_api):
    game = JournalGame(*journal_api)
    game.setup("Shaman", "Sorcery", scores=(5, 6, 9, 8, 7, 10))
    game.train("Sorcery", "Healing")
    game.act("event", faces=(6, 6))
    game.act("acknowledge")
    game.act("continue")
    game.train("Sorcery", "Animals")
    game.act("event", faces=(2, 3))  # Demons
    previews = game.view["scene"]["choice_details"]
    assert "2d6 (skill level only) · Success chance 41.7%" in previews["Religion"][0]["text"]
    assert "2d6 + 3 (skill level only) · Success chance 83.3%" in previews["Sorcery"][0]["text"]
    assert previews["Sorcery"][0]["children"][0]["children"] == [{"text": "Avoid injury."}]
    game.act("resolve", value="Sorcery")
    assert "83.3%" in game.view["scene"]["step"][1]
    game.act("roll_step", faces=(2, 3))
    assert game.view["actions"] == {"acknowledge": []}
    last = game.state["log"][-1]
    assert last["dice"] == [2, 3] and last["total"] == 8
    assert game.view["history_details"][str(last["id"])] == {"avoidance": "injury"}
    game.resume()
    assert game.view["history_details"][str(last["id"])] == {"avoidance": "injury"}


@pytest.mark.parametrize("loses_duel", [False, True])
def test_transitions_come_from_replay_and_leave_data_intact(journal_api, loses_duel):
    game = JournalGame(*journal_api)
    game.setup("Noble", "Melee")
    game.act("raise_stat", value="END")
    game.act("train", value="Govern")
    game.act("event", faces=(2, 3))
    if loses_duel:
        game.act("resolve", value="Accept")
        game.act("roll_step", faces=(1, 1))
        game.act("roll_step", faces=(4, 4))  # Effect -1, selectable loss
        game.act("resolve", value="STR")
        game.act("resolve", value="Battle")
    else:
        game.act("resolve", value="Refuse")
    changes = list(game.view["history_details"].values())
    assert any((row.get("key"), row.get("before"), row.get("after")) == ("END", 7, 8) for row in changes)
    assert any((row.get("key"), row.get("before"), row.get("after")) == ("SOC", 10, 9) for row in changes)
    if loses_duel:
        assert any((row.get("key"), row.get("before"), row.get("after")) == ("STR", 5, 3) for row in changes)
    backup = game.client.get(game.url + "/export").json()
    assert "history_details" not in backup and backup["state"] == game.state
    game.resume()


def test_allowance_annotations_use_one_slot_without_changing_value(journal_api):
    game = JournalGame(*journal_api)
    game.setup("Noble", "Melee")
    game.train("Govern", "Riding")
    game.act("event", faces=(6, 6))
    game.act("acknowledge")
    game.act("retire")
    game.act("material", faces=(3,))
    allowance = game.state["assets"][-1]
    assert allowance["label"] == "Steed budget (GP)" and allowance["count"] == 150
    assert game.view["annotation_slots"][str(allowance["id"])] == 1
    game.reject("annotate", asset_id=allowance["id"], slot=2, value="Other")
    game.act("annotate", asset_id=allowance["id"], slot=1, value="Stardust", description="For a gray steed")
    game.resume()
    assert game.state["assets"][-1]["count"] == 150
    assert game.state["assets"][-1]["notes"]["1"]["name"] == "Stardust"


def test_wager_shows_check_and_possible_payout_before_commitment(journal_api):
    game = JournalGame(*journal_api)
    game.setup("Rogue", "Streetwise")
    game.train("Sneak", "Deception")
    game.act("event", faces=(4, 5))
    wager = game.view["scene"]["choice_details"]["Wager 2 benefit(s)"][0]
    assert "2d6 + 1 · Success chance 58.3%" in wager["text"]
    assert wager["children"] == [
        {"text": "Success · Keep the stake and gain 1 more."},
        {"text": "Failure · Lose the stake."},
    ]
