import pytest

from app import soc2 as api
from app.engine import soc2 as rules
from app.main import app
from tests.test_soc2_final_verification import JournalGame, journal_api


def barbarian_term(game, *, length=(), second="Survival"):
    game.train("Athletics", second)
    game.act("event", faces=(4, 4))
    game.act("acknowledge", faces=length)


def noble_term(game):
    game.train("Govern", "Liaison")
    game.act("event", faces=(6, 6))
    game.act("acknowledge")


def finish_traits(game, *, ranks=()):
    game.act("defer_traits")
    game.act("finalize", faces=ranks)


@pytest.mark.parametrize("generation,scores,rolls", [
    ("fixed", [5, 6, 7, 8, 9, 10], ()),
    ("rolled", [2, 3, 4, 5, 6, 12], (1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 6, 6)),
    ("points", [0, 0, 12, 10, 10, 10], ()),
])
def test_generation_methods_and_snapshot(journal_api, generation, scores, rolls):
    settings = {"generation": generation, "cap_three": True}
    game = JournalGame(*journal_api, options=settings)
    assert game.view["data_version"] == "human-5"
    if rolls:
        game.act("roll_stats", faces=rolls)
        assert [entry["dice"] for entry in game.state["log"]] == [list(rolls[i:i + 2]) for i in range(0, 12, 2)]
    if generation == "points":
        for invalid in ([0, 0, 12, 10, 10, 9], [-1, 1, 12, 10, 10, 10], [21, 21]):
            game.reject("assign", scores=invalid)
    game.act("assign", scores=list(reversed(scores)))
    assert list(game.state["characteristics"].values()) == list(reversed(scores))
    another = JournalGame(*journal_api, options={"generation": "rolled"})
    assert another.state["options"] != game.state["options"]
    game.resume()
    assert all(game.state["options"][key] == value for key, value in settings.items())


@pytest.mark.parametrize("profile", ["barbarian-1", "human-2", "human-3", "human-4"])
def test_old_exports_without_extended_settings(journal_api, profile):
    app.dependency_overrides[api.get_rules_version] = lambda: profile
    game = JournalGame(*journal_api)
    game.setup("Barbarian", "Melee")
    raw = game.client.get(game.url + "/export").json()
    raw["state"]["options"] = {"generation": "fixed", "cap_three": False}
    response = game.client.post("/api/soc2/import", json=raw)
    assert response.status_code == 201
    assert response.json()["state"]["options"] == rules.Options().model_dump()


def test_rolled_tables_keep_printed_rows_and_retry_ineligible_results(journal_api):
    game = JournalGame(*journal_api, options={"training": "roll", "cap_three": True})
    game.act("assign", scores=[5, 6, 8, 9, 7, 10])
    game.act("background", value="Peasantry: Animals")
    game.act("enter", value="Barbarian")
    assert game.state["skills"]["Animals"] == 1
    assert all(skill in game.state["skills"] for skill in ["Melee", "Survival", "Riding", "Archery", "Athletics"])
    game.reject("service", value="Survival")
    game.act("roll_service", faces=(1,))  # Animals is already 1.
    assert game.state["phase"] == "service"
    game.act("roll_service", faces=(6,))
    assert game.state["skills"]["Survival"] == 1
    game.reject("roll_training", value="Advanced Education")
    game.act("roll_training", value="Specialist", faces=(1,))  # Also Survival.
    assert game.state["skills"]["Survival"] == 2
    game.act("roll_training", value="Service", faces=(6,))
    assert game.state["picks"] == 1
    game.act("raise_stat", value="EDU")
    assert game.state["phase"] == "event"
    game.act("event", faces=(4, 4))
    game.act("acknowledge")
    game.act("continue")
    assert "Advanced Education" in game.view["actions"]["roll_training"]
    game.act("roll_training", value="Advanced Education", faces=(6,))
    assert game.state["skills"]["Religion"] == 1
    game.resume()


@pytest.mark.parametrize("mode,faces,years", [("fixed", (), 4), ("d6", (1,), 1), ("2d3", (1, 2), 3)])
def test_term_length_journal_and_term_four_aging(journal_api, mode, faces, years):
    game = JournalGame(*journal_api, options={"term_length": mode})
    game.setup("Barbarian", "Melee")
    for term in range(1, 5):
        if term > 1:
            game.act("continue")
        for _ in range(2 if term < 4 else 1):
            game.act("train", value="Athletics" if term > 1 else "Animals")
        game.act("event", faces=(4, 4))
        game.act("acknowledge", faces=faces)
        row = game.state["terms"][-1]
        assert (row["number"], row["career"], row["start_age"], row["end_age"]) == (
            term, "barbarian", 14 + (term - 1) * years, 14 + term * years,
        )
        assert bool(game.view["scene"]) == (term == 4)
    assert game.view["scene"]["kind"] == "aging"
    game.act("roll_step", faces=(6, 6))
    game.act("acknowledge")
    game.resume()


@pytest.mark.parametrize("penalty,second,third", [
    ("old", {"barbarian": 1, "noble": 1}, {"barbarian": 2, "noble": 0}),
    ("new", {"barbarian": 2, "noble": 0}, {"barbarian": 2, "noble": 0}),
    ("none", {"barbarian": 2, "noble": 1}, {"barbarian": 3, "noble": 1}),
])
def test_switching_penalties_and_return_to_career(journal_api, penalty, second, third):
    game = JournalGame(*journal_api, options={"switching": True, "switch_penalty": penalty})
    game.setup("Barbarian", "Melee", scores=(5, 6, 8, 7, 9, 10))
    barbarian_term(game)
    game.act("switch", value="Noble")
    assert game.view["career_balances"] == second
    game.act("switch_service", value="Govern")
    assert game.state["skills"]["Govern"] == 0
    assert "Leadership" not in game.state["skills"]
    noble_term(game)
    game.act("switch", value="Barbarian")
    assert game.view["career_balances"] == third
    assert game.state["phase"] == "train"    # Already knows every Barbarian Service skill.
    assert game.state["skills"]["Melee"] == 1 and game.state["picks"] == 2
    barbarian_term(game)
    game.act("switch", value="Shaman")
    assert game.state["picks"] == 1
    assert [term["career"] for term in game.state["terms"]] == ["barbarian", "noble", "barbarian"]
    game.resume()


def test_switching_is_disabled_by_default(journal_api):
    game = JournalGame(*journal_api)
    game.setup("Barbarian", "Melee")
    barbarian_term(game)
    game.reject("switch", value="Noble")


def test_retirement_uses_selected_career_tables(journal_api):
    game = JournalGame(*journal_api, options={"switching": True, "switch_penalty": "none"})
    game.setup("Barbarian", "Melee")
    barbarian_term(game)
    game.act("switch", value="Noble")
    game.act("switch_service", value="Govern")
    noble_term(game)
    game.act("retire")
    game.act("benefit_career", value="Noble")
    game.act("gold", faces=(6,))
    assert game.state["gold"] == 1000
    game.act("acknowledge")
    assert game.view["benefit_career"] == "barbarian"
    game.act("material", faces=(3,))
    assert game.state["characteristics"]["END"] == 8
    assert game.view["career_balances"] == {"barbarian": 1, "noble": 0}
    game.resume()


def test_final_rank_rolls_and_per_career_skill_promotions(journal_api):
    game = JournalGame(*journal_api, options={"switching": True, "switch_penalty": "none", "rank": True})
    game.setup("Barbarian", "Melee")
    barbarian_term(game)
    game.act("continue")
    barbarian_term(game)
    game.act("switch", value="Noble")
    game.act("switch_service", value="Govern")
    noble_term(game)
    game.act("continue")
    game.act("train", value="Govern")
    game.act("event", faces=(6, 6))
    game.act("acknowledge")
    game.act("roll_step", faces=(6, 6))
    game.act("acknowledge")
    assert not game.state["ranks"]
    game.act("retire")
    for career, skills in [("Barbarian", ("Animals", "Scout")), ("Noble", ("Deception", "Sneak"))]:
        game.act("benefit_career", value=career)
        for skill in skills:
            game.act("exchange", value=skill)
            game.act("acknowledge")
    game.act("gold", faces=(1,))
    game.act("acknowledge")
    finish_traits(game, ranks=(1, 1, 4, 4))
    assert game.state["ranks"] == {
        "barbarian": {"base": "Jarl", "modifier": -3, "promotions": 1, "title": "Warlord"},
        "noble": {"base": "Praetor", "modifier": 0, "promotions": 1, "title": "Legate"},
    }
    game.resume()


def test_single_rank_and_soc_outside_printed_table(journal_api):
    game = JournalGame(*journal_api, options={"rank": True, "generation": "points"})
    game.setup("Barbarian", "Melee", scores=(7, 7, 7, 10, 11, 0))
    barbarian_term(game)
    game.act("retire")
    for _ in range(2):
        game.act("gold", faces=(1,))
        game.act("acknowledge")
    finish_traits(game, ranks=(1, 1))
    assert game.state["ranks"]["barbarian"] == {
        "base": "Brave", "modifier": -3, "promotions": 0, "title": "Brave",
    }


@pytest.mark.parametrize("skip", [False, True])
def test_campaign_packages_before_finalization(journal_api, skip):
    game = JournalGame(*journal_api, options={"campaign_packages": True})
    game.setup("Barbarian", "Melee")
    barbarian_term(game)
    game.act("retire")
    for _ in range(2):
        game.act("gold", faces=(1,))
        game.act("acknowledge")
    assert game.view["campaign_packages"] == {
        "Exploration": ["Scout", "Craft", "Riding", "Natural Philosophy", "Survival"],
        "Military": ["Leadership", "Artillery", "Melee", "Archery"],
        "Seafaring": ["Watercraft", "Artillery", "Craft", "Scout", "Healing"],
        "Trading": ["Govern", "Liaison", "Carousing", "Streetwise", "Steward"],
        "Criminal": ["Streetwise", "Sneak", "Govern", "Scout", "Deception"],
    }
    game.act("campaign_package", value="Exploration")
    if skip:
        game.act("skip_campaign")
        assert game.state["campaign_skill"] is None
    else:
        game.reject("campaign_skill", value="Survival")
        assert game.state["skills"]["Riding"] == 0
        game.act("campaign_skill", value="Riding")
        assert game.state["skills"]["Riding"] == 1
        assert game.state["campaign_skill"] == "Riding"
    assert game.state["phase"] == "traits"
    game.reject("campaign_package", value="Military")
    game.resume()


def test_empty_old_career_pool_still_charges_one_switch_benefit(journal_api):
    game = JournalGame(*journal_api, options={"switching": True, "switch_penalty": "old"})
    game.setup("Barbarian", "Melee")
    barbarian_term(game)
    game.act("switch", value="Noble")
    game.act("switch_service", value="Govern")
    game.train("Govern", "Liaison")
    game.act("event", faces=(1, 2))  # Invaded
    game.act("resolve", value="Leadership")
    game.act("roll_step", faces=(1, 1))
    game.act("acknowledge")
    assert game.view["career_balances"] == {"barbarian": 1, "noble": 0}
    game.act("switch", value="Barbarian")
    assert game.view["career_balances"] == {"barbarian": 1, "noble": 0}
    assert game.state["ledger"][-1]["reason"] == "Career switch cost (old career had no benefits left)"
    game.resume()


def test_equipment_uses_career_pool_and_keeps_one_purchase_limit(journal_api):
    game = JournalGame(*journal_api, options={"switching": True, "switch_penalty": "none"})
    game.setup("Barbarian", "Melee")
    barbarian_term(game)
    game.act("switch", value="Noble")
    game.act("switch_service", value="Govern")
    noble_term(game)
    game.act("retire")
    game.act("benefit_career", value="Noble")
    game.act("package")
    assert game.state["gold"] == 81
    game.act("acknowledge")
    assert game.view["benefit_career"] == "barbarian"
    game.reject("package")
