"""Core pp. 58–69, 177–180, 193–231, and 285–287 reference expectations."""
import pytest

from app import soc2 as api
from app.engine import soc2 as rules
from app.engine import soc2_presentation as presentation
from app.engine import soc2_reference as reference
from tests.fantasy_dev import app
from tests.test_soc2_final_verification import JournalGame, journal_api
from tests.test_soc2_human import command


# Transcribed prerequisites by group from the printed trait entries.
@pytest.mark.parametrize("names, requirements", [
    ("Awareness/Vigilant/Illusion Resistance", {"INT": 9}),
    ("Armor Piercing/Backstab/Blind Fighting/Martial Artist", {"Melee": 1}),
    ("Battlemage/Familiar/Mystic Aura/Sensing Power/Spells", {"Sorcery": 1}),
    ("Beast Friendship", {"Animals": 1}),
    ("Berserker/Hardy/Immunity", {"END": 9}),
    ("Combat Healer/Surgeon", {"Healing": 1}),
    ("Combat Readiness/Signature Weapon", {"Archery": 1, "Melee": 1}),
    ("Ally/Empath/Packrat/Thrower/Trade", {}),
    ("Contortionism/Danger Sense/Low Profile/Runner", {"DEX": 9}),
    ("Ghost", {"Sneak": 1}),
    ("Hunter", {"Scout": 1}),
    ("Marksman/Rain of Arrows", {"Archery": 1}),
    ("Master Sailor", {"Watercraft": 1}),
    ("Merchant", {"Liaison": 1, "Streetwise": 1}),
    ("Passing Without Trace", {"Survival": 1}),
    ("Profession/Sage", {"EDU": 9}),
    ("Prophecy", {"Religion": 1}),
    ("Rider", {"Riding": 1}),
])
def test_printed_trait_requirements(names, requirements):
    assert len(reference.TRAITS) == 40
    for name in names.split("/"):
        ref = reference.TRAITS[name]
        assert ref.prerequisites == requirements
        assert 58 <= ref.page <= 69
        assert ref.description.strip()


def test_either_prerequisite_and_current_values():
    state = rules.begin("Mara", rules.Options(), "human-4")
    command(state, "assign", scores=[5, 6, 7, 8, 9, 10])
    state.skills.update({"Liaison": 0, "Streetwise": 1, "Archery": 1, "Melee": 0})
    assert rules.trait_unavailable(state, "Merchant") == ""
    assert rules.trait_unavailable(state, "Combat Readiness") == ""
    assert rules.trait_unavailable(state, "Battlemage") == "Requires Sorcery 1+ (current 0)."
    assert rules.trait_requirements(state, "Berserker") == [("END", 9, 7)]


def retire_sorcerer(game, *, material=1):
    game.setup("Sorcerer", "Sorcery")
    game.train("Healing", "Natural Philosophy")
    game.act("event", faces=(6, 6))
    game.act("acknowledge")
    game.act("retire")
    game.act("material", faces=(material,))
    return game


def test_batch_spells_entitlement_draft_replay_and_atomic_validation(journal_api):
    game = retire_sorcerer(JournalGame(*journal_api), material=2)
    game.act("acknowledge")
    game.act("gold", faces=(1,))
    game.act("acknowledge")
    game.reject("spells_batch", spells=["Battle Zeal"])
    game.act("trait", value="Spells")
    assert game.state["spell_rewards"] == 3
    assert game.view["derived"]["spell_allowance"] == 5
    draft = ["Animate Dead", "Banishment"]
    game.reject("spells_batch", spells=[])
    game.reject("spells_batch", spells=["Battle Zeal", "Battle Zeal"])
    game.reject("spell_draft", spells=["Banishment", "Not a spell"])
    game.reject("spells_batch", spells=["Animate Dead", "Banishment", "Blight", "Battle Zeal", "Scrying", "Restoration"])
    game.act("spell_draft", spells=draft)
    game.resume()
    assert game.state["spell_draft"] == draft and not game.state["known_spells"]
    game.act("spells_batch", spells=[draft[0]])
    game.resume()
    assert game.state["spell_draft"] == [draft[1]]
    game.reject("spells_batch", spells=draft)
    game.act("spells_batch", spells=[draft[1], "Blight", "Battle Zeal", "Scrying"])
    game.act("finalize")
    game.resume()
    assert game.state["known_spells"] == [*draft, "Blight", "Battle Zeal", "Scrying"]
    assert not game.state["spell_draft"]


@pytest.mark.parametrize("trait, label, faces, count", [
    ("Ally", "Ally", (3,), 4), ("Familiar", "Familiar: Cat", (1, 2), 1),
])
def test_trait_acquisition_dice_and_annotations_persist(journal_api, trait, label, faces, count):
    game = retire_sorcerer(JournalGame(*journal_api))
    game.act("acknowledge")
    game.act("package")
    game.act("acknowledge")
    game.act("trait", value=trait)
    assert game.view["scene"]["kind"] == "trait"
    game.resume()
    game.act("roll_step", faces=faces)
    asset = game.state["assets"][-1]
    assert asset["label"] == label and asset["count"] == count
    game.act("annotate", asset_id=asset["id"], slot=1, value="Willow", description="Agreed with referee")
    game.resume()
    game.act("acknowledge")
    assert game.state["assets"][-1]["notes"]["1"]["name"] == "Willow"


def test_trait_referee_deferral_and_existing_familiar_gate(journal_api):
    game = retire_sorcerer(JournalGame(*journal_api), material=3)
    game.act("roll_step", faces=(1, 1))
    game.act("acknowledge")
    game.act("material", faces=(3,))
    game.act("acknowledge")
    assert game.view["trait_choices"]["reasons"]["Familiar"] == "You already have a familiar."
    game.reject("trait", value="Familiar")
    game.act("defer_traits")
    assert game.state["deferred_traits"] == 1
    asset = next(item for item in game.state["assets"] if item["label"].startswith("Referee review"))
    assert "deferred by player" in asset["label"]
    game.act("annotate", asset_id=asset["id"], slot=1, value="Open trait", description="Review after session zero")
    game.act("spells_batch", spells=["Battle Zeal", "Scrying"])
    game.act("finalize")
    game.resume()
    assert game.state["phase"] == "done"
    assert next(item for item in game.state["assets"] if item["id"] == asset["id"])["notes"]["1"]["name"] == "Open trait"


@pytest.mark.parametrize("profile", ["barbarian-1", "human-2", "human-3"])
def test_original_trait_choice_sets_survive_resume(journal_api, profile):
    app.dependency_overrides[api.get_rules_version] = lambda: profile
    game = JournalGame(*journal_api)
    game.setup("Barbarian", "Melee")
    game.train("Survival", "Animals")
    game.act("event", faces=(4, 4))
    game.act("acknowledge")
    game.act("retire")
    for kind, faces in [("package", ()), ("gold", (1,))]:
        game.act(kind, faces=faces)
        game.act("acknowledge")
    game.resume()
    assert game.view["data_version"] == profile
    assert "defer_traits" not in game.view["actions"]
    game.reject("trait", value="Ally")
    game.act("trait", value="Armor Piercing")
    game.act("finalize")
    assert game.state["traits"] == ["Armor Piercing"]


def test_signature_weapon_requires_distinct_identified_equipment():
    state = rules.begin("Mara", rules.Options(), "human-4")
    command(state, "assign", scores=[5, 6, 7, 8, 9, 10])
    command(state, "background", "Peasantry: Athletics")
    command(state, "enter", "Noble")
    command(state, "service", "Melee")
    for term in range(3):
        if term:
            command(state, "continue")
        command(state, "train", "Liaison")
        command(state, "train", "Riding")
        command(state, "event", faces=(6, 6))
        command(state, "acknowledge")
    command(state, "retire")
    command(state, "material", faces=(2,))  # Weapon allowance, not an owned item.
    command(state, "acknowledge")
    assert not rules.signature_choices(state)
    assert "allowance alone does not count" in rules.trait_unavailable(state, "Signature Weapon")
    command(state, "package")
    command(state, "acknowledge")
    for _ in range(2):
        command(state, "gold", faces=(1,))
        command(state, "acknowledge")
    choices = {name: id for id, name in rules.signature_choices(state).items()}
    with pytest.raises(ValueError, match="specific owned weapon"):
        command(state, "trait", "Signature Weapon")
    command(state, "trait", "Signature Weapon", asset_id=choices["Saber"])
    with pytest.raises(ValueError, match="specific owned weapon"):
        command(state, "trait", "Signature Weapon", asset_id=choices["Saber"])
    command(state, "trait", "Signature Weapon", asset_id=choices["Lance"])
    assert state.trait_details["Signature Weapon"] == ["Saber", "Lance"]


def test_spell_table_index_and_categories():
    # Printed Arcane table pp. 193–195, Eldritch table pp. 218–219, and
    # subsequent entries. Two proper-name titles use documented neutral labels.
    arcane = """Animate Dead|Battle Zeal|Blood Boil|Call the Pride of the Savannah|Capsizing Wave|Carve the Land|Celerity|
Cloud of Death|Command the Weather|Commune with Plants|Creeping Doom|Crushing Quest|Curse of the Toad|Cursed Banquet|
Death Cage|Enthrall|Exorcism|Expunge Curse|Feeblemind|Fire Storm|Gate Crashing|Summon Riding Mounts|Immunity to Elements|
Invisibility|Invoke the Evil Eye|Invoke the Frozen Wastes|Invoke Tectonics|Mirage|Mutate|Quell Enchantment|Paralysis|
Pestilence|Petrification|Respite|Restoration|Scrying|Serpent’s Kiss|Slay!|Soul Probe|Tentacles|Tongues|True Seeing|
Vengeance of the Gods|Ward Alarm|Ward Rune|Water Breathing|Winged Flight|Wrath of the Storm"""
    eldritch = """Banishment|Binding|Blight|Commune with the Gods|Construct Servitor|Image of the Old One|Dream Communication|
Heart Stealing Obeisance|Nightmarish Suggestion|Prophetic Destiny|Rebirth|Rend Reality|Summon Demon|Summon Elemental|
Summon Ooze|Summon the Kraken|Teleportation"""
    assert set(reference.SPELLS) == set(rules.HUMAN_RULES.spells)
    for category, names in [("Arcane", arcane), ("Eldritch", eldritch)]:
        expected = set(names.replace("\n", "").split("|"))
        actual = {name for name, spell in reference.SPELLS.items() if spell.category == category}
        assert actual == expected
        for name in actual:
            spell = reference.SPELLS[name]
            assert spell.range and spell.duration and spell.casting and spell.pages
            assert spell.description and spell.critical
    assert reference.SPELLS["Animate Dead"].range == "10 m radius"
    assert "4 skeletons per Sorcery rank" in reference.SPELLS["Animate Dead"].description
    assert reference.SPELLS["Construct Servitor"].casting == "2d6 turns; cannot channel"


def test_potion_metadata_familiar_and_referee_rewards():
    assert len(reference.REWARDS) == 18
    assert "1d6+6 turns" in presentation.reward_reference("Potion: Potion of Love")["description"]
    assert "one familiar" in presentation.reward_reference("Familiar: Cat")["description"].lower()
    for label in ["Retainer", "Magic Item", "Freehold", "Holding", "Ship: small galley", "Steed budget (GP)"]:
        assert presentation.reward_reference(label)["pages"]
        assert presentation.reward_reference(label)["description"]


def test_event_preview_separates_duel_choices_and_check_branches():
    state = rules.begin("Mara", rules.Options(), "human-4")
    command(state, "assign", scores=[5, 6, 7, 8, 9, 10])
    command(state, "background", "Peasantry: Athletics")
    command(state, "enter", "Noble")
    command(state, "service", "Melee")
    command(state, "train", "Riding")
    command(state, "train", "Govern")
    command(state, "event", faces=(2, 3))
    event = presentation.scene_view(state)["events"][0]
    assert event["title"] == "Duel"
    assert "point of honor" in event["description"]
    accept, refuse = event["consequences"][0]["children"]
    check = accept["children"][0]
    assert check["text"] == "Melee check (8+)"
    assert check["children"][0]["children"] == [{"text": "SOC +1."}]
    assert check["children"][1]["children"] == [
        {"text": "Make an injury check."}, {"text": "SOC -1."},
    ]
    assert refuse == {"text": "Refuse", "children": [{"text": "SOC -1."}]}


def test_trait_description_required_without_consuming_selection(journal_api):
    game = retire_sorcerer(JournalGame(*journal_api))
    game.act("acknowledge")
    game.act("gold", faces=(1,))
    game.act("acknowledge")
    game.reject("trait", value="Profession", description=" ")
    game.reject("trait", value="Profession", description="a" * 101)
    game.reject("trait", value="Awareness", description="Not applicable")
    game.act("trait", value="Sage", description="Astronomy")
    game.resume()
    assert game.state["trait_details"] == {"Sage": ["Astronomy"]}
