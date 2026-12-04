"""Independent expectations from the 2024 core, printed pp. 74–99."""
import pytest

from app.engine import soc2 as rules
from tests.test_soc2_final_verification import JournalGame, journal_api

# Human-sized shared rules are tested separately. This fixture treats the
# Centaur's two dice as independent and the Revenant adjustment as deferred.
SPECIES = {
    "antediluvian": ({"INT": 2, "END": -2}, 4, "76"),
    "draconid": ({"STR": 2, "DEX": -2}, 0, "78"),
    "dwarf": ({"END": 2, "DEX": -2}, 0, "80"),
    "elf": ({"DEX": 2, "STR": -2}, 2, "82"),
    "geckofolk": ({"DEX": 2, "EDU": -2}, 0, "84"),
    "gnome": ({"INT": 2, "STR": -2}, 2, "86"),
    "goblin": ({"DEX": 2, "SOC": -2}, 0, "88"),
    "halfling": ({"DEX": 2, "END": -2}, 0, "90"),
    "centaur": ({"STR": 2, "END": 5, "DEX": -2}, 0, "92"),
    "insectoid": ({"DEX": 2, "SOC": -2}, 0, "94"),
    "revenant": ({"END": 2, "SOC": -2}, 0, "96–97"),
    "troll": ({"STR": 2, "END": 2, "INT": -2, "EDU": -2}, 0, "98"),
}

# Each row is a core table transcribed in d6 order. The three training columns
# retain repeats, including Centaur's Carousing and Melee, and Draconid's Battle.
CAREERS = {
    "antediluvian": (77, "Natural Philosophy/Archery/Alchemy/Melee/Artifice/Sorcery",
                    "Deception/Healing/Leadership/Insight/Liaison/Craft",
                    "Govern/Religion/Healing/Carousing/Sneak/Athletics", (50, 50, 100, 150, 200, 300),
                    "+1 INT/Magic Item/Magic Item/Spell/Spell/Magic Item",
                    "Injured/Ancient Enemy/High Sorcery/Heirloom/Adventure/Life Event/Research/Demon/Counsellor/Religion/Achievement"),
    "draconid": (79, "Melee/Archery/Survival/Battle/Scout/Athletics", "Craft/Artifice/Battle/Liaison/Animals/Riding",
                 "Govern/Religion/Healing/Alchemy/Leadership/Sorcery", (100, 100, 150, 200, 300, 500),
                 "+1 STR/+1 END/Weapon/Ally/Armor/Magic Item",
                 "Injured/Warlord/Art of War/Beast Rider/Battle/Life Event/Duel/Gambling/Trade/Dragon Hunt/Heritage"),
    "dwarf": (81, "Melee/Archery/Craft/Battle/Scout/Athletics", "Artillery/Artifice/Alchemy/Liaison/Animals/Streetwise",
              "Govern/Religion/Healing/Jack o’ Trades/Leadership/Natural Philosophy", (50, 100, 150, 200, 300, 500),
              "+1 STR/+1 END/Weapon/Ally/Armor/Freehold",
              "Injured/Retainer/Mercenary Work/Duel/Gambling/Life Event/Dig/Battle/Drink and Be Merry!/Apprentice/Achievement"),
    "elf": (83, "Archery/Insight/Sneak/Scout/Athletics/Melee", "Alchemy/Liaison/Sorcery/Craft/Deception/Carousing",
            "Govern/Religion/Healing/Artifice/Leadership/Battle", (25, 50, 100, 100, 150, 300),
            "+1 INT/Spell/Weapon/Freehold/Familiar/Magic Item",
            "Injured/Trolls/High Sorcery/Artifact/Adventure/Life Event/Hunting/The Beauty of Nature/Commerce/Exploration/The Fey"),
    "geckofolk": (85, "Sneak/Scout/Archery/Survival/Athletics/Animals", "Battle/Liaison/Streetwise/Carousing/Melee/Craft",
                  "Jack o’ Trades/Religion/Healing/Insight/Leadership/Artillery", (10, 25, 50, 100, 150, 200),
                  "+1 DEX/Thieves’ Tools/Weapon/Ally/Armor/Magic Item",
                  "Injured/Traveler/Assassination/Tails, You Lose/Underworld Life/Life Event/Hunting/Thieves’ Guild/Betrayal/Heist/Life Insurance"),
    "gnome": (87, "Craft/Alchemy/Sneak/Scout/Deception/Sorcery", "Archery/Artillery/Melee/Jack o’ Trades/Insight/Carousing",
              "Govern/Religion/Healing/Artifice/Leadership/Liaison", (50, 100, 150, 200, 300, 500),
              "+1 INT/Spell/Weapon/Spell/Familiar/Magic Item",
              "Injured/Trolls/Adventure/Exploration/Tinkering/Life Event/Prank/Drink and Be Merry!/Alchemy/High Sorcery/Mad Tinkering"),
    "goblin": (89, "Sneak/Scout/Archery/Animals/Streetwise/Deception", "Melee/Battle/Riding/Craft/Carousing/Jack o’ Trades",
               "Natural Philosophy/Religion/Healing/Artillery/Leadership/Insight", (25, 50, 50, 100, 150, 250),
               "+2 DEX/Thieves’ Tools/Weapon/Ally/Armor/Weapon",
               "Injured/Sewage/Wolf Rider/Underworld Life/Petty Theft/Life Event/Scavenging/Fencing/Thieves’ Guild/Troll/Shaman"),
    "halfling": (91, "Sneak/Scout/Carousing/Animals/Streetwise/Steward", "Archery/Liaison/Deception/Craft/Melee/Jack o’ Trades",
                 "Natural Philosophy/Religion/Healing/Insight/Leadership/Athletics", (50, 50, 100, 150, 200, 300),
                 "+2 DEX/Thieves’ Tools/Ally/Ally/Weapon/Magic Item",
                 "Injured/Arrested/Odd Jobs/Cookery/Petty Theft/Life Event/The Good Life/Contraband/Trolls/Thieves’ Guild/Achievement"),
    "centaur": (93, "Archery/Athletics/Carousing/Melee/Scout/Survival", "Animals/Carousing/Liaison/Melee/Sneak/Riding",
                "Religion/Craft/Healing/Govern/Natural Philosophy/Sorcery", (10, 50, 50, 100, 200, 500), "Ally/+1 EDU/+1 INT/Barding/Weapon/Holding",
                "Injured/Injured/Skirmish/Academic/Travel/Life Event/Merchant/Scout/Counsellor/Magic/Achievement"),
    "insectoid": (95, "Sneak/Liaison/Govern/Survival/Streetwise/Deception", "Archery/Scout/Athletics/Melee/Insight/Watercraft",
                  "Carousing/Religion/Healing/Craft/Leadership/Riding", (25, 25, 50, 100, 150, 200),
                  "+1 DEX/Thieves’ Tools/Weapon/Ally/Ally/Magic Item",
                  "Injured/Petty Theft/Traveler/Underworld Life/Trade Caravan/The Bug Life/Contraband/Thieves’ Guild/Robbery/Nest Mother/Achievement"),
    "troll": (99, "Melee/Athletics/Archery/Animals/Battle/Survival", "Artillery/Scout/Riding/Sneak/Liaison/Streetwise",
              "Alchemy/Religion/Healing/Craft/Leadership/Jack o’ Trades", (10, 25, 50, 50, 200, 200),
              "+1 STR/Weapon/Armor/+2 END/+2 STR/Magic Item",
              "Injured/Guard Brutality/Troll Farming/Blood Sport/Brutish Might/Life Event/Feed the Troll/Duel/Gambling/Circus Performance/Shaman"),
}


def species_career(key):
    return next(career for career in rules.SPECIES_RULES.careers if career.id == key)


@pytest.mark.parametrize("key", CAREERS)
def test_species_training_retirement_and_event_tables(key):
    page, service, specialist, advanced, gold, materials, events = CAREERS[key]
    career = species_career(key)
    assert not career.prerequisites and not career.martial
    assert career.service == service.split("/")
    assert career.specialist == specialist.split("/")
    assert career.advanced == advanced.split("/")
    assert tuple(career.gold) == gold and career.materials == materials.split("/")
    # Core p. 56 uses row 3 as the entire gear-and-coins budget.
    assert career.package_budget == gold[2] and career.package_gold == 0 and not career.package_items
    assert rules.SPECIES_RULES.pages[career.event_table] == str(page)
    assert [row.title for row in rules.SPECIES_RULES.tables[career.event_table].values()] == events.split("/")


def new_game(journal_api, key, **options):
    game = JournalGame(*journal_api, species=key, options=options)
    if key == "centaur":
        game.act("roll_species", faces=(2, 5))
    return game


@pytest.mark.parametrize("key", SPECIES)
def test_complete_species_lifepath(journal_api, key):
    game = new_game(journal_api, key, rank=True)
    assert game.view["data_version"] == "species-1" and game.state["age"] == 14
    base = [5, 6, 7, 8, 9, 10]
    modifiers, aging, page = SPECIES[key]
    assert rules.SPECIES[key].page == page and rules.SPECIES[key].abilities
    assert rules.SPECIES[key].aging == aging
    game.act("assign", scores=base)
    starting = dict(zip(rules.STATS, base))
    if key != "revenant":
        for stat, amount in modifiers.items():
            starting[stat] += amount
    assert game.state["characteristics"] == starting
    assert "background" not in game.view["actions"] and not game.state["skills"]
    career = "Barbarian" if key == "revenant" else species_career(key).name
    assert career in game.view["actions"]["enter"]
    assert ["Barbarian" in game.view["actions"]["enter"], "Elf" in game.view["actions"]["enter"]] == [
        key == "revenant", key == "elf"]
    game.resume()
    game.act("enter", value=career)
    service = "Melee" if key == "revenant" else CAREERS[key][1].split("/")[0]
    game.act("service", value=service)
    game.act("raise_stat", value="END")
    game.act("train", value=service)
    game.act("event", faces=(3, 4))
    game.resume()
    game.act("resolve", value="Village")
    game.act("roll_step", faces=(3, 4))
    game.act("acknowledge")
    assert game.state["age"] == 18 and game.view["derived"]["trait_allowance"] == 0
    game.act("retire")
    game.act("package")
    game.act("acknowledge")
    assert game.state["packaged_careers"] == [game.state["career"]]
    if key != "revenant":
        assert game.state["gold"] == 0
        game.reject("package")
        assert any(asset["count"] == CAREERS[key][4][2] and asset["label"].endswith("equipment package budget (GP)")
                   for asset in game.state["assets"])
    while game.state["phase"] == "benefits":
        game.act("gold", faces=(1,))
        game.act("acknowledge")
    assert game.state["species_transformed"] == (key == "revenant")
    if key == "revenant":
        assert game.state["characteristics"]["END"] == starting["END"] + 3
        assert game.state["characteristics"]["SOC"] == starting["SOC"] - 2
        assert any("unfinished mission" in asset["label"] for asset in game.state["assets"])
    if key == "gnome":
        assert game.view["derived"]["spell_allowance"] == 3
        spells = game.view["actions"]["spell"][:3]
        game.act("spell_draft", spells=spells)
        game.resume()
        game.act("spells_batch", spells=spells)
    game.act("finalize", faces=(4, 4) if key == "revenant" else ())
    assert game.state["phase"] == "done"
    label = "Standard human language" if key == "revenant" else f"Standard species language: {career}"
    assert any(row["label"] == label for row in game.state["assets"])
    assert sum(row["count"] for row in game.state["assets"] if row["label"] == "Additional language") == (
        0 if key in {"geckofolk", "troll"} else 1)
    assert bool(game.state["ranks"]) == (key == "revenant")
    assert game.view["derived"]["lifeblood"] == 2 * (game.state["characteristics"]["END"] + game.state["skills"].get("Athletics", 0))
    game.resume()


def command(state, kind, *faces, **fields):
    remaining = iter(faces)
    def die(sides):
        value = next(remaining)
        assert 1 <= value <= sides
        return value
    if kind == "resolve":
        fields.setdefault("choice_id", state.pending.id)
    rules.advance(state, rules.Action(kind=kind, **fields), die, interactive=True)
    assert next(remaining, None) is None


def event_state(key, number):
    state = rules.begin("Event fixture", rules.Options(), "species-1", key)
    if key == "centaur":
        command(state, "roll_species", 2, 5)
    command(state, "assign", scores=[5, 6, 7, 8, 9, 10])
    command(state, "enter", value=species_career(key).name)
    command(state, "service", value=CAREERS[key][1].split("/")[0])
    command(state, "raise_stat", value="STR")
    command(state, "train", value=CAREERS[key][1].split("/")[0])
    command(state, "event", number // 2, (number + 1) // 2)
    return state


# Every event row is journaled and then played through. Shared Life Events
# explore all three locations here, using a reproducible result in each.
def finish_event_paths(state, depth=0):
    assert depth < 24
    if not state.scene:
        assert state.phase in {"continue", "dead"}
        return 1
    if state.pending:
        total = 0
        for option in state.pending.options:
            trial = state.model_copy(deep=True)
            command(trial, "resolve", value=option)
            total += finish_event_paths(trial, depth + 1)
        return total
    if not state.queue:
        command(state, "acknowledge")
        return finish_event_paths(state, depth + 1)
    effect = state.queue[0]
    if effect.op == "check":
        total = 0
        for face in (1, 6):
            trial = state.model_copy(deep=True)
            count = 3 if rules.event_check_advantage(trial, effect) else 2
            command(trial, "roll_step", *([face] * count))
            total += finish_event_paths(trial, depth + 1)
        return total
    # Seed high injuries, a group-1 mishap that lasts for hours, and the
    # no-choice end of the shared life-event tables.
    faces = {
        "injury": (6, 6), "best_injury": (6, 6), "worst_injury": (6, 6),
        "table": (6, 6), "event_training": (6,), "shed_tail": (3, 4),
        "mishap": (3, 1, 3), "allies": (3,),
    }[effect.op]
    command(state, "roll_step", *faces)
    return finish_event_paths(state, depth + 1)


@pytest.mark.parametrize("key, row", [(key, row) for key in CAREERS for row in range(2, 13)])
def test_every_dedicated_event_and_branch_resolves(key, row):
    state = event_state(key, row)
    title = CAREERS[key][-1].split("/")[row - 2]
    assert state.log[state.scene.first_entry].text == title
    assert finish_event_paths(state) >= 1


@pytest.mark.parametrize("key, face", [(key, face) for key in CAREERS for face in range(1, 7)])
def test_each_dedicated_mustering_out_result(key, face):
    state = event_state(key, 7)
    command(state, "resolve", value="Village")
    command(state, "roll_step", 3, 4)
    command(state, "acknowledge")
    command(state, "retire")
    start = state.model_copy(deep=True)
    command(state, "gold", face)
    assert state.gold == CAREERS[key][4][face - 1]
    assert state.balance == start.balance - 1
    command(start, "material", face)
    expectation = CAREERS[key][5].split("/")[face - 1]
    assert start.balance == state.balance
    prior = state.characteristics
    if expectation.startswith("+"):
        amount, stat = expectation.split()
        assert start.characteristics[stat] == prior[stat] + int(amount)
    elif expectation == "Familiar":
        command(start, "roll_step", 1, 1)
        assert any(item.label.startswith("Familiar: ") for item in start.assets)
    elif expectation == "Spell":
        assert start.spell_rewards == state.spell_rewards + 1
    else:
        assert expectation.casefold() in start.assets[-1].label.casefold()


# Each group is an independently read event row with its offered checks.
CHECKS = {
    "antediluvian": {3: "Sorcery/Melee", 4: "Sorcery", 6: "END/Sorcery", 8: "Insight", 9: "Sorcery"},
    "draconid": {3: "Battle", 6: "Melee/Archery", 8: "Melee", 9: "Unmodified", 11: "Melee/Archery"},
    "dwarf": {4: "Melee/Archery", 5: "Melee", 6: "Unmodified", 9: "Melee/Archery"},
    "elf": {3: "Sorcery/Melee", 4: "Sorcery", 6: "END/Sorcery", 8: "Archery/Survival", 11: "Scout"},
    "geckofolk": {3: "INT/Sneak", 5: "Sneak/Scout", 8: "Archery/Survival"},
    "gnome": {3: "Sorcery/Melee", 4: "END/Sorcery", 5: "Scout", 8: "Deception", 10: "Alchemy", 11: "Sorcery"},
    "goblin": {3: "END", 6: "Streetwise/Sneak", 8: "END", 9: "Streetwise", 11: "Streetwise", 12: "INT"},
    "halfling": {3: "Govern/Liaison:10", 4: "INT/Streetwise", 6: "Streetwise/Sneak", 9: "Streetwise", 10: "Sneak"},
    "centaur": {4: "Melee/Archery", 9: "Melee/Liaison"},
    "insectoid": {3: "Streetwise/Sneak", 4: "INT/Sneak", 6: "Govern/Liaison", 8: "Streetwise", 10: "Streetwise/Archery"},
    "troll": {3: "STR", 5: "Melee", 6: "Melee", 8: "Melee", 9: "Melee", 10: "Unmodified", 12: "INT"},
}


def checks(effects):
    for item in effects:
        if item.op == "check":
            yield item.key, item.target
            yield from checks(item.passed + item.failed)
        if item.op == "choice":
            for branch in item.options.values():
                yield from checks(branch)


@pytest.mark.parametrize("key", CAREERS)
def test_printed_check_options_and_targets(key):
    career = species_career(key)
    for face, row in rules.SPECIES_RULES.tables[career.event_table].items():
        spec = CHECKS[key].get(face, "")
        expected = []
        for token in spec.split("/") if spec else []:
            skill, _, target = token.partition(":")
            expected.append((skill, int(target or 8)))
        assert list(checks(row.effects)) == expected


def test_change_species_reuses_rolled_array_and_centaur_dice(journal_api):
    game = JournalGame(*journal_api, species="centaur", options={"generation": "rolled"})
    game.reject("assign", scores=[2, 3, 4, 5, 6, 12])
    game.act("roll_species", faces=(2, 5))
    game.act("roll_stats", faces=(1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 6, 6))
    game.act("change_species", value="gnome")
    assert game.view["derived"]["species_adjustments"] == {"INT": 2, "STR": -2}
    game.act("change_species", value="centaur")
    assert game.view["derived"]["species_adjustments"] == {"STR": 2, "END": 5, "DEX": -2}
    assert game.state["phase"] == "assign" and game.state["scores"] == [2, 3, 4, 5, 6, 12]
    game.resume()
    game.act("assign", scores=[12, 2, 6, 3, 4, 5])
    assert game.state["characteristics"] == {"STR": 14, "DEX": 0, "END": 11, "INT": 3, "EDU": 4, "SOC": 5}
    assert not game.view["derived"]["spell_allowance"]
    game.act("back_to_stats")
    game.act("change_species", value="human")
    assert game.view["initial_assignment"] == [12, 2, 6, 3, 4, 5]
    game.act("change_species", value="centaur")
    game.reject("roll_species")
    assert game.view["initial_assignment"] == [12, 2, 6, 3, 4, 5]
    game.resume()
    game.act("assign", scores=game.view["initial_assignment"])
    assert game.state["characteristics"]["END"] == 11
    assert sum(row["text"] == "Centaur END adjustment" for row in game.state["log"]) == 1
    game.act("enter", value="Centaur")
    game.reject("change_species", value="human")
    game.resume()


def test_writing_species_or_origin_directly_fails_replay(journal_api):
    game = new_game(journal_api, "dwarf", generation="points")
    game.reject("assign", scores=[12, 1, 7, 7, 7, 8])
    game.act("assign", scores=[12, 2, 7, 7, 7, 7])
    assert game.state["characteristics"]["DEX"] == 0
    for key in ("origin_species", "species"):
        export = game.client.get(game.url + "/export").json()
        if key == "species":
            export["state"]["species"] = "gnome"
        else:
            export[key] = "gnome"
        assert game.client.post("/api/soc2/import", json=export).status_code == 422


@pytest.mark.parametrize("penalty,balance", [
    ("old", {"dwarf": 1, "barbarian": 1}),
    ("new", {"dwarf": 2, "barbarian": 0}),
    ("none", {"dwarf": 2, "barbarian": 1}),
])
def test_referee_option_switch_penalty_pools_and_package(journal_api, penalty, balance):
    game = new_game(journal_api, "dwarf", switching=True, nonhuman_human_careers=True, switch_penalty=penalty,
                    campaign_packages=True)
    game.act("assign", scores=[5, 6, 7, 8, 9, 10])
    assert "Noble" in game.view["actions"]["enter"]
    game.reject("enter", value="Gnome")
    game.act("enter", value="Dwarf")
    game.act("service", value="Melee")
    game.act("train", value="Alchemy")
    game.act("train", value="Artifice")
    game.act("event", faces=(6, 6))
    game.act("acknowledge")
    game.act("switch", value="Barbarian")
    assert game.view["career_balances"] == balance
    assert game.state["species"] == "dwarf" and game.state["skills"]["Alchemy"] == 1
    game.act("switch_service", value="Riding")
    game.act("train", value="Athletics")
    game.act("train", value="Survival")
    game.act("event", faces=(4, 4))
    game.act("acknowledge")
    game.act("retire")
    if balance["barbarian"]:
        game.act("benefit_career", value="Barbarian")
        game.act("package")
        game.act("acknowledge")
    game.act("package")
    game.act("acknowledge")
    assert "dwarf" in game.state["packaged_careers"]
    game.resume()


def test_dwarf_sorcery_reroll_does_not_consume_training(journal_api):
    game = new_game(journal_api, "dwarf", training="roll", nonhuman_human_careers=True)
    game.act("assign", scores=[5, 6, 7, 8, 9, 10])
    game.act("enter", value="Sorcerer")
    assert "Sorcery" not in game.state["skills"]
    game.act("roll_service", faces=(6,))
    assert game.state["phase"] == "service"
    assert "Dwarf cannot learn Sorcery" in game.view["training_rows"]["Service"][5]["reason"]
    game.act("roll_service", faces=(2,))
    game.act("roll_training", value="Service", faces=(6,))
    assert game.state["picks"] == 2
    game.act("roll_training", value="Service", faces=(5,))
    assert game.state["skills"]["Artifice"] == 1
    assert "Sorcery" not in game.state["skills"]
    game.resume()


def test_dwarf_sorcery_reroll_after_switch_does_not_consume_service(journal_api):
    game = new_game(journal_api, "dwarf", training="roll", switching=True, nonhuman_human_careers=True)
    game.act("assign", scores=[5, 6, 7, 8, 9, 10])
    game.act("enter", value="Dwarf")
    game.act("roll_service", faces=(1,))
    game.act("roll_training", value="Specialist", faces=(2,))
    game.act("roll_training", value="Specialist", faces=(3,))
    game.act("event", faces=(6, 6))
    game.act("acknowledge")
    game.act("switch", value="Sorcerer")
    game.act("roll_switch_service", faces=(6,))
    assert game.state["phase"] == "switch_service"
    assert game.state["picks"] == 2
    assert "Sorcery" not in game.state["skills"]
    game.resume()
    game.act("roll_switch_service", faces=(1,))
    assert game.state["skills"]["Natural Philosophy"] == 0
    assert game.state["phase"] == "train" and game.state["picks"] == 2


def test_dwarf_sorcery_checks_and_independent_spell_reward(journal_api):
    game = new_game(journal_api, "dwarf", nonhuman_human_careers=True, campaign_packages=True)
    game.act("assign", scores=[5, 6, 7, 8, 9, 10])
    game.act("enter", value="Sorcerer")
    game.reject("service", value="Sorcery")
    game.act("service", value="Alchemy")
    game.reject("train", value="Sorcery")
    game.train("Artifice", "Insight")
    game.act("event", faces=(2, 3))
    game.act("roll_step", faces=(4, 4))
    check = game.state["log"][-2]
    assert (check["text"], check["total"], check["modifier"], check["success"]) == ("Sorcery check", 8, 0, True)
    game.act("acknowledge")
    game.act("continue")
    game.train("Alchemy", "Artifice")
    game.act("event", faces=(3, 4))
    game.act("resolve", value="Village")
    game.act("roll_step", faces=(6, 6))
    game.act("roll_step", faces=(1, 1))
    assert set(game.view["actions"]["resolve"]) == {"Alchemy", "Artifice"}
    game.reject("resolve", value="Sorcery")
    game.act("resolve", value="Artifice")
    game.act("acknowledge")
    game.act("retire")
    game.reject("exchange", value="Sorcery")
    game.act("material", faces=(2,))
    assert game.state["spell_rewards"] == 1
    game.act("acknowledge")
    while "gold" in game.view["actions"]:
        game.act("gold", faces=(1,))
        game.act("acknowledge")
    assert all("Sorcery" not in skills for skills in game.view["campaign_packages"].values())
    game.act("skip_campaign")
    assert "Requires Sorcery" in game.view["trait_choices"]["reasons"]["Spells"]
    game.reject("trait", value="Spells")
    game.resume()
    game.act("spells_batch", spells=[game.view["actions"]["spell"][0]])
    game.act("finalize")
    assert len(game.state["known_spells"]) == 1 and "Sorcery" not in game.state["skills"]
    game.resume()


def test_dwarf_non_choice_sorcery_event_grant_is_referred():
    state = event_state("dwarf", 8)
    level = state.skill_total
    rules.event_skill(state, "Sorcery")
    assert state.skill_total == level
    assert state.assets[-1].label == "Referee review: Dwarf cannot learn Sorcery"
    assert not state.pending


def test_centaur_better_injury_effect():
    state = event_state("centaur", 2)
    command(state, "roll_step", 1, 1)
    command(state, "roll_step", 5, 6)
    assert "higher injury Effect" in state.log[-2].text
    assert not state.pending


@pytest.mark.parametrize("face, skill", [(4, "Govern"), (6, "Sorcery")])
def test_centaur_academic_roll_ignores_edu(face, skill):
    state = event_state("centaur", 5)
    state.characteristics["EDU"] = 5
    command(state, "roll_step", face)
    assert state.skills[skill] == 1


@pytest.mark.parametrize("species,location_roll,check_faces,advantage", [
    ("insectoid", (2, 2), (), False),
    ("dwarf", (2, 2), (1, 5, 6), True),
    ("draconid", (2, 3), (1, 5, 6), True),
])
def test_species_interaction_with_shared_city_hazards(species, location_roll, check_faces, advantage):
    state = event_state(species, 7)
    command(state, "resolve", value="City")
    command(state, "roll_step", *location_roll)
    if check_faces:
        command(state, "roll_step", *check_faces)
        row = next(row for row in reversed(state.log) if row.dice)
        assert row.advantage == advantage and row.success
        assert row.total == 11 + row.modifier
    else:
        assert "immunity" in state.log[-1].text
    assert not state.queue


def test_antediluvian_mishap_and_mutation_resume(journal_api):
    game = new_game(journal_api, "antediluvian")
    game.act("assign", scores=[5, 6, 7, 8, 9, 10])
    game.act("enter", value="Antediluvian")
    game.act("service", value="Sorcery")
    game.act("train", value="Archery")
    game.act("train", value="Alchemy")
    game.act("event", faces=(2, 2))
    game.act("roll_step", faces=(1, 1))
    game.resume()
    game.act("roll_step", faces=(2, 1))
    game.act("roll_step", faces=(1, 5))
    assert game.state["characteristics"]["DEX"] == 3
    assert len(game.state["mutations"]) == 1
    assert game.view["derived"]["spell_allowance"] == 2
    game.resume()
    game.act("acknowledge")


@pytest.mark.parametrize("survive", [False, True])
def test_halfling_aging_crisis_and_short_terms(journal_api, survive):
    game = new_game(journal_api, "halfling", term_length="d6", generation="points")
    game.act("assign", scores=[7, 7, 3, 8, 9, 8])
    game.act("enter", value="Halfling")
    game.act("service", value="Sneak")
    for n in range(4):
        if n:
            game.act("continue")
        game.act("train", value="Scout")
        if n < 3:
            game.act("train", value="Animals")
        game.act("event", faces=(6, 6))
        game.act("acknowledge", faces=(1,))
    assert game.state["age"] == 18 and game.view["scene"]["kind"] == "aging"
    game.act("roll_step", faces=(1, 1))
    assert game.state["characteristics"]["END"] == 0
    game.resume()
    game.act("roll_step", faces=(3, 3) if survive else (1, 1))
    game.act("acknowledge")
    assert game.state["forced"]
    if survive:
        assert game.state["characteristics"]["END"] == 1
        game.reject("continue")
    else:
        assert game.state["phase"] == "dead"
        game.reject("retire")
        game.reject("finalize")
    game.resume()


@pytest.mark.parametrize("key,bonus", [("antediluvian", 4), ("elf", 2), ("gnome", 2)])
def test_aging_roll_at_term_four_includes_printed_species_modifier(key, bonus):
    state = event_state(key, 7)
    state.terms = [rules.Term(number=i, career=key, start_age=14 + i - 1, end_age=14 + i)
                   for i in range(1, 5)]
    state.pending = None
    state.queue = [rules.effect("aging_roll")]
    command(state, "roll_step", 2, 3)
    entry = next(entry for entry in reversed(state.log) if entry.text == "Aging")
    assert entry.modifier == bonus - 4 and entry.total == bonus + 1


def test_gnome_innate_spells_cap_and_traits_after_campaign_package(journal_api):
    game = new_game(journal_api, "gnome", training="roll", cap_three=True, term_length="2d3", campaign_packages=True)
    game.act("assign", scores=[5, 6, 7, 8, 9, 10])
    game.act("enter", value="Gnome")
    game.act("roll_service", faces=(6,))
    for year in range(3):
        if year:
            game.act("continue")
        game.act("roll_training", value="Service", faces=(6,))
        if year == 2:
            assert game.state["picks"] == 2 and game.state["skills"]["Sorcery"] == 3
            game.act("roll_training", value="Service", faces=(1,))
        game.act("roll_training", value="Service", faces=(2,))
        game.act("event", faces=(5, 6))
        game.act("roll_step", faces=(6, 6))
        game.act("acknowledge", faces=(1, 2))
    assert game.state["age"] == 23 and game.view["derived"]["trait_allowance"] == 1
    assert game.state["spell_rewards"] == 3
    game.act("retire")
    while game.state["phase"] == "benefits":
        game.act("gold", faces=(1,))
        game.act("acknowledge")
    game.act("campaign_package", value="Exploration")
    game.act("campaign_skill", value="Riding")
    game.act("trait_draft", trait_choices=[{"name": "Spells"}])
    game.resume()
    game.act("traits_batch", trait_choices=[{"name": "Spells"}])
    assert game.view["derived"]["spell_allowance"] == 14  # 2 × 3 + 3 innate + 3 events + 2 trait.
    spells = game.view["actions"]["spell"][:14]
    game.act("spells_batch", spells=spells)
    game.act("finalize")
    assert game.state["phase"] == "done"
    game.resume()


def test_troll_zero_effective_mental_scores_final_skill_capacity(journal_api):
    game = new_game(journal_api, "troll", generation="points")
    game.act("assign", scores=[10, 8, 10, 2, 2, 10])
    assert game.view["derived"]["skill_budget"] == 0
    game.act("enter", value="Troll")
    game.act("service", value="Melee")
    game.act("train", value="Melee")
    game.act("train", value="Animals")
    game.act("event", faces=(5, 6))
    game.act("acknowledge")
    game.act("retire")
    while game.state["phase"] == "benefits":
        game.act("gold", faces=(1,))
        game.act("acknowledge")
    game.reject("finalize")
    game.act("reduce", value="Melee")
    game.act("reduce", value="Melee")
    game.act("reduce", value="Animals")
    game.act("finalize")
    game.resume()
    assert game.view["derived"]["skill_total"] == 0


def test_corruption_threshold_adds_and_resolves_its_own_roll():
    state = event_state("antediluvian", 4)
    command(state, "roll_step", 1, 1)
    command(state, "roll_step", 4, 1, 3, 3)
    assert state.corruption == 6
    assert rules.selections(state) == {"roll_step": []}
    command(state, "roll_step", 2, 5)
    assert state.characteristics["EDU"] == 7
    assert "Corruption Weakness 25" in state.assets[-1].label
    command(state, "acknowledge")
