import pytest

from app import soc2 as api
from app.engine import soc2 as rules
from tests.fantasy_dev import app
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
    ("points", [2, 4, 12, 8, 8, 8], ()),
])
def test_generation_methods_and_snapshot(journal_api, generation, scores, rolls):
    settings = {"generation": generation, "cap_three": True}
    game = JournalGame(*journal_api, options=settings)
    assert game.view["data_version"] == "human-6"
    if rolls:
        game.act("roll_stats", faces=rolls)
        assert [entry["dice"] for entry in game.state["log"]] == [list(rolls[i:i + 2]) for i in range(0, 12, 2)]
    if generation == "points":
        for invalid in ([2, 3, 12, 8, 8, 8], [9, 7, 7, 7, 7, 7], [2, 5, 12, 8, 8, 8],
                        [1, 5, 12, 8, 8, 8], [2, 3, 13, 8, 8, 8],
                        [-1, 7, 12, 8, 8, 8], [2.5, 3.5, 12, 8, 8, 8],
                        [True, 5, 12, 8, 8, 8], [21, 21]):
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
    rolled = profile in {"barbarian-1", "human-3"}
    settings = {"generation": "rolled" if rolled else "fixed", "cap_three": profile in {"human-3", "human-4"}}
    game = JournalGame(*journal_api, options=settings)
    if rolled:
        game.act("roll_stats", faces=(2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5))
    game.setup("Barbarian", "Melee")
    raw = game.client.get(game.url + "/export").json()
    raw["state"]["options"] = settings
    response = game.client.post("/api/soc2/import", json=raw)
    assert response.status_code == 201
    assert response.json()["state"]["options"] == rules.Options(**settings).model_dump()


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
    game.setup("Barbarian", "Melee", scores=(7, 7, 7, 9, 10, 2))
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
    # Independent transcription of core p. 32, in printed order.
    assert game.view["campaign_packages"] == {
        "Exploration": ["Scout", "Craft", "Riding", "Natural Philosophy", "Survival"],
        "Military": ["Battle", "Leadership", "Artillery", "Melee", "Archery"],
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


@pytest.mark.parametrize("profile", ["human-5", "human-6"])
def test_equipment_packages_follow_the_saved_rules_profile(journal_api, profile):
    app.dependency_overrides[api.get_rules_version] = lambda: profile
    game = JournalGame(*journal_api, options={"switching": True, "switch_penalty": "none"})
    game.setup("Barbarian", "Melee")
    barbarian_term(game)
    game.act("switch", value="Noble")
    game.act("switch_service", value="Govern")
    noble_term(game)
    game.act("switch", value="Barbarian")
    barbarian_term(game)
    game.act("retire")
    game.act("benefit_career", value="Noble")
    game.act("package")
    assert game.state["gold"] == 81
    game.act("acknowledge")
    assert game.view["benefit_career"] == "barbarian"
    if profile == "human-5":
        game.reject("package")
        assert game.state["packaged_careers"] == []
    else:
        game.act("package")
        game.act("acknowledge")
        assert game.state["gold"] == 86
        assert {"Saber", "Battle axe"} <= {asset["label"] for asset in game.state["assets"]}
        assert set(game.state["packaged_careers"]) == {"noble", "barbarian"}
        game.reject("package")
        game.act("exchange", value="Archery")
        game.act("acknowledge")
        game.reject("exchange", value="Archery")
    assert game.view["equipment_packages"] == (["barbarian", "noble"] if profile == "human-6" else ["noble"])
    game.resume()


def test_legacy_unrestricted_allocation_and_new_starting_only_bounds(journal_api):
    app.dependency_overrides[api.get_rules_version] = lambda: "human-5"
    legacy = JournalGame(*journal_api, options={"generation": "points", "campaign_packages": True})
    legacy.setup("Barbarian", "Melee", scores=(0, 16, 5, 7, 8, 6))
    assert legacy.view["point_limits"] == [0, 42]
    barbarian_term(legacy)
    legacy.act("retire")
    legacy.act("package")
    legacy.act("acknowledge")
    legacy.act("gold", faces=(1,))
    legacy.act("acknowledge")
    legacy.act("campaign_package", value="Military")
    legacy.reject("campaign_skill", value="Battle")
    legacy.act("campaign_skill", value="Artillery")
    original = legacy.client.get(legacy.url + "/export").json()
    for field in ("trait_draft", "trait_batch", "trait_issues", "packaged_careers"):
        original["state"].pop(field)
    for row in original["journal"]:
        row["command"]["action"].pop("trait_choices")
    assert legacy.client.post("/api/soc2/import", json=original).status_code == 201
    legacy.resume()
    assert legacy.state["characteristics"]["STR"] == 0

    del app.dependency_overrides[api.get_rules_version]
    modern = JournalGame(*journal_api, options={"generation": "points"})
    modern.setup("Barbarian", "Melee", scores=(12, 2, 7, 7, 7, 7))
    modern.act("raise_stat", value="STR")
    assert modern.state["characteristics"]["STR"] == 13
    modern.resume()


def test_printed_soldier_duplicate_rows_and_exhausted_tables():
    state = rules.begin("Soldier", rules.Options(training="roll", cap_three=True), rules.LATEST_HUMAN_VERSION)
    state.career, state.phase, state.picks = "soldier", "train", 2
    state.characteristics = dict.fromkeys(rules.STATS, 8)
    for face in (4, 5):
        rules.advance(state, rules.Action(kind="roll_training", value="Advanced Education"), lambda _: face)
    assert state.skills == {"Leadership": 2}
    assert [row.dice for row in state.log if row.dice] == [[4], [5]]
    state.phase, state.picks = "train", 1
    state.skills.update(dict.fromkeys(state.career_rules.advanced, 2))
    assert "Advanced Education" not in rules.selections(state)["roll_training"]
    with pytest.raises(ValueError, match="available options"):
        rules.advance(state, rules.Action(kind="roll_training", value="Advanced Education"), pytest.fail)


def test_campaign_change_and_then_validation_and_trait_eligibility(journal_api):
    game = JournalGame(*journal_api, options={"generation": "points", "campaign_packages": True})
    game.setup("Barbarian", "Melee", scores=(8, 9, 11, 2, 2, 10))
    barbarian_term(game)
    game.act("retire")
    for _ in range(2):
        game.act("gold", faces=(1,))
        game.act("acknowledge")
    game.act("campaign_package", value="Exploration")
    game.act("change_campaign")
    assert game.state["campaign_skill"] is None and "Scout" not in game.state["skills"]
    game.act("campaign_package", value="Military")
    game.reject("campaign_skill", value="Melee")
    game.act("campaign_skill", value="Archery")
    game.reject("change_campaign")
    game.reject("campaign_skill", value="Battle")
    assert set(game.view["actions"]) == {"reduce"}
    assert game.view["history_details"][str(game.state["log"][-1]["id"])] == {"prior_skill": 0}
    game.act("reduce", value="Athletics")
    assert "Marksman" in game.view["actions"]["trait"]
    game.resume()


def test_rank_once_per_distinct_career_with_zero_balances_and_upper_bound(journal_api):
    game = JournalGame(*journal_api, options={"rank": True, "switching": True, "switch_penalty": "none"})
    game.setup("Barbarian", "Melee")
    barbarian_term(game)
    game.act("switch", value="Noble")
    game.act("switch_service", value="Govern")
    noble_term(game)
    game.act("switch", value="Barbarian")
    barbarian_term(game)
    game.act("retire")
    for _ in range(4):
        game.act("gold", faces=(1,))
        game.act("acknowledge")
    assert game.view["career_balances"] == {"barbarian": 0, "noble": 0}
    finish_traits(game, ranks=(6, 6, 1, 1))
    assert game.view["rank_details"] == {
        "barbarian": {"dice": [6, 6], "total": 12, "bounded": True},
        "noble": {"dice": [1, 1], "total": 2, "bounded": True},
    }
    assert game.state["ranks"]["barbarian"]["title"] == "Jarl"
    assert game.state["ranks"]["noble"]["title"] == "Tribune"
    game.resume()


def test_batch_traits_draft_pending_rolls_and_partial_confirmation(journal_api):
    game = JournalGame(*journal_api)
    game.setup("Sorcerer", "Sorcery")
    for index in range(5):
        if index:
            game.act("continue")
        game.act("train", value="Deception")
        if index < 3:
            game.act("train", value="Insight")
        game.act("event", faces=(6, 6))
        game.act("acknowledge")
        if index >= 3:
            game.act("roll_step", faces=(6, 6))
            game.act("acknowledge")
    game.act("retire")
    for _ in range(game.view["derived"]["benefits"]):
        game.act("gold", faces=(1,))
        game.act("acknowledge")
    while game.view["actions"].get("reduce"):
        game.act("reduce", value=next(skill for skill in game.view["actions"]["reduce"] if skill != "Sorcery"))
    assert game.view["derived"]["trait_allowance"] == 3
    picks = [{"name": name} for name in ("Familiar", "Ally")]
    game.reject("traits_batch", trait_choices=[])
    game.reject("traits_batch", trait_choices=picks + picks)
    game.reject("traits_batch", trait_choices=picks + [picks[0]])
    game.reject("traits_batch", trait_choices=[{"name": "Berserker"}])
    game.act("trait_draft", trait_choices=picks)
    assert [pick["name"] for pick in game.state["trait_draft"]] == ["Familiar", "Ally"]
    game.resume()
    game.act("traits_batch", trait_choices=picks)
    assert game.state["traits"] == ["Familiar"]
    assert game.state["trait_batch"][0]["name"] == "Ally"
    game.resume()
    game.act("roll_step", faces=(1, 1))
    game.resume()
    game.act("acknowledge")
    assert game.state["traits"] == ["Familiar", "Ally"]
    game.act("roll_step", faces=(1,))
    game.act("acknowledge")
    assert sum(row["text"] == "Familiar group" for row in game.state["log"]) == 1
    game.act("traits_batch", trait_choices=[{"name": "Spells"}])
    game.reject("traits_batch", trait_choices=[{"name": "Spells"}])
    assert game.state["spell_rewards"] == 2
    game.resume()


def test_batch_reevaluates_eligibility_after_interrupting_scene():
    state = rules.begin("Trait eligibility", rules.Options(), "human-6")
    state.phase = "traits"
    state.terms = [rules.Term(number=i, start_age=14 + (i - 1) * 4, end_age=14 + i * 4)
                   for i in range(1, 4)]
    state.characteristics = dict.fromkeys(rules.STATS, 7)
    state.skills["Sorcery"] = 1
    picks = [rules.TraitPick(name=name) for name in ("Ally", "Spells")]
    rules.advance(state, rules.Action(kind="traits_batch", trait_choices=picks), pytest.fail, interactive=True)
    # Exercise eligibility rechecking after an intervening scene changes its prerequisite.
    state.skills["Sorcery"] = 0
    rules.advance(state, rules.Action(kind="roll_step"), lambda _: 1, interactive=True)
    rules.advance(state, rules.Action(kind="acknowledge"), pytest.fail, interactive=True)
    assert state.traits == ["Ally"] and not state.trait_batch
    assert "Choose a replacement." in state.trait_issues[0]
    assert "Thrower" in rules.selections(state)["trait"]
    rules.advance(state, rules.Action(kind="defer_traits"), pytest.fail, interactive=True)
    assert state.deferred_traits == 1


def test_all_skills_have_core_references_and_concise_summaries():
    from app.engine import soc2_presentation as presentation

    assert set(presentation.SKILL_REFERENCE) == set(rules.HUMAN_RULES.skills)
    for item in presentation.SKILL_REFERENCE.values():
        assert item["short"] and item["description"] and item["page"]
        assert item["short"] != item["description"]
    archery = presentation.SKILL_REFERENCE["Archery"]
    assert "bows and crossbows" in archery["short"]
    assert "primitive firearms in higher-tech settings" in archery["short"]
    assert "Archery/STR 6+" in archery["description"]
    assert "Archery/DEX 12+" in archery["description"]
    assert archery["page"] == "18"
    assert "never takes the untrained penalty" in presentation.SKILL_REFERENCE["Athletics"]["description"]


def test_new_career_service_rerolls_and_global_exchange_restrictions(journal_api):
    game = JournalGame(*journal_api, options={"training": "roll", "switching": True, "switch_penalty": "none"})
    game.act("assign", scores=[5, 6, 7, 8, 9, 10])
    game.act("background", value="Peasantry: Athletics")
    game.act("enter", value="Barbarian")
    game.act("roll_service", faces=(5,))
    game.resume()
    game.act("roll_service", faces=(6,))
    game.act("roll_training", value="Specialist", faces=(1,))
    game.act("roll_training", value="Service", faces=(6,))
    assert game.state["picks"] == 1
    game.resume()
    game.act("roll_training", value="Specialist", faces=(6,))
    game.act("event", faces=(4, 4))
    game.act("acknowledge")
    game.act("switch", value="Noble")
    game.act("roll_switch_service", faces=(1,))
    assert game.state["phase"] == "switch_service" and game.state["picks"] == 2
    game.resume()
    game.act("roll_switch_service", faces=(3,))
    assert game.state["skills"]["Govern"] == 0
    assert [row["dice"] for row in game.state["log"] if row["text"] == "New career Service skill"] == [[1], [3]]
    game.act("roll_training", value="Service", faces=(3,))
    game.act("roll_training", value="Specialist", faces=(3,))
    game.act("event", faces=(6, 6))
    game.act("acknowledge")
    game.act("retire")
    game.act("benefit_career", value="Barbarian")
    game.act("exchange", value="Archery")
    game.act("acknowledge")
    game.act("benefit_career", value="Noble")
    game.reject("exchange", value="Archery")
    game.act("gold", faces=(1,))
    game.act("acknowledge")
    game.reject("exchange", value="Scout")
    assert sum(game.view["career_balances"].values()) == game.view["derived"]["benefits"] == 1
    game.resume()
